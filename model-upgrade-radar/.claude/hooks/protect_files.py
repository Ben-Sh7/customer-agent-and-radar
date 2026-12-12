"""PreToolUse hook: block edits to secret files. Exit code 2 blocks the tool call."""

import json
import sys
from pathlib import PurePath

BLOCKED_NAMES = {".env"}
BLOCKED_PREFIXES = (".env.",)


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    path = (payload.get("tool_input") or {}).get("file_path", "")
    # Windows treats .ENV, ".env." and ".env " as the same file as .env
    name = PurePath(path).name.rstrip(". ").lower()
    is_secret = name in BLOCKED_NAMES or name.startswith(BLOCKED_PREFIXES)
    if is_secret and name != ".env.example":
        print(f"Blocked: {name} may contain secrets. Edit it manually.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
