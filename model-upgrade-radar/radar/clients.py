"""Model access. All LLM calls go through ModelClient (see .claude/rules/llm-calls.md)."""

from __future__ import annotations

import hashlib
import json
import os
import threading
from pathlib import Path
from typing import Protocol

# Current models think before answering and thinking counts against this cap, so it must be
# generous. It is only a ceiling: cost follows the tokens actually produced.
MAX_OUTPUT_TOKENS = 16_000
REFUSAL_MARKER = "[the model refused to answer]"
TRUNCATED_MARKER = "[answer cut off at the length limit]"


# Appended to a request that is retried after unusable output. It changes the cache key, so the
# retry reaches the model instead of replaying the same bad answer.
RETRY_NOTE = "\n\nYour previous reply was not valid. Reply with the JSON object only."


def retry_prompts(prompt: str) -> tuple[str, str]:
    """The prompt for the first attempt and for the single retry."""
    return prompt, prompt + RETRY_NOTE


class ModelClient(Protocol):
    name: str

    def complete(self, system: str, user: str) -> str: ...


class FakeClient:
    """Deterministic client for tests: returns scripted responses keyed by user input."""

    def __init__(self, name: str, responses: dict[str, str], default: str = "") -> None:
        self.name = name
        self._responses = responses
        self._default = default

    def complete(self, system: str, user: str) -> str:
        return self._responses.get(user, self._default)


class CachedClient:
    """Wraps a client with an on-disk cache keyed by (namespace, model name, system, user).

    Use a different namespace for the "new" side so that an identical model and prompt is
    re-sampled instead of replayed, which is what a no-change control run must measure.
    """

    def __init__(self, inner: ModelClient, cache_dir: Path, namespace: str = "") -> None:
        self.name = inner.name
        self._namespace = namespace
        self._inner = inner
        self._dir = Path(cache_dir)
        self._dir.mkdir(parents=True, exist_ok=True)

    def _path(self, system: str, user: str) -> Path:
        key = json.dumps([self._namespace, self.name, system, user], ensure_ascii=False)
        return self._dir / (hashlib.sha256(key.encode("utf-8")).hexdigest() + ".json")

    def complete(self, system: str, user: str) -> str:
        path = self._path(system, user)
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))["output"]
        output = self._inner.complete(system, user)
        tmp = path.with_suffix(f".{os.getpid()}.{threading.get_ident()}.tmp")
        tmp.write_text(json.dumps({"output": output}, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)
        return output


class AnthropicClient:
    """Anthropic Messages API. Reads ANTHROPIC_API_KEY from the environment."""

    def __init__(
        self,
        model: str,
        max_tokens: int = MAX_OUTPUT_TOKENS,
        timeout: float = 120.0,
        max_retries: int = 3,
    ) -> None:
        try:
            import anthropic
        except ImportError as exc:
            raise RuntimeError('Install the live extra: pip install -e ".[live]"') from exc
        self.name = model
        self._max_tokens = max_tokens
        self._client = anthropic.Anthropic(timeout=timeout, max_retries=max_retries)

    def complete(self, system: str, user: str) -> str:
        response = self._client.messages.create(
            model=self.name,
            max_tokens=self._max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        text = "".join(block.text for block in response.content if block.type == "text")
        # A refusal or a cut-off answer is a behavior change: make it visible to the comparison.
        if response.stop_reason == "refusal":
            return f"{text}\n{REFUSAL_MARKER}".strip()
        if response.stop_reason == "max_tokens":
            return f"{text}\n{TRUNCATED_MARKER}".strip()
        return text


class BudgetExceeded(RuntimeError):
    """Raised when a run would exceed its API call budget."""


class Budget:
    """Thread-safe cap on the number of real API calls (cache hits are free)."""

    def __init__(self, max_calls: int) -> None:
        self.max_calls = max_calls
        self.used = 0
        self._lock = threading.Lock()

    def spend(self) -> None:
        with self._lock:
            if self.used >= self.max_calls:
                raise BudgetExceeded(
                    f"API call budget of {self.max_calls} reached. Raise --max-calls to continue."
                )
            self.used += 1


class BudgetedClient:
    def __init__(self, inner: ModelClient, budget: Budget) -> None:
        self.name = inner.name
        self._inner = inner
        self._budget = budget

    def complete(self, system: str, user: str) -> str:
        self._budget.spend()
        return self._inner.complete(system, user)


def make_client(
    model: str,
    cache_dir: Path | None = None,
    budget: Budget | None = None,
    namespace: str = "",
) -> ModelClient:
    client: ModelClient = AnthropicClient(model)
    if budget is not None:
        client = BudgetedClient(client, budget)  # inside the cache: only real calls are counted
    return CachedClient(client, cache_dir, namespace) if cache_dir else client
