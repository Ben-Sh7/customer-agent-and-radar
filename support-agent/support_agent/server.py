"""Minimal HTTP API (standard library only): POST /chat, GET /health.

POST /chat  {"message": "...", "model": "optional", "system_prompt": "optional, see below"}
         -> {"reply": "...", "tool_calls": [{"name", "arguments", "result", "is_error"}],
             "steps": n, "stopped": "done"|"step_limit"}

GET /health -> {"ok": true, "version": "<fingerprint of code and knowledge base>"}

Requests from web pages are refused: anything with an Origin header gets 403, a POST must be
Content-Type: application/json, and on a loopback bind the Host header must name this machine
(which stops DNS rebinding).

Safety defaults: binds to localhost, bounded request size, model name validated, errors never
leak internals, and the system prompt can only be overridden when the server was started with
allow_prompt_override=True (the Radar needs it for prompt-change tests; do not expose it).
"""

from __future__ import annotations

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlsplit

from support_agent.agent import MAX_MESSAGE_CHARS, run_agent
from support_agent.api import to_payload
from support_agent.kb import KnowledgeBase
from support_agent.llm import LLM, BudgetExceeded
from support_agent.version import fingerprint

MAX_BODY_BYTES = 16_000
MAX_PROMPT_CHARS = 8_000
LOOPBACK_NAMES = frozenset({"127.0.0.1", "localhost", "::1"})
MODEL_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{1,80}$")


class AgentServer(ThreadingHTTPServer):
    def __init__(
        self,
        address: tuple[str, int],
        llm: LLM,
        default_model: str,
        allow_prompt_override: bool = False,
        kb: KnowledgeBase | None = None,
    ) -> None:
        super().__init__(address, _Handler)
        self.llm = llm
        self.default_model = default_model
        self.allow_prompt_override = allow_prompt_override
        self.kb = kb


class _Handler(BaseHTTPRequestHandler):
    server: AgentServer

    def log_message(self, format: str, *args: Any) -> None:  # silence default stderr logging
        return

    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _browser_rejection(self) -> str | None:
        """Why this request looks like it was made by a web page, or None."""
        if self.headers.get("Origin") is not None:
            return "browser requests are not allowed"
        if self.server.server_address[0] in LOOPBACK_NAMES:
            try:
                host = urlsplit(f"//{self.headers.get('Host', '')}").hostname
            except ValueError:
                host = None
            if host not in LOOPBACK_NAMES:
                return "invalid Host header"
        return None

    def do_GET(self) -> None:
        if rejection := self._browser_rejection():
            self._send(403, {"error": rejection})
        elif self.path == "/health":
            self._send(200, {"ok": True, "version": fingerprint(self.server.kb)})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self) -> None:
        if self.path != "/chat":
            self._send(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0:
            self._send(400, {"error": "empty body"})
            return
        if length > MAX_BODY_BYTES:
            self._send(413, {"error": "request too large"})
            return
        body = self.rfile.read(length)  # read first so the client receives the error reply
        if rejection := self._browser_rejection():
            self._send(403, {"error": rejection})
            return
        if self.headers.get_content_type() != "application/json":
            self._send(415, {"error": "Content-Type must be application/json"})
            return
        try:
            data = json.loads(body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send(400, {"error": "invalid JSON"})
            return
        problem, params = self._validate(data)
        if problem:
            code, message = problem
            self._send(code, {"error": message})
            return
        kwargs: dict[str, Any] = {"model": params["model"]}
        if params["system_prompt"] is not None:
            kwargs["system_prompt"] = params["system_prompt"]
        try:
            result = run_agent(params["message"], self.server.llm, kb=self.server.kb, **kwargs)
        except BudgetExceeded:
            self._send(429, {"error": "LLM call budget reached"})
            return
        except Exception:  # noqa: BLE001  never leak internals to the caller
            self._send(500, {"error": "internal error"})
            return
        self._send(200, to_payload(result))

    def _validate(self, data: Any) -> tuple[tuple[int, str] | None, dict]:
        if not isinstance(data, dict):
            return (400, "body must be a JSON object"), {}
        message = data.get("message")
        if not isinstance(message, str) or not message.strip() or len(message) > MAX_MESSAGE_CHARS:
            return (400, f"message must be 1-{MAX_MESSAGE_CHARS} characters"), {}
        model = data.get("model", self.server.default_model)
        if not isinstance(model, str) or not MODEL_PATTERN.match(model):
            return (400, "invalid model name"), {}
        prompt = data.get("system_prompt")
        if prompt is not None:
            if not self.server.allow_prompt_override:
                return (403, "system_prompt override is disabled"), {}
            if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > MAX_PROMPT_CHARS:
                return (400, "invalid system_prompt"), {}
        return None, {"message": message, "model": model, "system_prompt": prompt}


def make_server(
    llm: LLM,
    default_model: str,
    host: str = "127.0.0.1",
    port: int = 0,
    allow_prompt_override: bool = False,
    kb: KnowledgeBase | None = None,
) -> AgentServer:
    return AgentServer((host, port), llm, default_model, allow_prompt_override, kb)
