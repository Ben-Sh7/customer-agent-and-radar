import json
from pathlib import Path

from radar.clients import FakeClient
from radar.compare import find_differences
from radar.runner import run_inputs

APP = Path(__file__).parent.parent / "examples" / "support_bot"


def load_inputs() -> list[dict[str, str]]:
    lines = (APP / "inputs.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def test_example_app_files_are_valid():
    inputs = load_inputs()
    assert inputs and all({"id", "input"} <= item.keys() for item in inputs)
    assert (APP / "prompt.txt").read_text(encoding="utf-8").strip()


def test_pipeline_flags_only_changed_inputs():
    inputs = load_inputs()
    old = FakeClient("old", {}, default="ok")
    new = FakeClient("new", {inputs[0]["input"]: "I cannot help with that."}, default="ok")
    old_results = run_inputs(old, "sys", inputs)
    new_results = run_inputs(new, "sys", inputs)
    diffs = find_differences(old_results, new_results)
    assert [d.input_id for d in diffs] == [inputs[0]["id"]]
