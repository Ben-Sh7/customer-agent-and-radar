from support_agent.kb import HashingEmbedder, KnowledgeBase, chunk_markdown
from support_agent.version import fingerprint


def test_fingerprint_is_stable_and_follows_the_knowledge_base(tmp_path):
    kb = KnowledgeBase(tmp_path, HashingEmbedder())
    kb.ingest(chunk_markdown("doc", "# Doc\n\n## A\nfirst text"))
    before = fingerprint(kb)
    assert fingerprint(kb) == before
    kb.ingest(chunk_markdown("doc", "# Doc\n\n## A\nedited text"))
    assert fingerprint(kb) != before


def test_fingerprint_without_a_knowledge_base():
    assert fingerprint(None) == fingerprint(None)
