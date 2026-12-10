"""Model access for the agent. The agent only talks to the LLM protocol.

Messages use Anthropic's content-block format (text, tool_use, tool_result); that is the one
provider-specific detail shared with the agent loop.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class LLMResponse:
    text: str
    tool_calls: tuple[ToolCall, ...] = ()


class LLM(Protocol):
    def generate(
        self, system: str, messages: list[dict], tools: list[dict], model: str
    ) -> LLMResponse: ...


class ScriptedLLM:
    """Test double: replays scripted responses and records every request it receives."""

    def __init__(self, responses: list[LLMResponse]) -> None:
        self._responses = list(responses)
        self.requests: list[dict[str, Any]] = []
        self._lock = threading.Lock()

    def generate(
        self, system: str, messages: list[dict], tools: list[dict], model: str
    ) -> LLMResponse:
        with self._lock:
            self.requests.append(
                {"system": system, "messages": [dict(m) for m in messages], "model": model}
            )
            if not self._responses:
                raise AssertionError("ScriptedLLM has no more responses")
            return self._responses.pop(0)


class AnthropicLLM:
    """Anthropic Messages API with tool use. Reads ANTHROPIC_API_KEY from the environment."""

    def __init__(self, max_tokens: int = 1024, timeout: float = 60.0, max_retries: int = 3):
        try:
            import anthropic
        except ImportError as exc:
            raise RuntimeError('Install the live extra: pip install -e ".[live]"') from exc
        self._client = anthropic.Anthropic(timeout=timeout, max_retries=max_retries)
        self._max_tokens = max_tokens

    def generate(
        self, system: str, messages: list[dict], tools: list[dict], model: str
    ) -> LLMResponse:
        response = self._client.messages.create(
            model=model,
            max_tokens=self._max_tokens,
            system=system,
            tools=tools,
            messages=messages,
        )
        text = "".join(b.text for b in response.content if b.type == "text")
        calls = tuple(
            ToolCall(b.id, b.name, dict(b.input)) for b in response.content if b.type == "tool_use"
        )
        return LLMResponse(text, calls)


class BudgetExceeded(RuntimeError):
    """Raised when the process has used its allowance of real LLM calls."""


class Budget:
    def __init__(self, max_calls: int) -> None:
        self.max_calls = max_calls
        self.used = 0
        self._lock = threading.Lock()

    def spend(self) -> None:
        with self._lock:
            if self.used >= self.max_calls:
                raise BudgetExceeded(f"LLM call budget of {self.max_calls} reached")
            self.used += 1


class BudgetedLLM:
    def __init__(self, inner: LLM, budget: Budget) -> None:
        self._inner = inner
        self._budget = budget

    def generate(
        self, system: str, messages: list[dict], tools: list[dict], model: str
    ) -> LLMResponse:
        self._budget.spend()
        return self._inner.generate(system, messages, tools, model)
