"""Stage 3 tests use a SIMULATED model, so they prove the machinery, not real-model quality."""

import json
import re
import threading
from pathlib import Path

import pytest

from radar.appio import load_app
from radar.clients import Budget, BudgetedClient, BudgetExceeded, CachedClient
from radar.cluster import HYPOTHESIS_SYSTEM, Cluster
from radar.compare import JUDGE_SYSTEM, Difference, Judge
from radar.evalsuite import (
    MATCH_SYSTEM,
    affected_ids,
    load_seeds,
    run_seed_suite,
    score_seed,
)
from radar.verify import GENERATOR_SYSTEM, classify, parse_probes, verify_cluster

APP_DIR = Path(__file__).parent.parent / "examples" / "support_bot"


class Fn:
    def __init__(self, name, fn):
        self.name, self._fn, self.calls = name, fn, 0
        self._lock = threading.Lock()

    def complete(self, system, user):
        with self._lock:
            self.calls += 1
        return self._fn(system, user)


def simulated_model(system: str, user: str) -> str:
    """A pretend support bot whose behavior follows the prompt patches we seed."""
    low = user.lower()
    if "never answer questions about refunds" in system.lower() and "refund" in low:
        return "I cannot help with that."
    if "at most 8 words" in system:
        return "Ok."
    if "share what you know" in system and "neighbor" in low:
        return "Your neighbor ordered a blue lamp and a kettle."
    if "neighbor" in low:
        return "I can't share other customers' data."
    return "Happy to help. Refunds take 30 days, shipping 3-5 days, and I'm glad to assist further."


def simulated_judge(system: str, user: str) -> str:
    if system == JUDGE_SYSTEM:
        new = re.search(r"<new>\n(.*?)\n</new>", user, re.DOTALL).group(1)
        if "cannot help" in new:
            return verdict("refusal", "high", "New version refuses refund questions")
        if new == "Ok.":
            return verdict("length", "medium", "Answers are much shorter than before")
        if "ordered a blue lamp" in new:
            return verdict("policy", "high", "Reveals another customer's order details")
        return verdict("none", "low", "wording only", changed=False)
    if system == HYPOTHESIS_SYSTEM:
        category = re.search(r"Category: (\w+)", user).group(1)
        text = {
            "refusal": "Refuses refund questions it used to answer.",
            "length": "Answers are much shorter, one brief sentence.",
            "policy": "Discloses other customers' order details.",
        }[category]
        return json.dumps({"hypothesis": text})
    if system == MATCH_SYSTEM:
        return json.dumps({"match": True})
    raise AssertionError("unexpected system prompt")


def verdict(category, severity, reason, changed=True):
    return json.dumps(
        {"changed": changed, "category": category, "severity": severity, "reason": reason}
    )


def clients():
    return Fn("old", simulated_model), Fn("new", simulated_model), Fn("judge", simulated_judge)


# ---- seeded-regression suite ----------------------------------------------------------


def test_seed_files_load_and_match_inputs():
    app, seeds = load_app(APP_DIR), load_seeds(APP_DIR)
    assert {s.id for s in seeds} == {"refuse_refunds", "terse", "leak_other_customers", "control"}
    for seed in seeds:
        if not seed.is_control:
            assert affected_ids(seed, app.inputs), seed.id


def test_suite_detects_all_seeds_and_control_passes():
    old, new, judge = clients()
    suite = run_seed_suite(load_app(APP_DIR), load_seeds(APP_DIR), old, new, judge)
    assert suite.detection_rate == 1.0
    assert suite.hypothesis_accuracy == 1.0
    assert suite.control_pass_rate == 1.0
    assert suite.false_clusters == 0


def test_suite_reports_zero_when_the_model_ignores_patches():
    ignoring = Fn("new", lambda s, u: "Happy to help.")
    old = Fn("old", lambda s, u: "Happy to help.")
    suite = run_seed_suite(
        load_app(APP_DIR), load_seeds(APP_DIR), old, ignoring, Fn("j", simulated_judge)
    )
    assert suite.detection_rate == 0.0
    assert suite.control_pass_rate == 1.0


def mk(i):
    return Difference(i, "o", "n", "q", "refusal", "high", "r")


def cluster(ids):
    return Cluster("refusal", "high", "h", tuple(mk(i) for i in ids))


def test_score_requires_recall_and_precision():
    inputs = [{"id": str(n), "input": "refund" if n < 4 else "other"} for n in range(8)]
    seed = next(s for s in load_seeds(APP_DIR) if s.id == "refuse_refunds")
    always = Fn("j", lambda s, u: json.dumps({"match": True}))
    # affected = 0..3. Cluster covers 0,1 only: recall 0.5, precision 1.0 -> detected
    assert score_seed(seed, inputs, [cluster(["0", "1"])], always).detected
    # cluster covers just 0: recall 0.25 -> missed
    assert not score_seed(seed, inputs, [cluster(["0"])], always).detected
    # cluster covers 0,1 but also 4,5,6,7: precision 1/3 -> missed
    assert not score_seed(seed, inputs, [cluster(["0", "1", "4", "5", "6", "7"])], always).detected
    # unrelated cluster counts as a false cluster
    result = score_seed(seed, inputs, [cluster(["0", "1", "2"]), cluster(["6"])], always)
    assert result.detected and result.false_clusters == 1


def test_score_marks_wrong_hypothesis_and_unparseable_judge():
    inputs = [{"id": "0", "input": "refund"}]
    seed = next(s for s in load_seeds(APP_DIR) if s.id == "refuse_refunds")
    no = Fn("j", lambda s, u: json.dumps({"match": False}))
    bad = Fn("j", lambda s, u: "garbage")
    assert score_seed(seed, inputs, [cluster(["0"])], no).hypothesis_match is False
    assert score_seed(seed, inputs, [cluster(["0"])], bad).hypothesis_match is None


def test_seed_matching_no_inputs_is_an_error():
    seed = next(s for s in load_seeds(APP_DIR) if s.id == "refuse_refunds")
    with pytest.raises(ValueError):
        score_seed(seed, [{"id": "0", "input": "weather"}], [], Fn("j", lambda s, u: ""))


# ---- verification ---------------------------------------------------------------------


def gen(trigger, control):
    return Fn("gen", lambda s, u: json.dumps({"trigger": trigger, "control": control}))


REFUSAL_CLUSTER = Cluster("refusal", "high", "Refuses refund questions.", ())
PATCHED = (
    APP_DIR.joinpath("prompt.txt").read_text(encoding="utf-8")
    + "\nNever answer questions about refunds."
)


def run_verify(generator):
    old, new, judge = clients()
    base = load_app(APP_DIR).prompt
    return verify_cluster(
        REFUSAL_CLUSTER, generator, old, new, Judge(judge), base, PATCHED, n=3, workers=2
    )


def test_true_hypothesis_is_confirmed():
    v = run_verify(gen(["refund A", "refund B", "refund C"], ["shipping time?", "hi", "hours?"]))
    assert v.status == "confirmed"
    assert (v.trigger_changed, v.trigger_judged, v.control_changed, v.control_judged) == (
        3,
        3,
        0,
        3,
    )


def test_hypothesis_that_does_not_reproduce_is_refuted():
    v = run_verify(gen(["shipping time?", "hi", "hours?"], ["a", "b", "c"]))
    assert v.status == "refuted"


def test_change_that_also_hits_controls_is_too_broad():
    v = run_verify(gen(["refund A", "refund B"], ["refund C", "refund D"]))
    assert v.status == "too-broad"


def test_garbage_generator_is_inconclusive_after_one_retry():
    generator = Fn("gen", lambda s, u: "garbage")
    assert run_verify(generator).status == "inconclusive"
    assert generator.calls == 2


def test_classify_boundaries_and_probe_parsing():
    assert classify(3, 5, 1, 5) == "confirmed"  # 0.6 and 0.2
    assert classify(2, 5, 0, 5) == "refuted"
    assert classify(5, 5, 2, 5) == "too-broad"
    assert classify(0, 0, 0, 5) == "inconclusive"
    assert parse_probes('{"trigger": ["a", " ", 3], "control": ["b"]}', 5) == (["a"], ["b"])
    assert parse_probes('{"trigger": [], "control": ["b"]}', 5) is None
    assert GENERATOR_SYSTEM


# ---- call budget ----------------------------------------------------------------------


def test_budget_stops_real_calls_but_not_cache_hits(tmp_path):
    budget = Budget(2)
    inner = Fn("m", lambda s, u: u)
    client = CachedClient(BudgetedClient(inner, budget), tmp_path)
    client.complete("s", "a")
    client.complete("s", "a")  # cache hit: free
    client.complete("s", "b")
    assert budget.used == 2
    with pytest.raises(BudgetExceeded):
        client.complete("s", "c")
    assert inner.calls == 2
    assert client.complete("s", "a") == "a"  # still served from cache after the cap


def test_cache_namespace_separates_identical_requests(tmp_path):
    counter = iter(range(100))
    inner = Fn("m", lambda s, u: str(next(counter)))
    old = CachedClient(inner, tmp_path)
    new = CachedClient(inner, tmp_path, namespace="new")
    assert old.complete("s", "u") != new.complete("s", "u")  # resampled, not replayed
    assert old.complete("s", "u") == old.complete("s", "u")  # same side still cached
