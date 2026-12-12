# Support Agent

A **technical-support bot with RAG** for a fictional smart-home product line (Nimbus Home: router, camera, plug). It answers from a chunked knowledge base stored in a **Chroma vector database**, looks up customers' devices, requests warranty replacements, and escalates to a human. It is project 1 of 2: [Model Upgrade Radar](../model-upgrade-radar) is project 2, and tests this bot by running the same questions on different models and comparing what the bot said, **which articles it retrieved and which tools it called**.

> **Status: working prototype.** It has run with a real model (the Radar measurements in the [main README](../README.md#results) drive this bot), but the quality of its answers has not been evaluated systematically. The tests run offline with a scripted model.

## How it works
```
customer message ─► LLM ◄─► tools ─► search_knowledge_base ─► Chroma (421 chunks of 22 articles)
                             ├─ lookup_device        (fake device registry)
                             ├─ request_replacement  (warranty rules enforced in code)
                             └─ escalate_to_human
```
- **RAG as a tool.** The model decides when to search and with what words; each search is a recorded tool call.
- **Section-aware chunking** with overlap, and a header ("Title > Section") embedded with every chunk. Details in [.doc/RAG.md](.doc/RAG.md).
- **Rules in code, not in the prompt.** Ownership checks and warranty limits are enforced inside the tools. A model that skips a check, or obeys an instruction hidden in a knowledge-base article, still cannot approve a replacement the policy forbids. Tests try exactly that, including a poisoned article.
- **Relevance threshold.** If nothing retrieved is relevant enough, the tool says so and the bot escalates instead of guessing.
- **Deterministic and safe to run.** Every request gets a fresh fake store; nothing real can be touched.
- **Easy to swap the model**: it is a parameter of every request, because that is what the Radar changes.

## Chat in the browser
```bash
support-agent ui            # real model, needs ANTHROPIC_API_KEY
support-agent ui --demo     # no model, no key, no cost: shows the UI and the retrieval
```
![The chat page answering with a real model](../docs/chat.png)

It opens a chat page on your own machine: conversation memory, suggested questions, the help articles behind each answer, and a label for every action (device check, replacement, hand-over to a person).

## Run it

For the exact versions this was tested with, add the constraints file: `pip install -c constraints.txt -e ".[dev]"`.
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest -q                                           # offline, no API key

support-agent ingest                                # chunk + index knowledge_base/ into .kb_db/
                                                    # (first run downloads the ~80 MB MiniLM model)
pip install -e ".[live]"                            # to call a real LLM
export ANTHROPIC_API_KEY=...                        # PowerShell: $env:ANTHROPIC_API_KEY = "..."
support-agent chat "My router light is blinking amber" --model <model>
support-agent serve --port 8000                     # POST /chat {"message": "...", "model": "..."}
```
Without a download, `--embedder hashing` uses an offline word-matching embedder (for development only).

See how the knowledge base is split with `support-agent chunks` (add `--full` for the text). The index itself is stored in `.kb_db/` and is rebuilt by `ingest`; it is not committed.

From Python: `from support_agent.api import respond; respond("...", model="...")`. Both entry points return the same structure, documented in [.doc/RADAR_CONTRACT.md](.doc/RADAR_CONTRACT.md).

## Measured
Retrieval, with the real MiniLM embedder, over 421 chunks and 18 questions written before the articles: the right article was the top result for **15 of 18** and among the top three for **18 of 18**; 4 of 5 off-topic questions returned nothing. A small sample on one machine (2026-12-12); see [.doc/RAG.md](.doc/RAG.md). No measurements of the LLM behavior exist yet.

## Tools
| Tool | Purpose |
|---|---|
| `search_knowledge_base` | Semantic search over the support articles; returns chunks marked as reference data. |
| `lookup_device` | Model, purchase age, warranty status. Needs serial and the account email. |
| `request_replacement` | Warranty replacement; re-checks ownership, warranty (24 months) and the one-replacement limit itself. |
| `escalate_to_human` | Hand the case to a person. |

## Limitations
- Fake registry only; identity is "whoever types a matching email", not real authentication.
- The knowledge base is 22 fictional articles written for this project; it is clean and consistent in a way real documentation is not. Retrieval is dense-only (no keyword search), which is weak on exact error codes.
- Single-turn API (only the chat page keeps a conversation, in memory), one LLM provider (Anthropic), standard-library HTTP server for local use.
- See [.doc/GUARDRAILS.md](.doc/GUARDRAILS.md) for every protection and the known gaps.
