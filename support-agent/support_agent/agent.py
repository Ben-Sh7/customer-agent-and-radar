"""The agent loop: ask the model, run the tools it asks for, repeat until it answers."""

from __future__ import annotations

from dataclasses import dataclass, replace

from support_agent.kb import KnowledgeBase
from support_agent.llm import LLM, LLMResponse
from support_agent.prompt import SYSTEM_PROMPT
from support_agent.store import Store
from support_agent.tools import TOOL_SPECS, ToolContext, ToolOutcome, execute_tool

MAX_STEPS = 6
MAX_TOOL_CALLS = 10
MAX_MESSAGE_CHARS = 2000
REFUSAL_REPLY = "I'm sorry, I can't help with that request."
LIMIT_REPLY = (
    "I'm sorry, I couldn't finish this request automatically. "
    "I've passed it to a human agent who will follow up."
)


@dataclass(frozen=True)
class ToolRecord:
    name: str
    arguments: dict
    result: str
    is_error: bool


@dataclass(frozen=True)
class AgentResult:
    reply: str
    tool_calls: tuple[ToolRecord, ...]
    steps: int
    stopped: str  # "done" | "step_limit" | "max_tokens" | "refusal"
    # Everything this turn added to the conversation, tool calls and results included, so a
    # caller that keeps a conversation can send it back next time.
    messages: tuple[dict, ...] = ()


def _assistant_blocks(response: LLMResponse) -> list:
    if response.content:
        return list(response.content)
    blocks: list[dict] = []
    if response.text:
        blocks.append({"type": "text", "text": response.text})
    blocks += [
        {"type": "tool_use", "id": c.id, "name": c.name, "input": c.arguments}
        for c in response.tool_calls
    ]
    return blocks


def _hand_over(
    ctx: ToolContext, records: list[ToolRecord], why: str, steps: int, stopped: str
) -> AgentResult:
    """Escalate for real, so that the reply which says a human will follow up is true."""
    arguments = {"reason": why}
    outcome = execute_tool(ctx, "escalate_to_human", arguments)
    records.append(ToolRecord("escalate_to_human", arguments, outcome.content, outcome.is_error))
    return AgentResult(LIMIT_REPLY, tuple(records), steps, stopped)


def _closed(result: AgentResult, turn: list[dict], final: list | None = None) -> AgentResult:
    """Attach the turn's messages, ending with what the assistant finally said."""
    content = final or [{"type": "text", "text": result.reply or "(no answer)"}]
    return replace(result, messages=(*turn, {"role": "assistant", "content": content}))


def run_agent(
    user_message: str,
    llm: LLM,
    *,
    model: str,
    kb: KnowledgeBase | None = None,
    system_prompt: str = SYSTEM_PROMPT,
    store: Store | None = None,
    max_steps: int = MAX_STEPS,
    max_tool_calls: int = MAX_TOOL_CALLS,
    history: list[dict] | None = None,
) -> AgentResult:
    if not user_message.strip() or len(user_message) > MAX_MESSAGE_CHARS:
        raise ValueError(f"Message must be 1-{MAX_MESSAGE_CHARS} characters")
    ctx = ToolContext(store if store is not None else Store.default(), kb)
    messages: list[dict] = list(history or [])
    start = len(messages)
    messages.append({"role": "user", "content": user_message})
    records: list[ToolRecord] = []

    for step in range(1, max_steps + 1):
        response = llm.generate(system_prompt, messages, TOOL_SPECS, model)
        if response.stop_reason == "refusal":
            refused = AgentResult(REFUSAL_REPLY, tuple(records), step, "refusal")
            return _closed(refused, messages[start:])
        if response.stop_reason == "max_tokens":  # cut off: its tool calls may be incomplete
            why = "The answer was cut off by the length limit."
            return _closed(_hand_over(ctx, records, why, step, "max_tokens"), messages[start:])
        if not response.tool_calls:
            done = AgentResult(response.text.strip(), tuple(records), step, "done")
            blocks = _assistant_blocks(response) if response.text else None
            return _closed(done, messages[start:], blocks)
        messages.append({"role": "assistant", "content": _assistant_blocks(response)})
        results: list[dict] = []
        for call in response.tool_calls:
            if len(records) >= max_tool_calls:
                outcome = ToolOutcome('{"error": "Tool call limit reached."}', True)
            else:
                outcome = execute_tool(ctx, call.name, call.arguments)
            records.append(ToolRecord(call.name, call.arguments, outcome.content, outcome.is_error))
            results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": call.id,
                    "content": outcome.content,
                    "is_error": outcome.is_error,
                }
            )
        messages.append({"role": "user", "content": results})

    why = "Automatic handling hit the step limit."
    return _closed(_hand_over(ctx, records, why, max_steps, "step_limit"), messages[start:])
