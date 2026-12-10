# RAG design: knowledge base, chunks, vector database

```
knowledge_base/*.md ──► chunk_markdown ──► Embedder ──► Chroma (cosine, on disk) ◄── search(query)
   (9 support articles)     35 chunks      MiniLM or        .kb_db/                      ▲
                                           hashing                                      │
                              model calls tool: search_knowledge_base(query) ───────────┘
```

Retrieval is a **tool** the model decides to call (agentic RAG), not text pasted into every prompt. This matters for two reasons: the bot can search several times with different wording, and each search is recorded as a tool call, so Model Upgrade Radar can compare what different models searched for and which articles they got.

## Chunking (`support_agent/kb.py`)
1. **Split at headings first** (`#`, `##`, `###`), so a chunk never mixes two sections. Each chunk keeps its path ("Title > Section > Subsection").
2. **Long sections are split on paragraph boundaries** into pieces of at most 700 characters, with an 80-character overlap carried into the next piece (cut at a word boundary), so an instruction that straddles a boundary still appears whole somewhere. A single paragraph longer than the limit is split on word boundaries.
3. **A numbered procedure stays in one chunk** as long as it fits.
4. **The header is part of what is embedded**, so a chunk about "Factory reset" also "knows" it belongs to the Router R1 article.
5. Chunk ids are deterministic (`doc:001`). Re-ingesting a document first deletes its old chunks, so an edited article never leaves stale text behind. Ingest is safe to run repeatedly.

The bundled articles are short, so most chunks are one whole section (35 chunks, 65-613 characters). Chunk size and overlap start to matter with longer documents; they are parameters of `chunk_markdown`.

## Embeddings and database
- **Chroma** persistent client, one collection, cosine distance (0 = identical, 1 = unrelated). Embeddings are computed by the project and passed to Chroma explicitly, so the embedder is swappable.
- **MiniLM** (`all-MiniLM-L6-v2`, Chroma's default local model): real semantic search, no API key, about 80 MB downloaded on first use to `~/.cache/chroma`.
- **Hashing embedder**: deterministic and offline, matches shared words only. It exists so tests run with no download; it cannot judge relevance by distance, so it applies no distance filter.

## Relevance threshold
Chunks farther than **0.62** (MiniLM) are dropped, and when nothing remains the tool tells the model "No relevant article found, do not guess; escalate". The value was chosen from 13 hand-written queries: relevant ones scored 0.25-0.57, off-topic ones 0.67-0.97.

## Measured retrieval quality (2026-12-10, MiniLM, this machine)
12 held-out questions, written after the threshold was chosen, scored on whether the **top result is from an acceptable article**:

| Result | Count |
|---|---|
| Correct top result | 10 / 12 |
| Missed: correct article ranked first but filtered out by the threshold (distance 0.70) | 1 |
| Missed: bare code query "error E205" returned the firmware article | 1 |
| Off-topic questions correctly returning nothing | 2 / 2 |

This is a tiny sample. It is evidence the pipeline works, not a benchmark. The test is `tests/test_kb.py::test_real_embeddings_retrieve_held_out_questions`; it runs only where the MiniLM model is already cached and is skipped otherwise.

## Known weaknesses and next steps
- **Threshold trade-off:** the same cut-off that rejects "reset my bank password" (0.67) also rejects a legitimate paraphrase (0.70). A larger labeled set, or an LLM relevance check on borderline hits, would do better.
- **Exact codes:** dense embeddings are weak on tokens like `E205`; a chunk that lists five codes dilutes each one. Options: one chunk per list item for reference tables, and hybrid search (keyword plus vector).
- No re-ranking, no query rewriting, no multi-turn context.
- The knowledge base is small and written by us, so results here say little about large, messy real documentation.
