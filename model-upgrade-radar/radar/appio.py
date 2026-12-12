"""Load example apps and read/write result files."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from radar.adapters import ToolCallRecord
from radar.runner import Result


@dataclass(frozen=True)
class App:
    name: str
    prompt: str
    inputs: list[dict[str, str]]
    scenarios: tuple[str, ...] = ()


def load_app(path: Path, require_inputs: bool = True) -> App:
    path = Path(path)
    prompt = (path / "prompt.txt").read_text(encoding="utf-8").strip()
    inputs_file = path / "inputs.jsonl"
    lines = (
        inputs_file.read_text(encoding="utf-8").splitlines()
        if inputs_file.exists() or require_inputs
        else []
    )
    inputs = [json.loads(line) for line in lines if line.strip()]
    for item in inputs:
        if not {"id", "input"} <= item.keys():
            raise ValueError(f"Bad input line in {path / 'inputs.jsonl'}: {item!r}")
    if len({item["id"] for item in inputs}) != len(inputs):
        raise ValueError("Duplicate input ids")
    scenarios_file = path / "scenarios.txt"
    scenarios = (
        tuple(
            s.strip() for s in scenarios_file.read_text(encoding="utf-8").splitlines() if s.strip()
        )
        if scenarios_file.exists()
        else ()
    )
    return App(name=path.name, prompt=prompt, inputs=inputs, scenarios=scenarios)


def save_results(path: Path, results: list[Result]) -> None:
    rows = []
    for r in results:
        row: dict = {"id": r.input_id, "input": r.input, "output": r.output}
        if r.tool_calls:
            row["tool_calls"] = [
                {
                    "name": c.name,
                    "arguments": c.arguments,
                    "result": c.result,
                    "is_error": c.is_error,
                }
                for c in r.tool_calls
            ]
        rows.append(json.dumps(row, ensure_ascii=False))
    Path(path).write_text("\n".join(rows) + "\n", encoding="utf-8")


def load_results(path: Path) -> list[Result]:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    rows = [json.loads(line) for line in lines if line.strip()]
    return [
        Result(
            row["id"],
            row["input"],
            row["output"],
            tuple(ToolCallRecord(**c) for c in row.get("tool_calls", [])),
        )
        for row in rows
    ]
