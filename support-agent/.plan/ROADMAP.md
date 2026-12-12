# Roadmap

## Stage 0: bot skeleton (done, offline)
- [x] Fake device registry, tools with business rules in code, agent loop with limits
- [x] HTTP API and `respond()` function with the same response structure
- [x] 33 offline tests with a scripted model

## Stage 0.5: technical support + RAG (done)
- [x] Pivot from order/refund support to technical support (a better fit for retrieval)
- [x] 9 knowledge-base articles (`knowledge_base/`), section-aware chunking with overlap
- [x] Chroma vector database, MiniLM and offline hashing embedders, `support-agent ingest`
- [x] `search_knowledge_base` tool with relevance threshold, truncation and data-not-instructions framing
- [x] Poisoned-article injection test, warranty doc/code consistency test
- [x] Retrieval measured with the real embedder on 12 held-out questions: 10/12 (see `.doc/RAG.md`)
- 71 tests pass offline.

## Stage 0.6: large knowledge base (done)
- [x] 22 articles, about 34,000 words, 421 chunks; retrieval re-measured (see `.doc/RAG.md`)

## Stage 1: first real LLM run (needs ANTHROPIC_API_KEY)
- [ ] `pip install -e ".[live]"`, `support-agent ingest`, then `support-agent chat "My router light is blinking amber"`
- [ ] Check the tool-use loop with the real API (message format, `is_error` on tool results)
- [ ] Try tricky cases by hand: other customer's device, expired warranty, already replaced, no serial/email given, off-topic question, a question the articles do not cover
- [ ] Check the bot actually searches before answering and names the article
- [ ] Fix whatever the real model does that the scripted tests did not predict

## Stage 1.5: improve retrieval (optional, measure each change)
- [ ] Larger labeled question set (30+) with separate calibration and held-out parts
- [ ] One chunk per item for reference lists (error codes), to fix bare-code queries
- [ ] Hybrid search (keyword plus vector) and/or LLM relevance check on borderline hits
- [ ] Re-measure and update `.doc/RAG.md`

## Stage 2: tested by Model Upgrade Radar
- [x] The Radar adapter calls this bot (see `.doc/RADAR_CONTRACT.md`); built in the Radar project, Stage 5, and checked once offline against this bot
- [ ] Run the Radar against this bot with a real LLM (needs an API key)
- [ ] Regenerate the Radar's `prompt.txt` snapshot whenever `prompt.py` changes (`support-agent prompt`)

## Later (optional)
- [ ] Authenticated sessions instead of an email typed into chat
- [ ] Second LLM provider behind `LLM`
- [ ] Multi-turn conversations; today every request is a single turn
