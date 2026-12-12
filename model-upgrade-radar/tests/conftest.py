"""Make tests/fake_bot.py importable as the top-level module `fake_bot` (used by specs like
"python:fake_bot:respond")."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
