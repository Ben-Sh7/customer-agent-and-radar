"""Stop hook: enforce the guardrails review (see .claude/rules/guardrails.md).

If the current turn edited files inside this project, the assistant's text for the turn must
contain a "Guardrails review:" line. If it does not, block the stop once (exit code 2, message on
stderr is fed back to the agent). Never blocks twice in a row, and fails open on any error.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
MARKER = "guardrails review:"
MESSAGE = (
    "Before finishing: you changed project files, so do the guardrails review from "
    ".claude/rules/guardrails.md. Check whether a guardrail must be added or edited "
    "(update .doc/GUARDRAILS.md), propose removals to the user instead of doing them, and "
    "end your reply with one line starting with 'Guardrails review:' (say 'no change, because "
    "...' if nothing is needed)."
)


def _blocks(entry: dict) -> list:
    content = (entry.get("message") or {}).get("content", [])
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [b for b in content if isinstance(b, dict)]


def _is_user_prompt(entry: dict) -> bool:
    if entry.get("type") != "user":
        return False
    return any(b.get("type") == "text" and b.get("text", "").strip() for b in _blocks(entry))


def _in_project(path: str) -> bool:
    try:
        Path(path).resolve().relative_to(ROOT)
    except (ValueError, OSError):
        return False
    return True


def analyze(entries: list[dict]) -> tuple[bool, str]:
    """Return (edited_project_files_this_turn, assistant_text_this_turn)."""
    start = 0
    for i, entry in enumerate(entries):
        if _is_user_prompt(entry):
            start = i + 1
    edited = False
    texts: list[str] = []
    for entry in entries[start:]:
        if entry.get("type") != "assistant":
            continue
        for block in _blocks(entry):
            if block.get("type") == "text":
                texts.append(block.get("text", ""))
            elif block.get("type") == "tool_use" and block.get("name") in EDIT_TOOLS:
                path = (block.get("input") or {}).get("file_path", "")
                edited = edited or _in_project(path)
    return edited, "\n".join(texts)


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        if payload.get("stop_hook_active"):
            return 0
        lines = Path(payload["transcript_path"]).read_text(encoding="utf-8").splitlines()
        entries = [json.loads(line) for line in lines if line.strip()]
        edited, text = analyze(entries)
    except Exception:  # noqa: BLE001  fail open: a broken hook must never trap the agent
        return 0
    if edited and MARKER not in text.lower():
        print(MESSAGE, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
