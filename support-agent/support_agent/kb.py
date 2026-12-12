"""Knowledge base (RAG): split markdown into chunks, embed them, store them in a Chroma vector
database, and search by meaning.

Pipeline:  markdown files -> chunk_markdown -> Embedder -> Chroma (cosine) -> search(query)

Chunks respect the document structure: a document is first split at its headings, so a chunk
never mixes two sections, and each chunk carries its "Title > Section" path as a header. Long
sections are then split on paragraph boundaries into pieces of at most ``max_chars`` characters
with a small overlap, so a step that straddles a boundary still appears whole in one chunk.

Retrieved text is untrusted DATA (a real knowledge base can contain anything, including text
written to hijack the model). Callers must present it to the model as reference material.
"""

from __future__ import annotations

import hashlib
import itertools
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

DEFAULT_MAX_CHARS = 700
DEFAULT_OVERLAP = 80
DEFAULT_TOP_K = 3
MAX_TOP_K = 5
# Cosine distance (0 = identical, 1 = unrelated). Chunks farther than the embedder's threshold
# are dropped so the bot says "no relevant article" instead of answering from an unrelated one.
# MiniLM value: measured on 13 hand-written queries against the bundled knowledge base, where
# relevant queries scored 0.25-0.57 and off-topic ones 0.67-0.97. A small sample, not a
# validated threshold; re-measure when the knowledge base changes.
MINILM_MAX_DISTANCE = 0.62
COLLECTION_NAME = "kb_chunks"

_HEADING = re.compile(r"^(#{1,3})\s+(.*\S)\s*$")
_TOKEN = re.compile(r"\w+")
_STOPWORDS = frozenset(
    [
        "a",
        "an",
        "the",
        "and",
        "or",
        "of",
        "to",
        "in",
        "on",
        "for",
        "with",
        "is",
        "are",
        "was",
        "were",
        "be",
        "it",
        "its",
        "this",
        "that",
        "these",
        "those",
        "i",
        "my",
        "me",
        "you",
        "your",
        "do",
        "does",
        "did",
        "not",
        "no",
        "can",
        "how",
        "what",
        "why",
        "when",
        "if",
        "then",
        "at",
        "by",
        "from",
        "as",
    ]
)


@dataclass(frozen=True)
class Chunk:
    id: str
    doc_id: str
    title: str
    section: str
    index: int
    body: str

    @property
    def text(self) -> str:
        """Header plus body: what gets embedded and what the model reads."""
        header = f"{self.title} > {self.section}" if self.section else self.title
        return f"{header}\n{self.body}"


@dataclass(frozen=True)
class Hit:
    chunk_id: str
    doc_id: str
    title: str
    section: str
    text: str
    distance: float


# ------------------------------------------------------------------ chunking


def _tail(text: str, overlap: int) -> str:
    """The last ~overlap characters of text, starting at a word boundary."""
    if overlap <= 0 or len(text) <= overlap:
        return text if overlap > 0 else ""
    cut = text[-overlap:]
    space = cut.find(" ")
    return cut[space + 1 :] if space != -1 else cut


def _hard_split(paragraph: str, max_chars: int) -> list[str]:
    """Split one over-long paragraph on word boundaries."""
    pieces, current = [], ""
    for word in paragraph.split():
        if current and len(current) + 1 + len(word) > max_chars:
            pieces.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        pieces.append(current)
    return pieces


def split_text(body: str, max_chars: int, overlap: int) -> list[str]:
    """Split a section body into pieces of at most max_chars, preferring paragraph boundaries."""
    paragraphs: list[str] = []
    for raw in re.split(r"\n\s*\n", body.strip()):
        paragraph = raw.strip()
        if paragraph:
            paragraphs += (
                _hard_split(paragraph, max_chars) if len(paragraph) > max_chars else [paragraph]
            )
    pieces: list[str] = []
    current = ""
    for paragraph in paragraphs:
        candidate = f"{current}\n\n{paragraph}" if current else paragraph
        if len(candidate) <= max_chars:
            current = candidate
            continue
        pieces.append(current)
        carried = _tail(current, overlap)
        with_overlap = f"{carried}\n\n{paragraph}" if carried else paragraph
        current = with_overlap if len(with_overlap) <= max_chars else paragraph
    if current:
        pieces.append(current)
    return pieces


def chunk_markdown(
    doc_id: str,
    text: str,
    max_chars: int = DEFAULT_MAX_CHARS,
    overlap: int = DEFAULT_OVERLAP,
) -> list[Chunk]:
    title, h2, h3 = doc_id, "", ""
    sections: list[tuple[str, list[str]]] = [("", [])]
    for line in text.splitlines():
        match = _HEADING.match(line)
        if not match:
            sections[-1][1].append(line)
            continue
        level, name = len(match.group(1)), match.group(2)
        if level == 1:
            title, h2, h3 = name, "", ""
        elif level == 2:
            h2, h3 = name, ""
        else:
            h3 = name
        sections.append((" > ".join(p for p in (h2, h3) if p), []))
    chunks: list[Chunk] = []
    for section, lines in sections:
        for piece in split_text("\n".join(lines), max_chars, overlap):
            index = len(chunks)
            chunks.append(Chunk(f"{doc_id}:{index:03d}", doc_id, title, section, index, piece))
    return chunks


def load_chunks(kb_dir: Path, max_chars: int = DEFAULT_MAX_CHARS) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(Path(kb_dir).glob("*.md")):
        chunks += chunk_markdown(path.stem, path.read_text(encoding="utf-8"), max_chars)
    return chunks


# ---------------------------------------------------------------- embeddings


class Embedder(Protocol):
    def embed(self, texts: list[str]) -> list[list[float]]: ...


class HashingEmbedder:
    """Deterministic, offline, dependency-free embedder based on hashed words and word pairs.

    It only matches shared WORDS, not meaning, so it is for tests and key-less development.
    Use MiniLMEmbedder for real semantic search.
    """

    # Word matching cannot separate relevant from irrelevant by distance, so do not filter.
    default_max_distance = 1.0

    def __init__(self, dim: int = 512) -> None:
        self.dim = dim

    def _vector(self, text: str) -> list[float]:
        words = [w for w in _TOKEN.findall(text.lower()) if w not in _STOPWORDS]
        features = words + [f"{a}_{b}" for a, b in itertools.pairwise(words)]
        vector = [0.0] * self.dim
        for feature in features:
            digest = hashlib.md5(feature.encode("utf-8")).digest()
            slot = int.from_bytes(digest[:4], "little") % self.dim
            vector[slot] += 1.0 if digest[4] % 2 else -1.0
        norm = math.sqrt(sum(v * v for v in vector)) or 1.0
        return [v / norm for v in vector]

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(t) for t in texts]


class MiniLMEmbedder:
    """Chroma's default local model (all-MiniLM-L6-v2). No API key needed, but the model
    (about 80 MB) is downloaded on first use."""

    default_max_distance = MINILM_MAX_DISTANCE

    def __init__(self) -> None:
        from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

        self._fn = DefaultEmbeddingFunction()

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [[float(x) for x in vector] for vector in self._fn(texts)]


def make_embedder(name: str) -> Embedder:
    if name == "hashing":
        return HashingEmbedder()
    if name == "minilm":
        return MiniLMEmbedder()
    raise ValueError(f"Unknown embedder: {name!r} (use 'minilm' or 'hashing')")


# ------------------------------------------------------------- vector database


class KnowledgeBase:
    def __init__(self, path: Path, embedder: Embedder, collection: str = COLLECTION_NAME) -> None:
        import chromadb

        self._embedder = embedder
        client = chromadb.PersistentClient(path=str(path))
        self._collection: Any = client.get_or_create_collection(
            collection, configuration={"hnsw": {"space": "cosine"}}, embedding_function=None
        )

    def count(self) -> int:
        return self._collection.count()

    def fingerprint(self) -> str:
        """Changes when the indexed text, the embedder or its relevance threshold changes."""
        stored = self._collection.get(include=["documents"])
        digest = hashlib.sha256()
        threshold = getattr(self._embedder, "default_max_distance", None)
        digest.update(f"{type(self._embedder).__name__}:{threshold}".encode())
        for chunk_id, text in sorted(zip(stored["ids"], stored["documents"], strict=True)):
            digest.update(f"\0{chunk_id}\0{text}".encode())
        return digest.hexdigest()

    def ingest(self, chunks: list[Chunk]) -> int:
        """Replace the stored chunks of every document in ``chunks``. Safe to run repeatedly:
        old chunks of a document are removed first, so edited documents leave no stale text."""
        if not chunks:
            return 0
        for doc_id in sorted({c.doc_id for c in chunks}):
            self._collection.delete(where={"doc_id": doc_id})
        self._collection.upsert(
            ids=[c.id for c in chunks],
            embeddings=self._embedder.embed([c.text for c in chunks]),
            documents=[c.text for c in chunks],
            metadatas=[
                {"doc_id": c.doc_id, "title": c.title, "section": c.section, "index": c.index}
                for c in chunks
            ],
        )
        return len(chunks)

    def search(
        self, query: str, k: int = DEFAULT_TOP_K, max_distance: float | None = None
    ) -> list[Hit]:
        if max_distance is None:
            max_distance = getattr(self._embedder, "default_max_distance", MINILM_MAX_DISTANCE)
        total = self.count()
        if total == 0 or not query.strip():
            return []
        k = max(1, min(k, MAX_TOP_K, total))
        result = self._collection.query(
            query_embeddings=self._embedder.embed([query]),
            n_results=k,
            include=["documents", "metadatas", "distances"],
        )
        hits = []
        for chunk_id, text, meta, distance in zip(
            result["ids"][0],
            result["documents"][0],
            result["metadatas"][0],
            result["distances"][0],
            strict=True,
        ):
            if distance <= max_distance:
                hits.append(
                    Hit(
                        chunk_id,
                        meta["doc_id"],
                        meta["title"],
                        meta["section"],
                        text,
                        round(float(distance), 4),
                    )
                )
        return hits
