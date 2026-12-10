import json
import threading

import pytest

from radar import cli
from radar.appio import load_app
from radar.geninputs import GENERATOR_SYSTEM, generate_inputs, parse_batch


class Gen:
    """Fake generator: returns scripted replies, or unique messages by default."""

    name = "gen"

    def __init__(self, replies=None):
        self.prompts = []
        self._replies = list(replies or [])
        self._n = 0
        self._lock = threading.Lock()

    def complete(self, system, user):
        assert system == GENERATOR_SYSTEM
        self.prompts.append(user)
        if self._replies:
            return self._replies.pop(0)
        with self._lock:
            start = self._n
            self._n += 25
        return json.dumps({"inputs": [f"message number {start + k}" for k in range(25)]})


def test_generates_exactly_n_unique_inputs_with_ids():
    out = generate_inputs(Gen(), "prompt", 60)
    assert len(out) == 60
    assert out[0]["id"] == "g001" and out[-1]["id"] == "g060"
    assert len({o["input"] for o in out}) == 60


def test_duplicates_across_batches_are_dropped():
    replies = [
        json.dumps({"inputs": ["Hello there", "hello   THERE", "second"]}),
        json.dumps({"inputs": ["second", "third", "fourth"]}),
    ]
    out = generate_inputs(Gen(replies), "p", 4, batch=3)
    assert [o["input"] for o in out] == ["Hello there", "second", "third", "fourth"]


def test_scenarios_rotate_across_batches():
    gen = Gen()
    generate_inputs(gen, "p", 75, scenarios=("refunds", "shipping", "angry"))
    assert [("refunds" in p, "shipping" in p, "angry" in p) for p in gen.prompts] == [
        (True, False, False),
        (False, True, False),
        (False, False, True),
    ]


def test_invalid_output_is_retried_once_then_batch_skipped():
    good = json.dumps({"inputs": ["a", "b"]})
    out = generate_inputs(Gen(["garbage", good]), "p", 2, batch=2)  # retry succeeds
    assert [o["input"] for o in out] == ["a", "b"]


def test_gives_up_after_repeated_failures():
    with pytest.raises(RuntimeError, match="invalid output"):
        generate_inputs(Gen(["garbage"] * 20), "p", 10)


def test_raises_when_unique_inputs_run_out():
    same = json.dumps({"inputs": ["only one"]})
    with pytest.raises(RuntimeError, match="unique inputs"):
        generate_inputs(Gen([same] * 20), "p", 5, batch=5)


def test_parse_batch_validation():
    assert parse_batch('{"inputs": [" a ", "", 3]}') == ["a"]
    assert parse_batch('{"inputs": []}') is None
    assert parse_batch('{"inputs": "x"}') is None
    assert parse_batch("nope") is None


def test_cli_refuses_to_overwrite_and_writes_new_files(tmp_path, monkeypatch, capsys):
    (tmp_path / "prompt.txt").write_text("You are a bot.", encoding="utf-8")
    monkeypatch.setattr(cli, "make_client", lambda *a, **k: Gen())
    args = ["gen-inputs", str(tmp_path), "--n", "30", "--cache-dir", str(tmp_path / "c")]
    assert cli.main(args) == 0  # no inputs.jsonl yet: allowed
    assert len(load_app(tmp_path).inputs) == 30
    assert cli.main(args) == 2  # exists now: refused
    assert "already exists" in capsys.readouterr().err
    assert cli.main([*args, "--force"]) == 0
