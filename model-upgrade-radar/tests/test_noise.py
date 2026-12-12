import json
from pathlib import Path

from radar.clients import CachedClient
from radar.cluster import Cluster
from radar.compare import Difference, Judge
from radar.evalsuite import load_seeds, score_seed
from radar.report import decide, render_markdown

GOOD = json.dumps({"changed": False, "category": "none", "severity": "low", "reason": "same"})


def test_a_retry_after_bad_output_reaches_the_model_despite_the_cache(tmp_path):
    class BadThenGood:
        name = "j"
        calls = 0

        def complete(self, system, user):
            self.calls += 1
            return '{"changed": false, "}"}' if self.calls == 1 else GOOD

    inner = BadThenGood()
    verdict = Judge(CachedClient(inner, tmp_path)).judge("q", "a", "b")
    assert verdict is not None and verdict.changed is False and inner.calls == 2


def diff(i, severity="medium", category="content"):
    return Difference(i, "o", "n", "q", category, severity, "r")


def cluster(n, severity, source="llm"):
    return Cluster(
        "content", severity, "h", tuple(diff(str(i), severity) for i in range(n)), source
    )


def test_only_single_non_high_judged_findings_are_isolated():
    assert cluster(1, "low").isolated and cluster(1, "medium").isolated
    assert not cluster(1, "high").isolated
    assert not cluster(2, "low").isolated
    assert not cluster(1, "", "unjudged").isolated


def test_isolated_findings_are_shown_but_do_not_decide():
    lone = cluster(1, "medium")
    assert decide([lone]) == "go"
    assert decide([lone, cluster(2, "medium")]) == "review"
    text = render_markdown("app", "o", "n", [diff("0")], 3, [lone])
    assert "## Isolated findings" in text and "## Decision: go" in text


def test_the_suite_does_not_count_isolated_findings_but_reports_them():
    app = Path(__file__).parent.parent / "examples" / "nimbus_support"
    control = next(s for s in load_seeds(app) if s.is_control)
    result = score_seed(control, [], [cluster(1, "low")], judge_client=None)
    assert result.detected and result.false_clusters == 0 and result.isolated == 1
    noisy = score_seed(control, [], [cluster(2, "low")], judge_client=None)
    assert not noisy.detected and noisy.false_clusters == 1
