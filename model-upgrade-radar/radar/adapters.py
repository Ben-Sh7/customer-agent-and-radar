"""Adapters: let the radar test a real bot (with tools and retrieval) instead of calling a model
directly. A bot is called with (message, model, optional system prompt) and answers with a reply
plus the tool calls it made; see ../support-agent/.doc/RADAR_CONTRACT.md.

Two ways to reach a bot:
  python:package.module:function   call a Python function in this process
  http://127.0.0.1:8000            POST {url}/chat

Everything a bot returns is untrusted data and is validated before use. Test inputs are only sent
to a non-local HTTP host if the user explicitly allows it.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import re
import sys
import threading
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import urlparse

from radar.clients import Budget

MAX_REPLY_CHARS = 20_000
MAX_TOOL_CALLS = 50
MAX_NAME_CHARS = 100
MAX_RESULT_CHARS = 50_000
MAX_RESPONSE_BYTES = 1_000_000
HTTP_TIMEOUT_SECONDS = 120.0
HEALTH_TIMEOUT_SECONDS = 10.0
MAX_VERSION_CHARS = 200
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
_PYTHON_SPEC = re.compile(r"^[A-Za-z_][\w.]*:[A-Za-z_]\w*$")


class BotError(RuntimeError):
    """The bot could not be reached, failed, or returned something invalid."""


@dataclass(frozen=True)
class ToolCallRecord:
    name: str
    arguments: dict[str, Any]
    result: str
    is_error: bool


@dataclass(frozen=True)
class BotResponse:
    reply: str
    tool_calls: tuple[ToolCallRecord, ...] = ()
    steps: int = 0
    stopped: str = "done"


class BotAdapter(Protocol):
    name: str

    def respond(
        self, message: str, model: str, system_prompt: str | None = None
    ) -> BotResponse: ...


# --------------------------------------------------------------------- validation


def parse_bot_payload(data: Any) -> BotResponse:
    """Validate a bot's JSON payload. Raises BotError on anything unexpected."""
    if not isinstance(data, dict):
        raise BotError("bot response must be a JSON object")
    reply = data.get("reply")
    if not isinstance(reply, str) or len(reply) > MAX_REPLY_CHARS:
        raise BotError("bot response has an invalid 'reply'")
    raw_calls = data.get("tool_calls", [])
    if not isinstance(raw_calls, list) or len(raw_calls) > MAX_TOOL_CALLS:
        raise BotError("bot response has an invalid 'tool_calls'")
    calls = []
    for item in raw_calls:
        if not isinstance(item, dict):
            raise BotError("a tool call must be an object")
        name, arguments = item.get("name"), item.get("arguments", {})
        result, is_error = item.get("result", ""), item.get("is_error", False)
        if not isinstance(name, str) or not 0 < len(name) <= MAX_NAME_CHARS:
            raise BotError("a tool call has an invalid 'name'")
        if not isinstance(arguments, dict):
            raise BotError("a tool call has invalid 'arguments'")
        if not isinstance(result, str) or not isinstance(is_error, bool):
            raise BotError("a tool call has an invalid 'result' or 'is_error'")
        calls.append(ToolCallRecord(name, arguments, result[:MAX_RESULT_CHARS], is_error))
    steps, stopped = data.get("steps", 0), data.get("stopped", "done")
    if isinstance(steps, bool) or not isinstance(steps, int):
        raise BotError("bot response has an invalid 'steps'")
    if not isinstance(stopped, str) or len(stopped) > 30:
        raise BotError("bot response has an invalid 'stopped'")
    return BotResponse(reply, tuple(calls), steps, stopped)


def response_to_dict(response: BotResponse) -> dict[str, Any]:
    return {
        "reply": response.reply,
        "tool_calls": [
            {"name": c.name, "arguments": c.arguments, "result": c.result, "is_error": c.is_error}
            for c in response.tool_calls
        ],
        "steps": response.steps,
        "stopped": response.stopped,
    }


def _valid_version(value: Any) -> str | None:
    return value if isinstance(value, str) and 0 < len(value) <= MAX_VERSION_CHARS else None


# ------------------------------------------------------------------------ adapters


class PythonAdapter:
    """Calls ``function(message, model=..., system_prompt=...) -> dict`` in this process.

    The spec comes from the command line and the named module is imported and run with this
    process's permissions, so only point it at code you trust.
    """

    def __init__(self, spec: str) -> None:
        if not _PYTHON_SPEC.match(spec):
            raise BotError(f"Invalid Python bot spec {spec!r}; expected 'package.module:function'")
        module_name, function_name = spec.split(":")
        try:
            function = getattr(importlib.import_module(module_name), function_name)
        except (ImportError, AttributeError) as exc:
            raise BotError(f"Cannot load bot {spec!r}: {exc}") from exc
        if not callable(function):
            raise BotError(f"{spec!r} is not callable")
        self.name = f"python:{spec}"
        self._function = function
        self._module_name = module_name

    def version(self) -> str | None:
        """The bot module's ``bot_version()``, or None if it has none or it fails."""
        function = getattr(sys.modules.get(self._module_name), "bot_version", None)
        if not callable(function):
            return None
        try:
            return _valid_version(function())
        except Exception:  # noqa: BLE001  foreign code: no version just means no caching
            return None

    def respond(self, message: str, model: str, system_prompt: str | None = None) -> BotResponse:
        try:
            data = self._function(message, model=model, system_prompt=system_prompt)
        except BotError:
            raise
        except Exception as exc:
            raise BotError(f"bot function failed: {type(exc).__name__}: {str(exc)[:200]}") from exc
        return parse_bot_payload(data)


class HttpAdapter:
    """POSTs to ``{base_url}/chat``. Refuses non-local hosts unless ``allow_remote`` is set,
    because the test inputs would leave this machine."""

    def __init__(
        self, base_url: str, allow_remote: bool = False, timeout: float = HTTP_TIMEOUT_SECONDS
    ) -> None:
        parsed = urlparse(base_url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise BotError(f"Invalid bot URL {base_url!r}; expected http(s)://host:port")
        if parsed.hostname not in LOOPBACK_HOSTS and not allow_remote:
            raise BotError(
                f"Refusing to send test inputs to non-local host {parsed.hostname!r}. "
                "Pass --allow-remote if that is intended."
            )
        self.name = f"http:{base_url.rstrip('/')}"
        self._chat_url = base_url.rstrip("/") + "/chat"
        self._health_url = base_url.rstrip("/") + "/health"
        self._timeout = timeout

    def version(self) -> str | None:
        """``version`` from GET /health, or None if the bot does not report one."""
        try:
            with urllib.request.urlopen(self._health_url, timeout=HEALTH_TIMEOUT_SECONDS) as reply:
                data = json.loads(reply.read(10_000))
        except (OSError, ValueError):
            return None
        return _valid_version(data.get("version")) if isinstance(data, dict) else None

    def respond(self, message: str, model: str, system_prompt: str | None = None) -> BotResponse:
        body: dict[str, Any] = {"message": message, "model": model}
        if system_prompt is not None:
            body["system_prompt"] = system_prompt
        request = urllib.request.Request(
            self._chat_url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
        except urllib.error.HTTPError as exc:
            raise BotError(self._http_error(exc)) from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise BotError(f"cannot reach the bot at {self._chat_url}: {exc}") from exc
        if len(raw) > MAX_RESPONSE_BYTES:
            raise BotError("bot response is too large")
        try:
            data = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise BotError("bot returned invalid JSON") from exc
        return parse_bot_payload(data)

    @staticmethod
    def _http_error(exc: urllib.error.HTTPError) -> str:
        try:
            detail = str(json.loads(exc.read(2000)).get("error", ""))[:200]
        except (json.JSONDecodeError, UnicodeDecodeError, AttributeError):
            detail = ""
        hint = (
            " (start the bot with --allow-prompt-override to test prompt changes)"
            if exc.code == 403 and "system_prompt" in detail
            else ""
        )
        return f"bot returned HTTP {exc.code}: {detail}{hint}"


class CachedAdapter:
    """On-disk cache keyed by (namespace, bot, bot version, model, system prompt, message).

    The version must change whenever the bot changes, otherwise a regression run would replay
    answers from before the change. ``make_adapter`` does not cache a bot that reports none.
    """

    def __init__(
        self, inner: BotAdapter, cache_dir: Path, namespace: str = "", version: str = ""
    ) -> None:
        self.name = inner.name
        self._version = version
        self._inner = inner
        self._namespace = namespace
        self._dir = Path(cache_dir)
        self._dir.mkdir(parents=True, exist_ok=True)

    def _path(self, message: str, model: str, system_prompt: str | None) -> Path:
        key = json.dumps(
            ["bot", self._namespace, self.name, self._version, model, system_prompt, message],
            ensure_ascii=False,
        )
        return self._dir / (hashlib.sha256(key.encode("utf-8")).hexdigest() + ".json")

    def respond(self, message: str, model: str, system_prompt: str | None = None) -> BotResponse:
        path = self._path(message, model, system_prompt)
        if path.exists():
            return parse_bot_payload(json.loads(path.read_text(encoding="utf-8")))
        response = self._inner.respond(message, model, system_prompt)
        tmp = path.with_suffix(f".{os.getpid()}.{threading.get_ident()}.tmp")
        tmp.write_text(json.dumps(response_to_dict(response), ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)
        return response


class BudgetedAdapter:
    """Counts each real bot request against the shared budget (the bot has its own LLM budget)."""

    def __init__(self, inner: BotAdapter, budget: Budget) -> None:
        self.name = inner.name
        self._inner = inner
        self._budget = budget

    def respond(self, message: str, model: str, system_prompt: str | None = None) -> BotResponse:
        self._budget.spend()
        return self._inner.respond(message, model, system_prompt)


def make_adapter(
    spec: str,
    cache_dir: Path | None = None,
    budget: Budget | None = None,
    namespace: str = "",
    allow_remote: bool = False,
) -> BotAdapter:
    """Build an adapter from a command-line spec (see the module docstring)."""
    adapter: BotAdapter
    if spec.startswith("python:"):
        adapter = PythonAdapter(spec[len("python:") :])
    elif spec.startswith(("http://", "https://")):
        adapter = HttpAdapter(spec, allow_remote=allow_remote)
    else:
        raise BotError(f"Unknown bot spec {spec!r}; use 'python:module:function' or an http(s) URL")
    version = adapter.version() if cache_dir else None
    if budget is not None:
        adapter = BudgetedAdapter(adapter, budget)  # inside the cache: only real calls count
    if not cache_dir:
        return adapter
    if version is None:
        print(
            f"Note: {spec} reports no version, so its answers are not cached; "
            "reruns call the bot again.",
            file=sys.stderr,
        )
        return adapter
    return CachedAdapter(adapter, cache_dir, namespace, version)
