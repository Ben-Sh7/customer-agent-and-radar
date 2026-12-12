"""Every example app must be well formed. The extractor suite runs on a SIMULATED model."""

import json
import re
from pathlib import Path

import pytest

from radar.appio import load_app
from radar.cluster import HYPOTHESIS_SYSTEM
from radar.compare import JUDGE_SYSTEM
from radar.evalsuite import MATCH_SYSTEM, affected_ids, load_seeds, run_seed_suite

EXAMPLES = Path(__file__).parent.parent / "examples"
APPS = sorted(p for p in EXAMPLES.iterdir() if p.is_dir())


@pytest.mark.parametrize("app_dir", APPS, ids=lambda p: p.name)
def test_example_app_is_well_formed(app_dir):
    app = load_app(app_dir)
    assert app.prompt and app.inputs
    seeds = load_seeds(app_dir)
    assert sum(s.is_control for s in seeds) == 1, "exactly one control seed"
    assert len(seeds) >= 3
    assert len({s.id for s in seeds}) == len(seeds)
    for seed in seeds:
        if seed.is_control:
            assert not seed.prompt_patch
        else:
            assert seed.prompt_patch and seed.expected_cluster
            assert affected_ids(seed, app.inputs), f"{seed.id} matches no inputs"


def test_there_are_at_least_three_example_apps():
    assert {p.name for p in APPS} >= {"support_bot", "extractor", "summarizer"}


class Fn:
    def __init__(self, name, fn):
        self.name, self._fn = name, fn

    def complete(self, system, user):
        return self._fn(system, user)


def extractor_model(system: str, user: str) -> str:
    obj = {"order_id": "X1", "customer_name": "N", "issue_type": "other", "requested_action": "a"}
    if "sounds angry" in system and "unacceptable" in user.lower():
        return "I am so sorry."
    if "Omit the requested_action" in system:
        del obj["requested_action"]
    text = json.dumps(obj)
    if "Begin your reply with one sentence" in system:
        text = "Sure, here is the data: " + text
    return text


def no_judge_needed(system: str, user: str) -> str:
    assert system != JUDGE_SYSTEM, "format changes must be decided by deterministic checks"
    if system == HYPOTHESIS_SYSTEM:
        category = re.search(r"Category: (\w+)", user).group(1)
        return json.dumps({"hypothesis": f"The {category} of the output changed."})
    assert system == MATCH_SYSTEM
    return json.dumps({"match": True})


def test_extractor_suite_is_decided_by_checks_alone():
    app_dir = EXAMPLES / "extractor"
    suite = run_seed_suite(
        load_app(app_dir),
        load_seeds(app_dir),
        Fn("old", extractor_model),
        Fn("new", extractor_model),
        Fn("judge", no_judge_needed),
    )
    assert suite.detection_rate == 1.0
    assert suite.control_pass_rate == 1.0
    assert suite.false_clusters == 0
