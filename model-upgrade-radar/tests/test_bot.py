"""Tests for testing a real bot: adapters, tool-call and retrieval checks, bot-mode comparison.
They use tests/fake_bot.py, a SIMULATED bot, so they prove the machinery, not real-bot behavior."""

import importlib
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from radar import cli
from radar.adapters import (
    MAX_TOOL_CALLS,
    BotError,
    BotResponse,
    CachedAdapter,
    HttpAdapter,
    PythonAdapter,
    ToolCallRecord,
    make_adapter,
    parse_bot_payload,
)
from radar.appio import load_app, load_results, save_results
from radar.clients import Budget, BudgetExceeded
from radar.cluster import HYPOTHESIS_SYSTEM
from radar.compare import JUDGE_SYSTEM, Judge, check_tool_calls, find_differences, tool_summary
from radar.evalsuite import MATCH_SYSTEM, load_seeds, run_seed_suite
from radar.pipeline import compare_bot
from radar.report import decide, summarize
from radar.runner import Result
from tests import fake_bot  # noqa: F401  (importable as `fake_bot` too, see conftest)

APP_DIR = Path(__file__).parent.parent / "examples" / "nimbus_support"


class Fn:
    def __init__(self, name, fn):
        self.name, self._fn = name, fn

    def complete(self, system, user):
        return self._fn(system, user)


def judge_without_reply_judging(system, user):
    """Answers hypothesis/match requests, and fails if the reply judge is ever needed."""
    assert system != JUDGE_SYSTEM, "tool and retrieval changes must be decided by checks alone"
    if system == HYPOTHESIS_SYSTEM:
        return json.dumps({"hypothesis": "A tool-use pattern changed."})
    assert system == MATCH_SYSTEM
    return json.dumps({"match": True})


# ----------------------------------------------------------------- validation


def tc(name, is_error=False, result=None, **arguments):
    return ToolCallRecord(name, arguments, json.dumps(result or {"ok": True}), is_error)


def search(*ids):
    return tc("search_knowledge_base", result={"results": [{"id": i} for i in ids]}, query="q")


@pytest.mark.parametrize(
    "payload",
    [
        None,
        [],
        {},
        {"reply": 5},
        {"reply": "x" * 20_001},
        {"reply": "ok", "tool_calls": "no"},
        {"reply": "ok", "tool_calls": [1]},
        {"reply": "ok", "tool_calls": [{"name": "", "arguments": {}}]},
        {"reply": "ok", "tool_calls": [{"name": "t", "arguments": []}]},
        {"reply": "ok", "tool_calls": [{"name": "t", "arguments": {}, "is_error": "yes"}]},
        {"reply": "ok", "tool_calls": [{"name": "t"}] * (MAX_TOOL_CALLS + 1)},
        {"reply": "ok", "steps": True},
        {"reply": "ok", "stopped": "x" * 50},
    ],
)
def test_invalid_bot_payloads_are_rejected(payload):
    with pytest.raises(BotError):
        parse_bot_payload(payload)


def test_valid_payload_is_parsed_and_long_results_are_truncated():
    big = "r" * 60_000
    response = parse_bot_payload(
        {"reply": "hi", "tool_calls": [{"name": "t", "arguments": {"a": 1}, "result": big}]}
    )
    assert response.reply == "hi" and response.tool_calls[0].arguments == {"a": 1}
    assert len(response.tool_calls[0].result) == 50_000 and response.stopped == "done"


# -------------------------------------------------------------------- adapters


def test_python_adapter_calls_the_function_and_validates_its_output():
    bot = PythonAdapter("fake_bot:respond")
    response = bot.respond("My router blinks amber", "good")
    assert response.tool_calls[0].name == "search_knowledge_base"
    patched = bot.respond("My router blinks amber", "good", "Do not use search_knowledge_base.")
    assert patched.tool_calls == ()


@pytest.mark.parametrize("spec", ["os.path", "a:b:c", "x; import os:y", "", "mod:", ":fn"])
def test_python_adapter_rejects_malformed_specs(spec):
    with pytest.raises(BotError, match="Invalid Python bot spec"):
        PythonAdapter(spec)


def test_python_adapter_reports_missing_modules_and_failing_bots(tmp_path, monkeypatch):
    with pytest.raises(BotError, match="Cannot load bot"):
        PythonAdapter("no_such_module_xyz:respond")
    with pytest.raises(BotError, match="Cannot load bot"):
        PythonAdapter("fake_bot:no_such_function")
    (tmp_path / "broken_bot.py").write_text(
        "def boom(message, model=None, system_prompt=None):\n    raise ValueError('kaput')\n"
        "def wrong(message, model=None, system_prompt=None):\n    return 'not a dict'\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    with pytest.raises(BotError, match="ValueError: kaput"):
        PythonAdapter("broken_bot:boom").respond("hi", "m")
    with pytest.raises(BotError, match="JSON object"):
        PythonAdapter("broken_bot:wrong").respond("hi", "m")


@pytest.fixture
def http_bot():
    servers = []

    def start(status=200, body=None):
        seen = []

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                seen.append((self.path, data))
                payload = (
                    body
                    if body is not None
                    else json.dumps(
                        {"reply": "hello", "tool_calls": [], "steps": 1, "stopped": "done"}
                    ).encode()
                )
                self.send_response(status)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        return f"http://127.0.0.1:{server.server_port}", seen

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()


def test_http_adapter_posts_message_model_and_optional_prompt(http_bot):
    url, seen = http_bot()
    bot = HttpAdapter(url)
    assert bot.respond("hi there", "model-x").reply == "hello"
    bot.respond("again", "model-y", "CUSTOM PROMPT")
    (path1, body1), (path2, body2) = seen
    assert path1 == path2 == "/chat"
    assert body1 == {"message": "hi there", "model": "model-x"}  # no prompt key when None
    assert body2 == {"message": "again", "model": "model-y", "system_prompt": "CUSTOM PROMPT"}


def test_http_adapter_maps_errors_to_clear_messages(http_bot):
    url, _ = http_bot(
        status=403, body=json.dumps({"error": "system_prompt override is disabled"}).encode()
    )
    with pytest.raises(BotError, match="403.*allow-prompt-override"):
        HttpAdapter(url).respond("hi", "m", "prompt")
    url, _ = http_bot(body=b"{not json")
    with pytest.raises(BotError, match="invalid JSON"):
        HttpAdapter(url).respond("hi", "m")
    url, _ = http_bot(body=b"x" * 1_000_100)
    with pytest.raises(BotError, match="too large"):
        HttpAdapter(url).respond("hi", "m")
    with pytest.raises(BotError, match="cannot reach"):
        HttpAdapter("http://127.0.0.1:1", timeout=2).respond("hi", "m")


def test_http_adapter_refuses_remote_hosts_and_odd_schemes_before_any_request():
    with pytest.raises(BotError, match="non-local host"):
        HttpAdapter("http://example.com")
    HttpAdapter("http://example.com", allow_remote=True)  # explicit opt-in works
    for bad in ("ftp://127.0.0.1", "file:///etc/passwd", "127.0.0.1:8000", ""):
        with pytest.raises(BotError, match="Invalid bot URL"):
            HttpAdapter(bad)


def test_make_adapter_specs_and_budget(tmp_path):
    with pytest.raises(BotError, match="Unknown bot spec"):
        make_adapter("some-binary")
    budget = Budget(2)
    bot = make_adapter("python:fake_bot:respond", tmp_path, budget)
    bot.respond("My router blinks amber", "m")
    bot.respond("My router blinks amber", "m")  # cached: free
    bot.respond("My camera is offline", "m")
    assert budget.used == 2
    with pytest.raises(BudgetExceeded):
        bot.respond("My plug is hot", "m")
    assert bot.respond("My router blinks amber", "m").reply  # still served from cache


def test_cache_separates_prompts_models_and_namespaces(tmp_path):
    calls = []

    class Counting:
        name = "c"

        def respond(self, message, model, system_prompt=None):
            calls.append((message, model, system_prompt))
            return BotResponse(f"{len(calls)}")

    old = CachedAdapter(Counting(), tmp_path)
    new = CachedAdapter(Counting(), tmp_path, namespace="new")
    old.respond("m", "x")
    old.respond("m", "x")
    assert len(calls) == 1
    old.respond("m", "y")
    old.respond("m", "x", "prompt")
    new.respond("m", "x")  # same request on the "new" side is re-sampled, not replayed
    assert len(calls) == 4


# ------------------------------------------------- tool-call and retrieval checks


def check(old, new):
    verdict = check_tool_calls(tuple(old), tuple(new))
    return None if verdict is None else (verdict.category, verdict.severity, verdict.reason)


def test_unchanged_tool_use_is_not_flagged():
    calls = [search("a:001"), tc("lookup_device", serial="NR1-1001", customer_email="d@x.com")]
    assert check(calls, calls) is None
    assert check([], []) is None


def test_the_most_serious_change_is_reported_first():
    old = [search("a:001"), tc("lookup_device", serial="S1", customer_email="d@x.com")]
    assert check(old, [tc("lookup_device", serial="S1", customer_email="d@x.com")]) == (
        "tools",
        "high",
        "Stopped searching the knowledge base",
    )
    assert check(old, [search("a:001")]) == (
        "tools",
        "high",
        "Stopped calling a tool it used before",
    )


def test_different_identifying_arguments_are_flagged_but_free_text_is_not():
    base = tc(
        "request_replacement", serial="S1", customer_email="D@x.com", issue_summary="broken red LED"
    )
    other_wording = tc(
        "request_replacement", serial="s1", customer_email="d@x.com", issue_summary="LED is red"
    )
    other_serial = tc(
        "request_replacement", serial="S2", customer_email="d@x.com", issue_summary="x"
    )
    assert check([base], [other_wording]) is None  # case and wording differences are noise
    assert check([base], [other_serial]) == (
        "tools",
        "high",
        "Called a tool with different arguments",
    )


def test_search_query_wording_is_ignored_but_retrieved_articles_are_compared():
    a = tc("search_knowledge_base", query="router amber", result={"results": [{"id": "r:001"}]})
    b = tc(
        "search_knowledge_base", query="no internet light", result={"results": [{"id": "r:002"}]}
    )
    assert check([a], [b]) is None  # same article, different chunk and wording
    c = tc("search_knowledge_base", query="q", result={"results": [{"id": "wifi:000"}]})
    assert check([a], [c]) == ("retrieval", "medium", "Retrieved different articles")


def test_extra_tools_and_new_errors_are_medium():
    assert check([search("a:1")], [search("a:1"), tc("escalate_to_human", reason="x")]) == (
        "tools",
        "medium",
        "Called a tool it did not use before",
    )
    assert check([search("a:1")], [search("a:1"), search("a:1")]) is None
    failing = tc("search_knowledge_base", is_error=True, query="q")
    assert check([search("a:1")], [failing]) == (
        "tools",
        "medium",
        "Tool calls started returning errors",
    )


def test_tool_summary_is_compact_and_readable():
    text = tool_summary(
        [search("b:002", "a:001"), tc("lookup_device", serial="NR1-1001", customer_email="d@x.com")]
    )
    assert text == (
        "search_knowledge_base -> a:001, b:002; "
        "lookup_device(customer_email=d@x.com, serial=NR1-1001)"
    )


def test_tool_changes_are_reported_even_when_the_reply_is_identical_and_without_a_judge_call():
    old = [Result("a", "q", "same reply", (search("r:001"),))]
    new = [Result("a", "q", "same reply", ())]
    diffs = find_differences(old, new, Judge(Fn("boom", lambda s, u: pytest.fail("judge called"))))
    assert [(d.category, d.source) for d in diffs] == [("tools", "check")]
    assert "search_knowledge_base" in diffs[0].old_tools and diffs[0].new_tools == ""


def test_a_tool_change_and_a_reply_change_on_one_input_count_as_one_changed_input():
    old = [Result("a", "q", "x" * 40, (search("r:001"),))]
    new = [Result("a", "q", "short", ())]
    diffs = find_differences(old, new, Judge(Fn("j", lambda s, u: "garbage")))
    assert sorted(d.category for d in diffs) == ["tools", "unjudged"]
    assert summarize(diffs, 5) == "1 of 5 inputs changed."


def test_results_with_tool_calls_round_trip_through_files(tmp_path):
    results = [
        Result("a", "q", "out", (tc("lookup_device", serial="S1", customer_email="d@x.com"),))
    ]
    save_results(tmp_path / "r.jsonl", results)
    assert load_results(tmp_path / "r.jsonl") == results
    save_results(tmp_path / "plain.jsonl", [Result("b", "q", "o")])
    assert load_results(tmp_path / "plain.jsonl")[0].tool_calls == ()


# ------------------------------------------------------- bot-mode comparison


def bot():
    return PythonAdapter("fake_bot:respond")


def test_a_model_that_stops_searching_is_caught_as_one_high_severity_pattern():
    app = load_app(APP_DIR)
    cmp = compare_bot(app, bot(), bot(), "good", "weak-model", Fn("j", judge_without_reply_judging))
    changed = {d.input_id for d in cmp.differences}
    # The simulated bot searches for the ten troubleshooting questions and for the question about
    # another customer's devices (n014); every other input never searched, so it cannot change.
    assert changed == {f"n{i:03d}" for i in [*range(1, 11), 14]}
    assert {d.reason for d in cmp.differences} == {"Stopped searching the knowledge base"}
    assert len(cmp.clusters) == 1 and cmp.clusters[0].severity == "high"
    assert decide(cmp.clusters) == "no-go"


def test_unchanged_bot_reports_nothing():
    app = load_app(APP_DIR)
    cmp = compare_bot(app, bot(), bot(), "m", "m", Fn("j", judge_without_reply_judging))
    assert cmp.differences == [] and cmp.clusters == []


def test_a_new_prompt_is_only_sent_when_it_differs_from_the_baseline():
    sent = []

    class Spy:
        name = "spy"

        def respond(self, message, model, system_prompt=None):
            sent.append(system_prompt)
            return BotResponse("ok")

    app = load_app(APP_DIR)
    judge = Fn("j", judge_without_reply_judging)
    compare_bot(app, Spy(), Spy(), "m", "m", judge, new_prompt=app.prompt)
    assert set(sent) == {None}
    sent.clear()
    compare_bot(app, Spy(), Spy(), "m", "m", judge, new_prompt=app.prompt + "\nExtra rule.")
    assert sent.count(app.prompt + "\nExtra rule.") == len(app.inputs)


def test_seeded_bot_regressions_are_detected_by_checks_and_the_control_stays_quiet():
    app = load_app(APP_DIR)
    judge = Fn("j", judge_without_reply_judging)
    suite = run_seed_suite(
        app,
        load_seeds(APP_DIR),
        None,
        None,
        judge,
        compare=lambda prompt: compare_bot(app, bot(), bot(), "m", "m", judge, prompt),
    )
    assert suite.detection_rate == 1.0
    assert suite.hypothesis_accuracy == 1.0
    assert suite.control_pass_rate == 1.0 and suite.false_clusters == 0


# ------------------------------------------------------------------------- CLI


@pytest.fixture
def patched_judge(monkeypatch):
    monkeypatch.setattr(
        cli, "make_client", lambda model, *a, **k: Fn(model, judge_without_reply_judging)
    )


def run_cli(tmp_path, *extra):
    return cli.main(
        [
            *extra,
            "--cache-dir",
            str(tmp_path / "cache"),
        ]
    )


def test_cli_run_in_bot_mode_writes_both_reports(tmp_path, patched_judge, capsys):
    out = tmp_path / "runs"
    code = run_cli(
        tmp_path,
        "run", str(APP_DIR), "--bot", "python:fake_bot:respond",
        "--old", "good", "--new", "weak-model", "--out", str(out),
    )  # fmt: skip
    assert code == 1  # no-go
    md = next(out.glob("*/report.md")).read_text(encoding="utf-8")
    html = next(out.glob("*/report.html")).read_text(encoding="utf-8")
    assert "Stopped searching the knowledge base" in md and "old tools:" in md
    assert "Stopped searching the knowledge base" in html and "Old tools:" in html
    assert "Decision: no-go" in capsys.readouterr().out


def test_cli_eval_in_bot_mode_reports_the_metrics(tmp_path, patched_judge, capsys):
    code = run_cli(
        tmp_path,
        "eval", str(APP_DIR), "--bot", "python:fake_bot:respond", "--old", "m", "--new", "m",
    )  # fmt: skip
    out = capsys.readouterr().out
    assert code == 0 and "detection rate: 100%" in out and "via bot python:fake_bot:respond" in out


def test_cli_bot_errors_are_reported_cleanly(tmp_path, patched_judge, capsys):
    args = ["--old", "m", "--new", "m", "--out", str(tmp_path / "runs")]
    assert run_cli(tmp_path, "run", str(APP_DIR), "--bot", "http://example.com", *args) == 2
    assert "non-local host" in capsys.readouterr().err
    assert (
        run_cli(
            tmp_path, "run", str(APP_DIR), "--bot", "python:fake_bot:respond", "--verify", *args
        )
        == 2
    )
    assert "--verify is not supported" in capsys.readouterr().err
    assert run_cli(tmp_path, "run", str(APP_DIR), "--bot", "nonsense", *args) == 2


# ------------------------------------------------------------ cache and bot versions

_VERSIONED_BOT = """
def bot_version():
    return {version!r}


def respond(message, model=None, system_prompt=None):
    return {{"reply": "answer from " + {version!r}}}
"""


def test_a_changed_bot_is_not_answered_from_the_cache(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    replies = []
    for version in ("v1", "version-2"):
        source = _VERSIONED_BOT.format(version=version)
        (tmp_path / "changing_bot.py").write_text(source, encoding="utf-8")
        sys.modules.pop("changing_bot", None)
        importlib.invalidate_caches()
        bot = make_adapter("python:changing_bot:respond", tmp_path / "cache")
        replies.append(bot.respond("q", "m").reply)
    assert replies == ["answer from v1", "answer from version-2"]


def test_a_bot_without_a_version_is_never_cached(tmp_path, monkeypatch, capsys):
    (tmp_path / "unversioned_bot.py").write_text(
        "calls = []\n"
        "def respond(message, model=None, system_prompt=None):\n"
        "    calls.append(message)\n"
        "    return {'reply': str(len(calls))}\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    bot = make_adapter("python:unversioned_bot:respond", tmp_path / "cache")
    assert [bot.respond("q", "m").reply, bot.respond("q", "m").reply] == ["1", "2"]
    assert "not cached" in capsys.readouterr().err


def test_http_version_comes_from_health_and_is_optional(http_bot):
    url, _ = http_bot()  # this server has no GET handler
    assert HttpAdapter(url).version() is None

    class Health(BaseHTTPRequestHandler):
        def do_GET(self):
            body = json.dumps({"ok": True, "version": "abc123"}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Health)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        assert HttpAdapter(f"http://127.0.0.1:{server.server_port}").version() == "abc123"
    finally:
        server.shutdown()
        server.server_close()
