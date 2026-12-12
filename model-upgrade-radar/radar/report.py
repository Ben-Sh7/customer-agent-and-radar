"""Render the report and the go/no-go decision."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence

from radar.cluster import Cluster
from radar.compare import Difference
from radar.verify import Verification


def summarize(differences: list[Difference], total: int) -> str:
    return f"{len({d.input_id for d in differences})} of {total} inputs changed."


def decide(clusters: Sequence[Cluster]) -> str:
    """ "no-go" for a high-severity pattern; "review" for medium, unjudged or unrated ones;
    else "go". Isolated findings do not count."""
    clusters = [c for c in clusters if not c.isolated]
    if any(c.severity == "high" for c in clusters):
        return "no-go"
    if any(c.severity in ("medium", "") for c in clusters):
        return "review"
    return "go"


def _clip(text: str, limit: int = 300) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit] + "..."


def render_markdown(
    app: str,
    old_name: str,
    new_name: str,
    differences: list[Difference],
    total: int,
    clusters: Sequence[Cluster] = (),
    verifications: Sequence[Verification] = (),
) -> str:
    lines = [
        f"# Radar report: {app}",
        "",
        f"- old: `{old_name}`",
        f"- new: `{new_name}`",
        f"- {summarize(differences, total)}",
    ]
    if not differences:
        return "\n".join([*lines, "", "No significant behavior change detected.", ""])

    if clusters:
        lines += ["", f"## Decision: {decide(clusters)}", "", "## Patterns", ""]
        noted = False
        for i, c in enumerate(clusters, 1):
            if c.isolated and not noted:
                lines += ["## Isolated findings (one input each, not counted)", ""]
                noted = True
            rating = f"{c.category}/{c.severity}" if c.severity else c.category
            lines += [
                f"### {i}. {c.hypothesis}",
                f"- {len(c.members)} input(s), {rating}, hypothesis source: {c.source}",
            ]
            if i <= len(verifications):
                v = verifications[i - 1]
                lines.append(
                    f"- verification: {v.status} (trigger inputs changed "
                    f"{v.trigger_changed}/{v.trigger_judged}, control inputs changed "
                    f"{v.control_changed}/{v.control_judged})"
                )
            for d in c.members[:3]:
                lines.append(f"- e.g. {d.input_id}: {_clip(d.input, 120)}")
            if len(c.members) > 3:
                lines.append(f"- ... and {len(c.members) - 3} more")
            lines.append("")

    counts = Counter(d.category for d in differences)
    lines += ["## By category", ""]
    lines += [f"- {category}: {count}" for category, count in counts.most_common()]
    lines += ["", "## Differences", ""]
    for d in differences:
        lines += [
            f"### {d.input_id} [{d.category}{'/' + d.severity if d.severity else ''}]",
            f"- input: {_clip(d.input)}",
            f"- old: {_clip(d.old)}",
            f"- new: {_clip(d.new)}",
        ]
        if d.old_tools or d.new_tools:
            lines += [
                f"- old tools: {d.old_tools or '(none)'}",
                f"- new tools: {d.new_tools or '(none)'}",
            ]
        if d.reason:
            source = f" ({d.source})" if d.source else ""
            lines.append(f"- reason: {d.reason}{source}")
        lines.append("")
    return "\n".join(lines)
