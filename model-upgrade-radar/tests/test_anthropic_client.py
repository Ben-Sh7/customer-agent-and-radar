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


from radar.clients import (
    MAX_OUTPUT_TOKENS,
    REFUSAL_MARKER,
    TRUNCATED_MARKER,
    AnthropicClient,
)

TEXT = [{"type": "text", "text": "Hello"}]


@pytest.mark.parametrize(
    ("content", "stop_reason", "expected"),
    [
        ([{"type": "thinking", "thinking": "", "signature": "s"}, *TEXT], "end_turn", "Hello"),
        ([], "refusal", REFUSAL_MARKER),
        (TEXT, "max_tokens", f"Hello\n{TRUNCATED_MARKER}"),
    ],
)
def test_reply_text_shows_refusals_and_cut_offs(fake_api, content, stop_reason, expected):
    replies, requests = fake_api
    replies.append(message(content, stop_reason))
    assert AnthropicClient("test-model", max_retries=0).complete("sys", "hi") == expected
    assert requests[0]["max_tokens"] == MAX_OUTPUT_TOKENS
