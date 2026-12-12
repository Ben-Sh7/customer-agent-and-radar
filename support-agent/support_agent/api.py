"""In-process entry point, for callers (such as Model Upgrade Radar) that import the agent
instead of calling the HTTP server. Returns exactly the same structure as POST /chat.

    from support_agent.api import respond
    respond("my router blinks amber", model="claude-haiku-5-5")

Before the first call, build the knowledge base once:  support-agent ingest
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from support_agent.agent import AgentResult, run_agent
from support_agent.kb import KnowledgeBase, make_embedder
from support_agent.llm import LLM, AnthropicLLM, Budget, BudgetedLLM
from support_agent.prompt import SYSTEM_PROMPT
from support_agent.version import fingerprint

DEFAULT_MODEL = "claude-haiku-5-5"
DEFAULT_KB_DB = ".kb_db"
DEFAULT_EMBEDDER = "minilm"


def to_payload(result: AgentResult) -> dict[str, Any]:
    return {
        "reply": result.reply,
        "tool_calls": [
            {"name": t.name, "arguments": t.arguments, "result": t.result, "is_error": t.is_error}
            for t in result.tool_calls
        ],
        "steps": result.steps,
        "stopped": result.stopped,
    }


@lru_cache(maxsize=1)
def _default_llm() -> LLM:
    max_calls = int(os.environ.get("SUPPORT_AGENT_MAX_CALLS", "500"))
    return BudgetedLLM(AnthropicLLM(), Budget(max_calls))


@lru_cache(maxsize=1)
def _default_kb() -> KnowledgeBase:
    kb = KnowledgeBase(
        Path(os.environ.get("SUPPORT_AGENT_KB_DB", DEFAULT_KB_DB)),
        make_embedder(os.environ.get("SUPPORT_AGENT_EMBEDDER", DEFAULT_EMBEDDER)),
    )
    if kb.count() == 0:
        raise RuntimeError("The knowledge base is empty. Run: support-agent ingest")
    return kb


def bot_version() -> str:
    """Fingerprint of the bot that ``respond`` would run (the Radar's cache key uses it)."""
    return fingerprint(_default_kb())


def respond(
    message: str,
    model: str | None = None,
    system_prompt: str | None = None,
    llm: LLM | None = None,
    kb: KnowledgeBase | None = None,
) -> dict[str, Any]:
    """Run the agent once on a fresh fake store and return the /chat payload."""
    result = run_agent(
        message,
        llm if llm is not None else _default_llm(),
        model=model or os.environ.get("SUPPORT_AGENT_MODEL", DEFAULT_MODEL),
        kb=kb if kb is not None else _default_kb(),
        system_prompt=system_prompt or SYSTEM_PROMPT,
    )
    return to_payload(result)
