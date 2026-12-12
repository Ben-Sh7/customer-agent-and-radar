import json
import threading
import urllib.error
import urllib.request

import pytest

from support_agent.llm import Budget, BudgetedLLM, LLMResponse, ScriptedLLM, ToolCall
from support_agent.server import MAX_BODY_BYTES, make_server

A = {"serial": "NR1-1001", "customer_email": "dana@example.com"}


@pytest.fixture
def start():
    servers = []

    def _start(llm, **kwargs):
        server = make_server(llm, "default-model", **kwargs)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        return f"http://127.0.0.1:{server.server_port}"

    yield _start
    for server in servers:
        server.shutdown()
        server.server_close()


def post(base, payload, raw=None):
    body = raw if raw is not None else json.dumps(payload).encode()
    req = urllib.request.Request(
        base + "/chat", data=body, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read())


def scripted():
    return ScriptedLLM(
        [LLMResponse("", (ToolCall("1", "lookup_device", A),)), LLMResponse("It was delivered.")]
    )


def test_chat_returns_reply_and_tool_calls(start):
    llm = scripted()
    status, body = post(
        start(llm), {"message": "where is my device NR1-1001?", "model": "claude-x"}
    )
    assert status == 200 and body["reply"] == "It was delivered."
    assert body["tool_calls"][0]["name"] == "lookup_device" and body["stopped"] == "done"
    assert llm.requests[0]["model"] == "claude-x"


def test_default_model_is_used_when_none_given(start):
    llm = ScriptedLLM([LLMResponse("hi")])
    post(start(llm), {"message": "hello"})
    assert llm.requests[0]["model"] == "default-model"


def test_health_and_unknown_paths(start):
    base = start(ScriptedLLM([]))
    with urllib.request.urlopen(base + "/health") as resp:
        health = json.loads(resp.read())
        assert health["ok"] is True and health["version"]
    with pytest.raises(urllib.error.HTTPError) as err:
        urllib.request.urlopen(base + "/nope")
    assert err.value.code == 404


def test_system_prompt_override_is_off_by_default_and_works_when_enabled(start):
    status, body = post(start(ScriptedLLM([])), {"message": "hi", "system_prompt": "X"})
    assert status == 403 and "disabled" in body["error"]
    llm = ScriptedLLM([LLMResponse("ok")])
    base = start(llm, allow_prompt_override=True)
    status, _ = post(base, {"message": "hi", "system_prompt": "X"})
    assert status == 200 and llm.requests[0]["system"] == "X"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"message": ""},
        {"message": 5},
        {"message": "x" * 2001},
        {"message": "hi", "model": "bad model!"},
        {"message": "hi", "model": "x" * 200},
        ["not", "an", "object"],
    ],
)
def test_invalid_requests_get_400_and_never_reach_the_llm(start, payload):
    llm = ScriptedLLM([])
    status, _ = post(start(llm), payload)
    assert status == 400 and llm.requests == []


def test_malformed_and_oversized_bodies(start):
    base = start(ScriptedLLM([]))
    assert post(base, None, raw=b"{not json")[0] == 400
    assert post(base, None, raw=b"x" * (MAX_BODY_BYTES + 1))[0] == 413


def test_budget_exhaustion_returns_429(start):
    llm = BudgetedLLM(ScriptedLLM([LLMResponse("a")]), Budget(1))
    base = start(llm)
    assert post(base, {"message": "one"})[0] == 200
    assert post(base, {"message": "two"})[0] == 429


def test_internal_errors_do_not_leak_details(start):
    class Broken:
        def generate(self, *a, **k):
            raise RuntimeError("secret internal detail")

    status, body = post(start(Broken()), {"message": "hi"})
    assert status == 500 and body == {"error": "internal error"}


@pytest.mark.parametrize(
    ("headers", "status"),
    [
        ({"Content-Type": "text/plain"}, 415),  # a "simple" cross-site POST, no preflight
        ({}, 415),  # urllib then sends a form content type
        ({"Content-Type": "application/json", "Origin": "https://evil.example"}, 403),
        ({"Content-Type": "application/json", "Host": "evil.example"}, 403),  # DNS rebinding
    ],
)
def test_requests_a_web_page_could_make_are_refused_before_the_llm(start, headers, status):
    llm = ScriptedLLM([])
    base = start(llm, allow_prompt_override=True)
    body = json.dumps({"message": "hi", "system_prompt": "attacker"}).encode()
    request = urllib.request.Request(base + "/chat", data=body, headers=headers)
    with pytest.raises(urllib.error.HTTPError) as err:
        urllib.request.urlopen(request)
    assert err.value.code == status and llm.requests == []


def test_health_refuses_a_foreign_host(start):
    request = urllib.request.Request(
        start(ScriptedLLM([])) + "/health", headers={"Host": "evil.example"}
    )
    with pytest.raises(urllib.error.HTTPError) as err:
        urllib.request.urlopen(request)
    assert err.value.code == 403
