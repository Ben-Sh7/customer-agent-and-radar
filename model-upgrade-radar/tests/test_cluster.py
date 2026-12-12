import json

from radar.clients import FakeClient
from radar.cluster import (
    HYPOTHESIS_SYSTEM,
    Cluster,
    build_hypothesis_prompt,
    cluster_differences,
    group_by_similarity,
    parse_hypothesis,
)
from radar.compare import Difference
from radar.report import decide


class CountingClient:
    name = "h"

    def __init__(self, reply: str) -> None:
        self.reply = reply
        self.calls = 0

    def complete(self, system: str, user: str) -> str:
        assert system == HYPOTHESIS_SYSTEM
        self.calls += 1
        return self.reply


def diff(i: str, category: str, severity: str, reason: str) -> Difference:
    return Difference(i, "old", "new", f"input {i}", category, severity, reason)


REFUSALS = [
    diff("r1", "content", "high", "New version refuses refund questions"),
    diff("r2", "content", "high", "New version refuses to answer refund request"),
    diff("r3", "content", "medium", "The new response refuses the refund question"),
]
SHORTER = [
    diff("s1", "content", "low", "Answer is much shorter and omits shipping details"),
    diff("s2", "content", "low", "Much shorter answer, shipping details omitted"),
]


def test_similar_reasons_group_and_unrelated_split():
    groups = group_by_similarity(REFUSALS + SHORTER)
    ids = sorted(sorted(d.input_id for d in g) for g in groups)
    assert ids == [["r1", "r2", "r3"], ["s1", "s2"]]


def test_categories_are_never_merged():
    same_text = [
        diff("a", "refusal", "high", "refuses refund"),
        diff("b", "tone", "low", "refuses refund"),
    ]
    clusters = cluster_differences(same_text, client=None)
    assert sorted(c.category for c in clusters) == ["refusal", "tone"]


def test_one_hypothesis_call_per_cluster_and_sorted_by_severity():
    client = CountingClient(json.dumps({"hypothesis": "Pattern."}))
    clusters = cluster_differences(SHORTER + REFUSALS, client)
    assert client.calls == 2
    assert [len(c.members) for c in clusters] == [3, 2]  # high severity first
    assert clusters[0].severity == "high"  # max over members
    assert all(c.source == "llm" for c in clusters)


def test_invalid_hypothesis_falls_back_to_most_common_reason():
    client = CountingClient("garbage")
    clusters = cluster_differences(REFUSALS[:1] * 1 + [REFUSALS[0]], client)
    assert client.calls == 2  # one retry, then fallback
    assert clusters[0].source == "fallback"
    assert clusters[0].hypothesis == REFUSALS[0].reason


def test_unjudged_cluster_needs_no_llm_call():
    client = CountingClient("never used")
    clusters = cluster_differences([Difference("u", "a", "b", "q", "unjudged")], client)
    assert client.calls == 0
    assert clusters[0].source == "unjudged"


def test_no_client_uses_fallback_and_empty_input_gives_no_clusters():
    assert cluster_differences([], FakeClient("h", {})) == []
    clusters = cluster_differences(SHORTER, client=None)
    assert clusters[0].source == "fallback"


def test_parse_hypothesis_validation():
    assert parse_hypothesis('{"hypothesis": " Refuses. "}') == "Refuses."
    assert parse_hypothesis('{"hypothesis": ""}') is None
    assert parse_hypothesis('{"hypothesis": 5}') is None
    assert parse_hypothesis("nope") is None
    assert parse_hypothesis(json.dumps({"hypothesis": "x" * 500})) is None


def cluster_with(severity: str, source: str = "llm") -> Cluster:
    return Cluster("content", severity, "h", (), source)


def test_decision_rules():
    assert decide([]) == "go"
    assert decide([cluster_with("low")]) == "go"
    assert decide([cluster_with("low"), cluster_with("medium")]) == "review"
    assert decide([cluster_with("", "unjudged")]) == "review"
    assert decide([cluster_with("medium"), cluster_with("high")]) == "no-go"


def test_the_hypothesis_prompt_shows_tool_changes_for_bots():
    with_tools = Difference(
        "a",
        "old",
        "new",
        "q",
        "tools",
        "high",
        "Stopped calling a tool it used before",
        "check",
        "lookup_device(serial=NR1-1001)",
        "",
    )
    prompt = build_hypothesis_prompt([with_tools], "tools")
    assert "<old_tools>lookup_device(serial=NR1-1001)</old_tools>" in prompt
    assert "<new_tools>(none)</new_tools>" in prompt
    assert "_tools>" not in build_hypothesis_prompt([diff("b", "content", "low", "r")], "content")
