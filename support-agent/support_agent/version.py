"""A fingerprint of everything in this bot that can change its behavior.

Model Upgrade Radar puts it in its cache key, so a change to the code, prompt, tools or knowledge
base invalidates cached answers. The code part is computed once at import: a running process
reports the code it actually loaded, not files edited afterwards.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from support_agent.kb import KnowledgeBase


def _code_hash() -> str:
    digest = hashlib.sha256()
    for path in sorted(Path(__file__).parent.glob("*.py")):
        digest.update(path.name.encode("utf-8"))
        digest.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


CODE_HASH = _code_hash()


def fingerprint(kb: KnowledgeBase | None) -> str:
    knowledge = kb.fingerprint() if kb is not None else "no-knowledge-base"
    return hashlib.sha256(f"{CODE_HASH}:{knowledge}".encode()).hexdigest()[:32]
