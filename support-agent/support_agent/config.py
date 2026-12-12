"""Settings shared by the command line and the Python API."""

from __future__ import annotations

import os

# The one place the bot's default model is written down.
DEFAULT_MODEL = "claude-haiku-5-5"


def default_model() -> str:
    """The model to use when none is given: $SUPPORT_AGENT_MODEL, else DEFAULT_MODEL."""
    return os.environ.get("SUPPORT_AGENT_MODEL") or DEFAULT_MODEL
