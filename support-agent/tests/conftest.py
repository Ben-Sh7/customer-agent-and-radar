from pathlib import Path

import pytest

from support_agent.kb import HashingEmbedder, KnowledgeBase, load_chunks

KB_DIR = Path(__file__).parent.parent / "knowledge_base"


@pytest.fixture(scope="session")
def kb(tmp_path_factory):
    """The bundled knowledge base, indexed once per test session with the offline embedder."""
    kb = KnowledgeBase(tmp_path_factory.mktemp("kb_db"), HashingEmbedder())
    kb.ingest(load_chunks(KB_DIR))
    return kb
