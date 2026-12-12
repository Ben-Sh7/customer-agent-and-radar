import json
import subprocess
import sys
from pathlib import Path

import pytest

HOOK = Path(__file__).parent.parent / ".claude" / "hooks" / "protect_files.py"


@pytest.mark.parametrize(
    ("name", "blocked"),
    [
        (".env", True),
        (".ENV", True),
        (".env.local", True),
        (".env.", True),
        (".env.example", False),
        ("settings.py", False),
    ],
)
def test_secret_files_are_protected_in_any_letter_case(name, blocked):
    payload = json.dumps({"tool_input": {"file_path": f"x/{name}"}})
    code = subprocess.run(
        [sys.executable, str(HOOK)], input=payload, text=True, capture_output=True, check=False
    ).returncode
    assert (code == 2) is blocked
