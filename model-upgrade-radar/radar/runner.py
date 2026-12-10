"""Run inputs through a model and collect results."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from radar.adapters import BotAdapter, ToolCallRecord
from radar.clients import ModelClient


@dataclass(frozen=True)
class Result:
    input_id: str
    input: str
    output: str
    tool_calls: tuple[ToolCallRecord, ...] = ()


def run_inputs(
    client: ModelClient,
    system_prompt: str,
    inputs: list[dict[str, str]],
    workers: int = 8,
) -> list[Result]:
    """Run all inputs concurrently. Result order matches input order."""

    def one(item: dict[str, str]) -> Result:
        return Result(item["id"], item["input"], client.complete(system_prompt, item["input"]))

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        return list(pool.map(one, inputs))


def run_bot(
    adapter: BotAdapter,
    model: str,
    inputs: list[dict[str, str]],
    system_prompt: str | None = None,
    workers: int = 8,
) -> list[Result]:
    """Send every input to a bot and keep its reply and tool calls. Order matches the inputs."""

    def one(item: dict[str, str]) -> Result:
        response = adapter.respond(item["input"], model, system_prompt)
        return Result(item["id"], item["input"], response.reply, response.tool_calls)

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        return list(pool.map(one, inputs))
