"""Run inputs through a model and collect results."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from radar.clients import ModelClient


@dataclass(frozen=True)
class Result:
    input_id: str
    input: str
    output: str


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
