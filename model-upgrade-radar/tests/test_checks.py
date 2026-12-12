import json

from radar.compare import Judge, check_pair, find_differences
from radar.runner import Result


class Boom:
    """A judge client that must never be called."""

    name = "boom"

    def complete(self, system, user):
        raise AssertionError("judge was called but a deterministic check should have decided")


WORDS_20 = " ".join(["word"] * 20)
WORDS_3 = "just three words"
OBJ = json.dumps({"a": 1, "b": 2})


def test_valid_json_becoming_invalid_is_a_high_format_change():
    v = check_pair(OBJ, f"Sure! Here it is: {OBJ}")
    assert (v.category, v.severity, v.source) == ("format", "high", "check")


def test_code_fenced_json_counts_as_json():
    assert check_pair(f"```json\n{OBJ}\n```", OBJ) is None  # same keys, still valid


def test_changed_json_fields_are_a_medium_format_change():
    v = check_pair(OBJ, json.dumps({"a": 1}))
    assert (v.category, v.severity, v.reason) == ("format", "medium", "JSON fields changed")


def test_changed_json_values_alone_are_left_to_the_judge():
    assert check_pair(OBJ, json.dumps({"a": 9, "b": 8})) is None


def test_plain_text_never_triggers_format_checks():
    assert check_pair("hello world", "not json either") is None


def test_big_length_changes_are_flagged_both_ways():
    assert check_pair(WORDS_20, WORDS_3).reason == "Much shorter output"
    assert check_pair(WORDS_3 + " x" * 2, WORDS_20 * 3).reason == "Much longer output"


def test_small_or_proportionally_small_length_changes_are_ignored():
    assert check_pair("one two three", "one") is None  # ratio is low but delta is tiny
    assert check_pair(WORDS_20, " ".join(["w"] * 14)) is None  # delta < threshold and ratio 0.7


def test_check_hits_skip_the_judge_and_record_the_source():
    old = [Result("a", "q", OBJ)]
    new = [Result("a", "q", "Sorry, I cannot do that.")]
    diffs = find_differences(old, new, Judge(Boom()))
    assert [(d.category, d.source) for d in diffs] == [("format", "check")]


def test_checks_can_be_disabled():
    class Always:
        name = "j"

        def complete(self, system, user):
            return json.dumps(
                {"changed": False, "category": "none", "severity": "low", "reason": "same"}
            )

    old, new = [Result("a", "q", OBJ)], [Result("a", "q", "prose")]
    assert find_differences(old, new, Judge(Always(), use_checks=False)) == []
