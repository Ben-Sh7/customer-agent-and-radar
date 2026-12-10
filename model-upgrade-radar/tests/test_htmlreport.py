import json
import re

from radar import cli
from radar.cluster import Cluster
from radar.compare import JUDGE_SYSTEM, Difference
from radar.htmlreport import render_html
from radar.verify import Verification

EVIL = '<script>alert("x")</script><img src=x onerror=alert(1)>'


def diff(i="d1", **kw):
    base = {
        "input": f"in {EVIL}",
        "category": "refusal",
        "severity": "high",
        "reason": f"why {EVIL}",
    }
    base.update(kw)
    return Difference(i, f"old {EVIL}", f"new {EVIL}", **base)


def page(**kw):
    d = diff()
    cluster = Cluster("refusal", "high", f"Refuses {EVIL}", (d,))
    args = {
        "app": f"app {EVIL}",
        "old_name": f"old {EVIL}",
        "new_name": f"new {EVIL}",
        "differences": [d],
        "total": 5,
        "clusters": [cluster],
        "verifications": [Verification(f"h {EVIL}", "confirmed", 4, 5, 0, 5)],
    }
    args.update(kw)
    return render_html(**args)


def test_untrusted_text_is_escaped_everywhere():
    html = page(banner=f"note {EVIL}")
    assert "<script" not in html and "<img" not in html  # no real tags survive
    assert "&lt;img src=x onerror=alert(1)&gt;" in html  # shown as inert text
    assert html.count("&lt;script&gt;") >= 6  # app, models, banner, hypothesis, input, texts


def test_page_forbids_scripts_and_network_with_csp():
    html = page()
    assert "default-src 'none'" in html
    assert "<script" not in html.lower()
    assert not re.search(r"(src|href)=\"https?://", html)


def test_shows_decision_patterns_and_verification():
    html = page()
    assert "no-go" in html and "1 / 5" in html
    assert "verification: confirmed" in html
    assert "Trigger inputs changed 4/5" in html
    assert "<h4>Old</h4>" in html and "<h4>New</h4>" in html


def test_no_changes_shows_a_go_decision_and_message():
    html = render_html("app", "o", "n", [], 5)
    assert "No significant behavior change detected." in html
    assert 'class="decision go"' in html


def test_very_long_clusters_are_truncated_with_a_note():
    members = tuple(diff(f"d{i}") for i in range(70))
    cluster = Cluster("refusal", "high", "h", members)
    html = render_html("a", "o", "n", list(members), 70, [cluster])
    assert html.count("<details>") == 50
    assert "and 20 more not shown" in html


def test_cli_writes_html_next_to_markdown(tmp_path, monkeypatch, capsys):
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "prompt.txt").write_text("p", encoding="utf-8")
    (tmp_path / "app" / "inputs.jsonl").write_text(
        json.dumps({"id": "a", "input": f"q {EVIL}"}) + "\n", encoding="utf-8"
    )

    class Fn:
        def __init__(self, name, fn):
            self.name, self._fn = name, fn

        def complete(self, system, user):
            return self._fn(system, user)

    def judge(system, user):
        if system == JUDGE_SYSTEM:
            return json.dumps(
                {"changed": True, "category": "refusal", "severity": "high", "reason": "r"}
            )
        return json.dumps({"hypothesis": "Refuses things."})

    clients = {
        "o": Fn("o", lambda s, u: "Happy to help."),
        "n": Fn("n", lambda s, u: f"No. {EVIL}"),
        "j": Fn("j", judge),
    }
    monkeypatch.setattr(cli, "make_client", lambda model, *a, **k: clients[model])
    out = tmp_path / "runs"
    code = cli.main(
        [
            "run",
            str(tmp_path / "app"),
            "--old",
            "o",
            "--new",
            "n",
            "--judge",
            "j",
            "--out",
            str(out),
        ]
    )
    assert code == 1  # no-go
    html_files = list(out.glob("*/report.html"))
    assert len(html_files) == 1 and list(out.glob("*/report.md"))
    html = html_files[0].read_text(encoding="utf-8")
    assert "Refuses things." in html and "<script" not in html
    assert "report.html" in capsys.readouterr().out
