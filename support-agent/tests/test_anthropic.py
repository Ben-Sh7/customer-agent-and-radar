import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

pytest.importorskip("anthropic")  # installed with the "live" extra


def message(content, stop_reason="end_turn"):
    return {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": "test-model",
        "content": content,
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }


@pytest.fixture
def fake_api(monkeypatch):
    """A local stand-in for the Messages API, so the real SDK runs without a key or cost."""
    replies, requests = [], []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            body = json.dumps(replies.pop(0)).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("ANTHROPIC_BASE_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-real")
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    yield replies, requests
    server.shutdown()
    server.server_close()


from support_agent.agent import LIMIT_REPLY, REFUSAL_REPLY, run_agent
from support_agent.llm import (
    MAX_OUTPUT_TOKENS,
    AnthropicLLM,
    LLMResponse,
    ScriptedLLM,
    ToolCall,
)
from support_agent.store import Store

THINKING = {"type": "thinking", "thinking": "", "signature": "sig-123"}
SEARCH = {
    "type": "tool_use",
    "id": "toolu_1",
    "name": "search_knowledge_base",
    "input": {"query": "router blinking amber"},
}


def test_thinking_blocks_are_sent_back_unchanged_in_the_tool_loop(fake_api, kb):
    replies, requests = fake_api
    replies.append(message([THINKING, SEARCH], "tool_use"))
    replies.append(message([{"type": "text", "text": "Restart the modem."}]))
    result = run_agent("amber light", AnthropicLLM(max_retries=0), model="test-model", kb=kb)
    assert result.reply == "Restart the modem." and result.stopped == "done"
    assistant = requests[1]["messages"][1]
    assert assistant["role"] == "assistant"
    assert [block["type"] for block in assistant["content"]] == ["thinking", "tool_use"]
    assert assistant["content"][0]["signature"] == "sig-123"
    assert requests[1]["messages"][2]["content"][0]["tool_use_id"] == "toolu_1"
    assert requests[0]["max_tokens"] == MAX_OUTPUT_TOKENS


def test_tools_from_a_cut_off_answer_are_not_executed(kb):
    store = Store.default()
    call = ToolCall("1", "request_replacement", {"serial": "NR1-1001"})
    llm = ScriptedLLM([LLMResponse("", (call,), "max_tokens")])
    result = run_agent("replace it", llm, model="m", kb=kb, store=store)
    assert result.stopped == "max_tokens" and result.reply == LIMIT_REPLY
    assert [t.name for t in result.tool_calls] == ["escalate_to_human"]
    assert store.replacements == [] and len(store.escalations) == 1


def test_a_refusal_is_reported_as_such(kb):
    llm = ScriptedLLM([LLMResponse("", (), "refusal")])
    result = run_agent("something", llm, model="m", kb=kb)
    assert result.stopped == "refusal" and result.reply == REFUSAL_REPLY
    assert result.tool_calls == ()
