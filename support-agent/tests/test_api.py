import json
import threading
import urllib.request

from support_agent.api import respond
from support_agent.llm import LLMResponse, ScriptedLLM, ToolCall
from support_agent.prompt import SYSTEM_PROMPT
from support_agent.server import make_server

A = {"serial": "NR1-1001", "customer_email": "dana@example.com"}


def script():
    return ScriptedLLM(
        [LLMResponse("", (ToolCall("1", "lookup_device", A),)), LLMResponse("Delivered.")]
    )


def test_respond_returns_the_chat_payload_shape(kb):
    llm = script()
    payload = respond("where is NR1-1001?", model="m1", llm=llm, kb=kb)
    assert set(payload) == {"reply", "tool_calls", "steps", "stopped"}
    assert payload["reply"] == "Delivered."
    assert set(payload["tool_calls"][0]) == {"name", "arguments", "result", "is_error"}
    assert llm.requests[0]["model"] == "m1" and llm.requests[0]["system"] == SYSTEM_PROMPT


def test_respond_and_http_return_identical_payloads(kb):
    direct = respond("where is NR1-1001?", model="m1", llm=script(), kb=kb)
    server = make_server(script(), "m1", kb=kb)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{server.server_port}/chat",
            data=json.dumps({"message": "where is NR1-1001?"}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req) as resp:
            over_http = json.loads(resp.read())
    finally:
        server.shutdown()
        server.server_close()
    assert direct == over_http


def test_respond_can_override_the_system_prompt(kb):
    llm = ScriptedLLM([LLMResponse("ok")])
    respond("hi", model="m", system_prompt="CUSTOM", llm=llm, kb=kb)
    assert llm.requests[0]["system"] == "CUSTOM"
