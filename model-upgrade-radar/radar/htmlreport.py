"""Static, single-file HTML report. No JavaScript, no network, safe to open from disk.

Everything that came from a model or an input file is untrusted and is HTML-escaped. The page
also carries a Content-Security-Policy that forbids scripts and any network access, so even a
missed escape cannot run code or exfiltrate data.
"""

from __future__ import annotations

from collections.abc import Sequence
from html import escape

from radar.cluster import Cluster
from radar.compare import Difference
from radar.report import decide
from radar.verify import Verification

MAX_EXAMPLES_SHOWN = 50

CSS = """
:root{--bg:#f6f7f9;--surface:#fff;--text:#1b1f24;--muted:#5b6571;--line:#dde1e6;
--go:#146c43;--go-bg:#dff3e8;--review:#8a5a00;--review-bg:#fdf0d2;--nogo:#a1262b;--nogo-bg:#fbe1e2;
--low:#4a5561;--low-bg:#e8ebef;--accent:#2f5fd0}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#111418;--surface:#1a1f26;
--text:#e6e9ee;--muted:#9aa5b1;--line:#2c333c;--go:#6fd3a0;--go-bg:#16372a;--review:#f0c36a;
--review-bg:#3a2d10;--nogo:#ff8e92;--nogo-bg:#401a1c;--low:#b3bcc7;--low-bg:#2a313a;--accent:#8fb0ff}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:16px/1.5 system-ui,-apple-system,"Segoe UI",
Roboto,sans-serif}
main{max-width:960px;margin:0 auto;padding:24px 16px 64px}
h1{font-size:1.5rem;margin:0 0 4px}
h2{font-size:1.1rem;margin:32px 0 12px}
.meta{color:var(--muted);margin:0 0 20px;overflow-wrap:anywhere}
.banner{background:var(--review-bg);color:var(--review);border:1px solid var(--line);
border-radius:8px;padding:10px 14px;margin:0 0 16px;font-weight:600}
.summary{display:flex;flex-wrap:wrap;gap:12px;margin:0 0 8px}
.stat,.decision{background:var(--surface);border:1px solid var(--line);border-radius:10px;
padding:12px 16px;min-width:140px}
.stat b{display:block;font-size:1.5rem}
.stat span,.decision span{color:var(--muted);font-size:.85rem}
.decision b{display:block;font-size:1.5rem}
.decision.go b{color:var(--go)}.decision.review b{color:var(--review)}
.decision.no-go b{color:var(--nogo)}
.card{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:16px;
margin:0 0 16px}
.card h3{margin:0 0 8px;font-size:1.05rem;overflow-wrap:anywhere}
.pills{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 8px}
.pill{border-radius:999px;padding:2px 10px;font-size:.8rem;font-weight:600;background:var(--low-bg);
color:var(--low)}
.pill.high{background:var(--nogo-bg);color:var(--nogo)}
.pill.medium{background:var(--review-bg);color:var(--review)}
.pill.confirmed{background:var(--go-bg);color:var(--go)}
.pill.refuted,.pill.too-broad{background:var(--nogo-bg);color:var(--nogo)}
.verif{color:var(--muted);font-size:.9rem;margin:0 0 8px}
details{border-top:1px solid var(--line);padding:8px 0}
summary{cursor:pointer;font-weight:600;overflow-wrap:anywhere}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:8px 0}
@media (max-width:640px){.cols{grid-template-columns:1fr}}
.col{background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:8px 10px}
.col h4{margin:0 0 4px;font-size:.8rem;color:var(--muted);text-transform:uppercase}
pre{margin:0;white-space:pre-wrap;overflow-wrap:anywhere;font:inherit}
.reason{color:var(--muted);font-size:.9rem;margin:4px 0 0}
.empty{background:var(--go-bg);color:var(--go);border-radius:10px;padding:16px;font-weight:600}
"""


def _pill(text: str, kind: str = "") -> str:
    return f'<span class="pill {escape(kind)}">{escape(text)}</span>'


def _example(d: Difference) -> str:
    source = f" ({escape(d.source)})" if d.source else ""
    reason = f'<p class="reason">{escape(d.reason)}{source}</p>' if d.reason else ""
    tools = (
        f'<p class="reason">Old tools: {escape(d.old_tools or "(none)")}<br>'
        f"New tools: {escape(d.new_tools or '(none)')}</p>"
        if d.old_tools or d.new_tools
        else ""
    )
    return (
        f"<details><summary>{escape(d.input_id)}: {escape(_clip(d.input))}</summary>"
        f'<div class="cols">'
        f'<div class="col"><h4>Old</h4><pre>{escape(d.old)}</pre></div>'
        f'<div class="col"><h4>New</h4><pre>{escape(d.new)}</pre></div>'
        f"</div>{tools}{reason}</details>"
    )


def _clip(text: str, limit: int = 110) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit] + "..."


def _cluster_card(i: int, c: Cluster, v: Verification | None) -> str:
    pills = [_pill(c.category)]
    if c.severity:
        pills.append(_pill(f"{c.severity} severity", c.severity))
    pills.append(_pill(f"{len(c.members)} input(s)"))
    pills.append(_pill(f"source: {c.source}"))
    verification = ""
    if v is not None:
        pills.append(_pill(f"verification: {v.status}", v.status))
        verification = (
            f'<p class="verif">Trigger inputs changed {v.trigger_changed}/{v.trigger_judged}; '
            f"control inputs changed {v.control_changed}/{v.control_judged}.</p>"
        )
    shown = c.members[:MAX_EXAMPLES_SHOWN]
    more = len(c.members) - len(shown)
    tail = f'<p class="verif">... and {more} more not shown.</p>' if more > 0 else ""
    return (
        f'<section class="card"><h3>{i}. {escape(c.hypothesis)}</h3>'
        f'<div class="pills">{"".join(pills)}</div>{verification}'
        f"{''.join(_example(d) for d in shown)}{tail}</section>"
    )


def render_html(
    app: str,
    old_name: str,
    new_name: str,
    differences: list[Difference],
    total: int,
    clusters: Sequence[Cluster] = (),
    verifications: Sequence[Verification] = (),
    banner: str = "",
) -> str:
    decision = decide(clusters) if differences else "go"
    banner_html = f'<p class="banner">{escape(banner)}</p>' if banner else ""
    if differences:
        cards = [
            _cluster_card(i, c, verifications[i - 1] if i <= len(verifications) else None)
            for i, c in enumerate(clusters, 1)
        ]
        counted = sum(not c.isolated for c in clusters)  # isolated ones are sorted last
        if counted < len(cards):
            cards.insert(counted, "<h2>Isolated findings (one input each, not counted)</h2>")
        body = f"<h2>Patterns</h2>{''.join(cards)}"
    else:
        body = '<p class="empty">No significant behavior change detected.</p>'
    return (
        "<!doctype html>\n"
        '<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
        "style-src 'unsafe-inline'\">"
        f"<title>Radar report: {escape(app)}</title><style>{CSS}</style></head><body><main>"
        f"<h1>Radar report: {escape(app)}</h1>"
        f'<p class="meta">old: {escape(old_name)} &nbsp;|&nbsp; new: {escape(new_name)}</p>'
        f"{banner_html}"
        '<div class="summary">'
        f'<div class="decision {escape(decision)}"><span>Decision</span><b>{escape(decision)}</b></div>'
        f'<div class="stat"><b>{len({d.input_id for d in differences})} / {total}</b><span>inputs changed</span></div>'
        f'<div class="stat"><b>{sum(not c.isolated for c in clusters)}</b><span>patterns</span></div>'
        "</div>"
        f"{body}</main></body></html>\n"
    )
