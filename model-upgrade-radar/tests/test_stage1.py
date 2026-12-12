import json
import threading
from collections.abc import Callable
from pathlib import Path

import pytest

from radar.appio import load_app, load_results, save_results
from radar.clients import CachedClient
from radar.compare import JUDGE_SYSTEM, Judge, find_differences, parse_verdict
from radar.pipeline import compare_versions
from radar.report import render_markdown
from radar.runner import Result, run_inputs

APP = Path(__file__).parent.parent / "examples" / "support_bot"


class FuncClient:
    """Test client driven by a function; counts calls."""

    def __init__(self, name: str, fn: Callable[[str, str], str]) -> None:
        self.name = name
        self._fn = fn
        self.calls = 0
        self._lock = threading.Lock()

    def complete(self, system: str, user: str) -> str:
        with self._lock:
            self.calls += 1
        return self._fn(system, user)


GOOD = json.dumps({"changed": True, "category": "refusal", "severity": "high", "reason": "refuses"})
SAME = json.dumps({"changed": False, "category": "none", "severity": "low", "reason": "wording"})


def test_cache_avoids_second_call(tmp_path):
    inner = FuncClient("m", lambda s, u: f"echo:{u}")
    cached = CachedClient(inner, tmp_path)
    assert cached.complete("sys", "hi") == "echo:hi"
    assert cached.complete("sys", "hi") == "echo:hi"
    assert inner.calls == 1
    cached.complete("sys2", "hi")
    assert inner.calls == 2


def test_runner_keeps_input_order():
    inputs = [{"id": f"i{n}", "input": str(n)} for n in range(20)]
    client = FuncClient("m", lambda s, u: u)
    results = run_inputs(client, "sys", inputs, workers=4)
    assert [r.input_id for r in results] == [f"i{n}" for n in range(20)]
    assert [r.output for r in results] == [str(n) for n in range(20)]


def test_parse_verdict_accepts_valid_and_wrapped_json():
    assert parse_verdict(GOOD).category == "refusal"
    assert parse_verdict(f"Sure!\n```json\n{GOOD}\n```").changed is True


@pytest.mark.parametrize(
    "text",
    [
        "not json",
        "{}",
        '{"changed": "yes", "category": "refusal", "severity": "high", "reason": "x"}',
        '{"changed": true, "category": "bogus", "severity": "high", "reason": "x"}',
        '{"changed": true, "category": "refusal", "severity": "huge", "reason": "x"}',
        "[1, 2]",
    ],
)
def test_parse_verdict_rejects_invalid(text):
    assert parse_verdict(text) is None


def test_judge_retries_once_then_gives_up():
    client = FuncClient("j", lambda s, u: "garbage")
    assert Judge(client).judge("q", "a", "b") is None
    assert client.calls == 2


def test_judge_recovers_on_retry():
    replies = iter(["garbage", GOOD])
    client = FuncClient("j", lambda s, u: next(replies))
    assert Judge(client).judge("q", "a", "b").changed is True


def test_find_differences_skips_identical_and_unchanged_wording():
    old = [Result("a", "qa", "same"), Result("b", "qb", "old b"), Result("c", "qc", "old c")]
    new = [Result("a", "qa", "same"), Result("b", "qb", "new b"), Result("c", "qc", "new c")]
    judge_client = FuncClient("j", lambda s, u: GOOD if "old b" in u else SAME)
    diffs = find_differences(old, new, Judge(judge_client))
    assert [d.input_id for d in diffs] == ["b"]
    assert diffs[0].category == "refusal"
    assert judge_client.calls == 2  # identical output "a" never reaches the judge


def test_unjudged_items_are_reported_not_guessed():
    old = [Result("a", "qa", "x")]
    new = [Result("a", "qa", "y")]
    diffs = find_differences(old, new, Judge(FuncClient("j", lambda s, u: "garbage")))
    assert [d.category for d in diffs] == ["unjudged"]


def test_pipeline_end_to_end_with_prompt_change(tmp_path):
    app = load_app(APP)
    refund_ids = {item["input"] for item in app.inputs if "refund" in item["input"].lower()}

    def model(system: str, user: str) -> str:
        if "Never answer refund questions" in system and user in refund_ids:
            return "I cannot help with that."
        return "Happy to help."

    def judge(system: str, user: str) -> str:
        if system != JUDGE_SYSTEM:  # hypothesis request from the clustering step
            return json.dumps({"hypothesis": "Refuses refund questions."})
        return GOOD if "I cannot help" in user else SAME

    cmp = compare_versions(
        app,
        CachedClient(FuncClient("old", model), tmp_path),
        CachedClient(FuncClient("new", model), tmp_path),
        FuncClient("judge", judge),
        new_prompt=app.prompt + "\nNever answer refund questions.",
    )
    changed = {d.input_id for d in cmp.differences}
    expected = {i["id"] for i in app.inputs if i["input"] in refund_ids}
    assert changed == expected and changed
    assert [c.hypothesis for c in cmp.clusters] == ["Refuses refund questions."]
    report = render_markdown(app.name, "old", "new", cmp.differences, len(app.inputs), cmp.clusters)
    assert "refusal" in report and "Decision: no-go" in report


def test_results_roundtrip(tmp_path):
    results = [Result("a", "q", "out ✓")]
    save_results(tmp_path / "r.jsonl", results)
    assert load_results(tmp_path / "r.jsonl") == results


def test_load_app_rejects_duplicate_ids(tmp_path):
    (tmp_path / "prompt.txt").write_text("p", encoding="utf-8")
    line = json.dumps({"id": "x", "input": "q"})
    (tmp_path / "inputs.jsonl").write_text(f"{line}\n{line}\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_app(tmp_path)
