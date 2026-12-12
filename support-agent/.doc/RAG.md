# RAG design: knowledge base, chunks, vector database

```
knowledge_base/*.md ──► chunk_markdown ──► Embedder ──► Chroma (cosine, on disk) ◄── search(query)
   (22 support articles)    421 chunks      MiniLM or        .kb_db/                      ▲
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

The knowledge base is about 34,000 words in 22 fictional articles: user manuals, troubleshooting guides, an FAQ, release notes and policies. It yields 421 chunks (65-696 characters, average 411); 42 of them continue a long section and carry the overlap.

## Embeddings and database
- **Chroma** persistent client, one collection, cosine distance (0 = identical, 1 = unrelated). Embeddings are computed by the project and passed to Chroma explicitly, so the embedder is swappable.
- **MiniLM** (`all-MiniLM-L6-v2`, Chroma's default local model): real semantic search, no API key, about 80 MB downloaded on first use to `~/.cache/chroma`.
- **Hashing embedder**: deterministic and offline, matches shared words only. It exists so tests run with no download; it cannot judge relevance by distance, so it applies no distance filter.

## Relevance threshold
Chunks farther than **0.62** (MiniLM) are dropped, and when nothing remains the tool tells the model "No relevant article found, do not guess; escalate". The value was chosen on the first, small knowledge base and has not been re-tuned.

## Measured retrieval quality (2026-12-12, MiniLM, this machine)
18 answerable questions and 5 off-topic ones in `tests/retrieval_eval.json`, written before the large knowledge base existed. A result counts if it comes from an acceptable article.

| Knowledge base | Chunks | Top result correct | Correct in top 3 | Off-topic rejected |
|---|---|---|---|---|
| Original 9 short articles (only the 15 questions they can answer) | 35 | 9 / 15 | 9 / 15 | 5 / 5 |
| All 22 articles | 421 | 15 / 18 | 18 / 18 | 4 / 5 |

The three top-result misses on the large base:
- "pictures look washed out at night" returned the FAQ entry about a hazy picture at night. By inspection it does answer; it is counted as a miss because the question set did not list the FAQ.
- "I sold my camera, how does the buyer add it" returned the section about packing a return. Wrong.
- "what does error E205 mean" returned the app guide's section on error messages, not the code itself.

The one leak: "how do I reset my password for my bank" scores 0.46, because account password articles now exist. Real questions score 0.30-0.53, so no threshold separates them cleanly; the model has to notice that it is not about this product.

This is a small sample, and the same team wrote the articles and the questions. It shows the pipeline works, not how it would do on real documentation. The test runs only where the MiniLM model is cached.

## Known weaknesses and next steps
- **Look-alike questions:** a distance cut-off cannot reject an off-topic question that shares a topic with an article (bank password vs account password). An LLM relevance check would.
- **Exact codes:** dense embeddings are weak on tokens like `E205`; a chunk that lists five codes dilutes each one. Options: one chunk per list item for reference tables, and hybrid search (keyword plus vector).
- No re-ranking, no query rewriting, no multi-turn context.
- The knowledge base is fictional and clean; real documentation has contradictions, duplicates and outdated pages. Consistency between the articles was checked for the key facts only (warranty, button timings, error codes, power limits).
