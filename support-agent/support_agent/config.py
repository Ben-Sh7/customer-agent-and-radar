"""Settings shared by the command line and the Python API."""

from __future__ import annotations

import os
from pathlib import Path

# The one place the bot's default model is written down.
DEFAULT_MODEL = "claude-haiku-5-5"


def default_model() -> str:
    """The model to use when none is given: $SUPPORT_AGENT_MODEL, else DEFAULT_MODEL."""
    return os.environ.get("SUPPORT_AGENT_MODEL") or DEFAULT_MODEL


# The project folder (this assumes an editable install, `pip install -e`). Defaults are anchored
# here, not to the current folder, so the bot works no matter where it is started from, including
# when Model Upgrade Radar imports it.
PROJECT_DIR = Path(__file__).resolve().parent.parent
KB_SOURCE_DIR = PROJECT_DIR / "knowledge_base"


def default_kb_db() -> Path:
    """The vector database folder: $SUPPORT_AGENT_KB_DB, else .kb_db in the project folder."""
    return Path(os.environ.get("SUPPORT_AGENT_KB_DB") or PROJECT_DIR / ".kb_db")
