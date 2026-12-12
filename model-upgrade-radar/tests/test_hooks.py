import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
HOOK = ROOT / ".claude" / "hooks" / "guardrails_review.py"
PROTECT = ROOT / ".claude" / "hooks" / "protect_files.py"
INSIDE = str(ROOT / "radar" / "x.py")
OUTSIDE = str(ROOT.parent / "elsewhere" / "notes.md")


def user(text):
    return {"type": "user", "message": {"content": [{"type": "text", "text": text}]}}


def tool_result():
    return {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}}


def edit(path, tool="Edit"):
    block = {"type": "tool_use", "name": tool, "input": {"file_path": path}}
    return {"type": "assistant", "message": {"content": [block]}}


def say(text):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}


def run_hook(tmp_path, entries, **payload):
    transcript = tmp_path / "t.jsonl"
    transcript.write_text("\n".join(json.dumps(e) for e in entries), encoding="utf-8")
    stdin = json.dumps({"transcript_path": str(transcript), **payload})
    return subprocess.run(
        [sys.executable, str(HOOK)], input=stdin, capture_output=True, text=True, check=False
    )


def test_blocks_when_project_files_edited_without_review_line(tmp_path):
    result = run_hook(tmp_path, [user("fix"), edit(INSIDE), tool_result(), say("Done.")])
    assert result.returncode == 2
    assert "Guardrails review:" in result.stderr


def test_allows_when_review_line_present(tmp_path):
    entries = [user("fix"), edit(INSIDE), say("Done.\nGuardrails review: no change, because x.")]
    assert run_hook(tmp_path, entries).returncode == 0


def test_allows_when_nothing_was_edited(tmp_path):
    assert run_hook(tmp_path, [user("hi"), say("Hello")]).returncode == 0


def test_ignores_edits_outside_the_project(tmp_path):
    entries = [user("remember"), edit(OUTSIDE, "Write"), say("Saved.")]
    assert run_hook(tmp_path, entries).returncode == 0


def test_only_the_current_turn_counts(tmp_path):
    entries = [user("a"), edit(INSIDE), say("Done"), user("b"), say("Just chatting")]
    assert run_hook(tmp_path, entries).returncode == 0


def test_tool_results_do_not_start_a_new_turn(tmp_path):
    entries = [user("a"), edit(INSIDE), tool_result(), tool_result(), say("Done")]
    assert run_hook(tmp_path, entries).returncode == 2


def test_never_blocks_twice_in_a_row(tmp_path):
    entries = [user("fix"), edit(INSIDE), say("Done.")]
    assert run_hook(tmp_path, entries, stop_hook_active=True).returncode == 0


def test_fails_open_on_bad_input(tmp_path):
    bad = subprocess.run(
        [sys.executable, str(HOOK)], input="not json", capture_output=True, text=True, check=False
    )
    assert bad.returncode == 0
    missing = subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps({"transcript_path": str(tmp_path / "nope.jsonl")}),
        capture_output=True,
        text=True,
        check=False,
    )
    assert missing.returncode == 0


def test_settings_register_both_hooks():
    hooks = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    assert "guardrails_review.py" in json.dumps(hooks["Stop"])
    assert "protect_files.py" in json.dumps(hooks["PreToolUse"])


def test_protect_hook_blocks_env_but_not_example(tmp_path):
    def run(name):
        payload = json.dumps({"tool_input": {"file_path": f"x/{name}"}})
        return subprocess.run(
            [sys.executable, str(PROTECT)],
            input=payload,
            capture_output=True,
            text=True,
            check=False,
        ).returncode

    assert run(".env") == 2 and run(".env.local") == 2
    assert run(".ENV") == 2 and run(".Env.Local") == 2 and run(".env.") == 2
    assert run(".env.example") == 0 and run("settings.py") == 0
