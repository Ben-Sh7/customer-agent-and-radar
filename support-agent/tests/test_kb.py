import itertools
from pathlib import Path

import pytest

from support_agent.kb import (
    DEFAULT_MAX_CHARS,
    MAX_TOP_K,
    HashingEmbedder,
    KnowledgeBase,
    MiniLMEmbedder,
    chunk_markdown,
    load_chunks,
    make_embedder,
    split_text,
)
from support_agent.tools import WARRANTY_DAYS

KB_DIR = Path(__file__).parent.parent / "knowledge_base"

DOC = """# Widget guide

Intro paragraph before any section.

## Setup
1. Plug it in.
2. Press the button.
3. Wait for the light.

## Troubleshooting
### No power
Check the cable.

### Overheating
Move it away from heat.
"""


# ------------------------------------------------------------------ chunking


def test_chunks_follow_headings_and_carry_title_and_section_path():
    chunks = chunk_markdown("widget", DOC)
    sections = [(c.title, c.section) for c in chunks]
    assert sections == [
        ("Widget guide", ""),
        ("Widget guide", "Setup"),
        ("Widget guide", "Troubleshooting > No power"),
        ("Widget guide", "Troubleshooting > Overheating"),
    ]
    assert chunks[2].text.startswith("Widget guide > Troubleshooting > No power\n")
    assert [c.id for c in chunks] == [f"widget:{i:03d}" for i in range(4)]


def test_a_numbered_procedure_stays_in_one_chunk():
    setup = next(c for c in chunk_markdown("widget", DOC) if c.section == "Setup")
    assert "1. Plug it in." in setup.body and "3. Wait for the light." in setup.body


def test_document_without_title_uses_its_id():
    chunks = chunk_markdown("notes", "Just text.\n\n## Part\nMore text.")
    assert {c.title for c in chunks} == {"notes"}


def test_long_sections_are_split_with_overlap_and_lose_nothing():
    paragraphs = [f"Paragraph {i} " + "word " * 30 for i in range(8)]
    pieces = split_text("\n\n".join(paragraphs), max_chars=300, overlap=60)
    assert len(pieces) > 1 and all(len(p) <= 300 for p in pieces)
    for earlier, later in itertools.pairwise(pieces):
        assert earlier[-20:].strip().split()[-1] in later  # overlap carries context forward
    joined = "\n".join(pieces)
    assert all(f"Paragraph {i}" in joined for i in range(8))


def test_a_single_overlong_paragraph_is_split_on_word_boundaries():
    pieces = split_text("alpha " * 200, max_chars=100, overlap=0)
    assert all(len(p) <= 100 for p in pieces)
    assert " ".join(pieces).split() == ["alpha"] * 200


def test_empty_sections_produce_no_chunks():
    assert chunk_markdown("x", "# T\n\n## Empty\n\n## Full\ntext") and all(
        c.body for c in chunk_markdown("x", "# T\n\n## Empty\n\n## Full\ntext")
    )
    assert chunk_markdown("x", "") == []


def test_bundled_knowledge_base_is_chunked_sensibly():
    chunks = load_chunks(KB_DIR)
    assert len({c.doc_id for c in chunks}) >= 8
    assert all(c.body.strip() and len(c.body) <= DEFAULT_MAX_CHARS for c in chunks)
    assert len({c.id for c in chunks}) == len(chunks)


def test_warranty_article_matches_the_warranty_constant_in_code():
    text = (KB_DIR / "warranty-and-replacement.md").read_text(encoding="utf-8")
    assert "24 months" in text
    assert abs(WARRANTY_DAYS - 24 * 30.4) < 5


# ---------------------------------------------------------- vector database


def doc_ids(hits):
    return [h.doc_id for h in hits]


def test_lexical_queries_find_the_right_article(kb):
    cases = {
        "hold the reset button 10 seconds factory reset router": "router-r1-troubleshooting",
        "plug overload 10 A 2300 W": "plug-p3-guide",
        "warranty 24 months replacement serial number": "warranty-and-replacement",
        "microSD card 256 GB FAT32 exFAT": "camera-c2-guide",
    }
    for query, expected in cases.items():
        assert doc_ids(kb.search(query))[0] == expected, query


def test_results_carry_metadata_and_are_ranked_by_distance(kb):
    hits = kb.search("router blinking amber no internet", k=3)
    assert 1 <= len(hits) <= 3
    assert [h.distance for h in hits] == sorted(h.distance for h in hits)
    assert all(h.title and h.chunk_id and h.text for h in hits)


def test_k_is_capped_and_edge_queries_return_nothing(kb):
    assert len(kb.search("router", k=100)) <= MAX_TOP_K
    assert kb.search("   ") == []
    assert kb.search("router reset", max_distance=0.0) == []


def test_ingest_is_idempotent_and_replaces_edited_documents(tmp_path):
    db = KnowledgeBase(tmp_path, HashingEmbedder())
    v1 = chunk_markdown("doc", "# Doc\n\n## A\nalpha text\n\n## B\nbeta text")
    db.ingest(v1)
    db.ingest(v1)
    assert db.count() == 2
    db.ingest(chunk_markdown("doc", "# Doc\n\n## A\nonly gamma text now"))
    assert db.count() == 1  # the old B chunk is gone, not left behind as stale text
    assert "alpha" not in db.search("alpha", max_distance=2.0)[0].text


def test_the_index_persists_on_disk(tmp_path):
    first = KnowledgeBase(tmp_path, HashingEmbedder())
    first.ingest(load_chunks(KB_DIR))
    second = KnowledgeBase(tmp_path, HashingEmbedder())
    assert second.count() == first.count() > 0


def test_embedder_factory():
    assert isinstance(make_embedder("hashing"), HashingEmbedder)
    with pytest.raises(ValueError):
        make_embedder("nope")


# ------------------------------------------------- real semantic embeddings
# Runs only where the MiniLM model is already cached (it is ~80 MB and is downloaded by the
# first real use). These held-out queries were NOT used to choose the distance threshold.

MODEL_CACHED = (Path.home() / ".cache/chroma/onnx_models/all-MiniLM-L6-v2/onnx/model.onnx").exists()

HELD_OUT = {
    "the light on my router is flashing orange and I have no internet": {
        "router-r1-troubleshooting"
    },
    "how do I wipe the router settings and start over": {"router-r1-troubleshooting"},
    "my camera keeps saying offline": {"camera-c2-guide"},
    "pictures look washed out at night": {"camera-c2-guide"},
    "plug turned itself off when I connected my heater": {"plug-p3-guide"},
    "how many months of warranty do I get": {"warranty-and-replacement"},
    "can your staff watch my camera recordings": {"privacy-and-data"},
    "when do devices install updates automatically": {"firmware-updates"},
    "what order should I install my devices in": {"getting-started"},
    "wifi is slow only in the far bedroom": {"wifi-performance"},
    "error E205": {"error-codes", "wifi-performance"},
    "where do I find my device serial number": {"getting-started"},
}
OFF_TOPIC = ["what is the best pizza recipe", "who won the football game yesterday"]


@pytest.mark.skipif(not MODEL_CACHED, reason="MiniLM model not downloaded yet")
def test_real_embeddings_retrieve_held_out_questions(tmp_path):
    db = KnowledgeBase(tmp_path, MiniLMEmbedder())
    db.ingest(load_chunks(KB_DIR))
    correct = 0
    misses = []
    for query, expected in HELD_OUT.items():
        hits = db.search(query, k=3)
        if hits and hits[0].doc_id in expected:
            correct += 1
        else:
            misses.append((query, doc_ids(hits)))
    print(f"recall@1 = {correct}/{len(HELD_OUT)}; misses: {misses}")
    assert correct >= len(HELD_OUT) - 2, misses
    for query in OFF_TOPIC:
        assert db.search(query) == [], query  # below the relevance threshold: no article
