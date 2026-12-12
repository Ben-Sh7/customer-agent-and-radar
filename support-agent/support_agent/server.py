"""Minimal HTTP API (standard library only): POST /chat, GET /health.

POST /chat  {"message": "...", "model": "optional", "system_prompt": "optional, see below"}
         -> {"reply": "...", "tool_calls": [{"name", "arguments", "result", "is_error"}],
             "steps": n, "stopped": "done"|"step_limit"}

GET /health -> {"ok": true, "version": "<fingerprint of code and knowledge base>"}

Requests from web pages are refused: anything with an Origin header gets 403, a POST must be
Content-Type: application/json, and on a loopback bind the Host header must name this machine
(which stops DNS rebinding).

UI mode (`support-agent ui`) also serves the chat page at / and accepts "history" (earlier turns
as [{"role": "user"|"assistant", "text": ...}]). Only that mode accepts an Origin header, and only
the server's own; it refuses to bind to anything but this machine.

Safety defaults: binds to localhost, bounded request size, model name validated, errors never
leak internals, and the system prompt can only be overridden when the server was started with
allow_prompt_override=True (the Radar needs it for prompt-change tests; do not expose it).
"""

from __future__ import annotations

import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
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
MAX_UI_BODY_BYTES = 64_000  # room for the conversation history
MAX_HISTORY_ITEMS = 12
MAX_HISTORY_CHARS = 4_000
WEB_DIR = Path(__file__).parent / "web"
# A fixed list: the request path is never turned into a file path.
STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.css": ("app.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}
PAGE_HEADERS = {
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; "
    "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}
MODEL_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{1,80}$")


class AgentServer(ThreadingHTTPServer):
    def __init__(
        self,
        address: tuple[str, int],
        llm: LLM,
        default_model: str,
        allow_prompt_override: bool = False,
        kb: KnowledgeBase | None = None,
        ui: bool = False,
    ) -> None:
        if ui and address[0] not in LOOPBACK_NAMES:
            raise ValueError("The chat UI has no login, so it only runs on this machine")
        super().__init__(address, _Handler)
        self.ui = ui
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

    def _send_file(self, name: str, content_type: str) -> None:
        body = (WEB_DIR / name).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for header, value in PAGE_HEADERS.items():
            self.send_header(header, value)
        self.end_headers()
        self.wfile.write(body)

    def _browser_rejection(self) -> str | None:
        """Why this request looks like it was made by a web page, or None."""
        origin = self.headers.get("Origin")
        own_page = self.server.ui and origin == f"http://{self.headers.get('Host', '')}"
        if origin is not None and not own_page:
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
        elif self.server.ui and self.path in STATIC:
            self._send_file(*STATIC[self.path])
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
        if length > (MAX_UI_BODY_BYTES if self.server.ui else MAX_BODY_BYTES):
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
        kwargs["history"] = params["history"]
        try:
            result = run_agent(params["message"], self.server.llm, kb=self.server.kb, **kwargs)
        except BudgetExceeded:
            self._send(429, {"error": "LLM call budget reached"})
            return
        except Exception as exc:  # noqa: BLE001  never leak internals to the caller
            # ...but tell the person running the server what happened.
            print(f"chat failed: {type(exc).__name__}: {str(exc)[:300]}", file=sys.stderr)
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
        history = data.get("history", [])
        if history and not self.server.ui:
            return (400, "history is only accepted by the UI server"), {}
        turns = self._turns(history)
        if turns is None:
            return (400, "invalid history"), {}
        return None, {
            "message": message,
            "model": model,
            "system_prompt": prompt,
            "history": turns,
        }

    @staticmethod
    def _turns(history: Any) -> list[tuple[str, str]] | None:
        """Validated (role, text) pairs: user and assistant alternating, or None if invalid."""
        if not isinstance(history, list) or len(history) > MAX_HISTORY_ITEMS or len(history) % 2:
            return None
        turns = []
        for index, item in enumerate(history):
            role = ("user", "assistant")[index % 2]
            if not isinstance(item, dict) or item.get("role") != role:
                return None
            text = item.get("text")
            if not isinstance(text, str) or not text.strip() or len(text) > MAX_HISTORY_CHARS:
                return None
            turns.append((role, text))
        return turns


def make_server(
    llm: LLM,
    default_model: str,
    host: str = "127.0.0.1",
    port: int = 0,
    allow_prompt_override: bool = False,
    kb: KnowledgeBase | None = None,
    ui: bool = False,
) -> AgentServer:
    return AgentServer((host, port), llm, default_model, allow_prompt_override, kb, ui)
