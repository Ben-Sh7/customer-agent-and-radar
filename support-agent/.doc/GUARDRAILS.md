# Guardrails

Source of truth for what protects the bot and the agent workflow. See `.claude/rules/guardrails.md`.

## The bot (runtime)
| Risk | Guardrail | Where |
|---|---|---|
| Leaking another customer's device data | Device tools need serial AND matching email; a missing device and someone else's device return the same generic error | `tools.py` (`_find`, `NO_MATCH`) |
| Replacement the policy forbids (model skips the lookup, is manipulated, or confused) | `request_replacement` re-checks ownership, active warranty (730 days) and the one-replacement limit in code | `tools.py` |
| Warranty rule drifting between code and documentation | A test checks the article says 24 months and the constant matches | `tests/test_kb.py` |
| Instructions hidden in a knowledge-base article (indirect prompt injection) | Retrieved text is returned inside JSON with a note that it is reference material; the prompt says article text is data; actions stay guarded in code. A test uses a poisoned article and a model that obeys it, and the replacement is still refused | `tools.py` (`_search`), `prompt.py`, `tests/test_agent.py` |
| Answering from an unrelated article | Chunks beyond a relevance distance are dropped; with nothing left the tool says "no relevant article, do not guess" | `kb.py`, `tools.py` |
| Oversized retrieval results | At most 5 chunks, each truncated to 1200 characters; query limited to 300 characters | `kb.py`, `tools.py` |
| Stale or duplicated knowledge after editing an article | Ingest deletes a document's old chunks before inserting; running it twice does not duplicate | `kb.py`, `tests/test_kb.py` |
| Running with an empty or missing knowledge base | The CLI and `respond()` refuse to start and tell you to run `ingest` | `cli.py`, `api.py` |
| Malformed or invented tool calls from the model | Unknown names, non-object arguments, missing, non-string or over-long arguments are rejected and returned to the model as errors | `tools.py` (`execute_tool`) |
| Endless tool loop | `MAX_STEPS` and `MAX_TOOL_CALLS`; on the step limit the agent really escalates before telling the customer a human will follow up | `agent.py` |
| Claiming an action that did not happen | Step-limit reply is sent only after a real escalation record; the prompt also forbids it (prompt-only part is a known gap) | `agent.py`, `prompt.py` |
| Running tool calls from a cut-off or refused answer | `max_tokens` and `refusal` stop reasons are checked before any tool runs; a cut-off answer escalates instead | `agent.py`, `tests/test_anthropic.py` |
| Runaway spend | Hard cap on real LLM calls per process (`--max-calls`, `SUPPORT_AGENT_MAX_CALLS`), HTTP 429 when reached | `llm.py` (`Budget`) |
| State leaking between requests | Fresh fake store per request (`serve`, Python API) or per conversation (chat page) | `agent.py`, `store.py` |
| Abusive or malformed HTTP requests | Localhost bind by default, body size cap, message length cap, model-name regex, JSON validation | `server.py` |
| Internal details exposed | Unexpected errors return a generic 500 | `server.py` |
| A web page in the user's browser driving the local server (spending LLM calls, overriding the prompt) | Requests with an `Origin` header are refused, POST requires `application/json`, and on a loopback bind the `Host` must be a loopback name (stops DNS rebinding) | `server.py`, `tests/test_server.py` |
| The chat page opening the API to other web pages | Only `support-agent ui` accepts an `Origin` header, and only its own; it binds to this machine only. `serve` still refuses every `Origin` | `server.py`, `tests/test_ui.py` |
| Model or article text running as code in the browser | The page builds DOM nodes with `textContent` only; CSP allows only its own script and style; only three fixed files are served | `web/app.js`, `server.py`, `tests/test_ui.py` |
| Forged or oversized conversation history | Conversations are kept on the server (random id, at most 50, 12 turns each); the browser cannot send history | `sessions.py`, `server.py`, `tests/test_ui.py` |
| Acting twice, or claiming an action the model cannot see | The model gets its earlier tool calls and results; the store lasts for the conversation; a failed turn is rolled back | `sessions.py`, `server.py` |
| Callers rewriting the system prompt | `system_prompt` is rejected (403) unless the server started with `--allow-prompt-override` | `server.py` |
| Secrets and local data | API key only from environment; `.env*`, `.kb_db/` and `.venv/` ignored by git; `.env` blocked by an edit hook | `.gitignore`, `.claude/hooks/protect_files.py` |

## Agent workflow
| Risk | Guardrail | Where |
|---|---|---|
| Editing secret files | PreToolUse hook blocks `.env`, `.env.*` in any letter case | `.claude/hooks/protect_files.py` |
| Skipping the guardrails review | Stop hook blocks finishing once when project files were edited and there is no `Guardrails review:` line | `.claude/hooks/guardrails_review.py` |

## Known gaps
- Conversations live in memory only and are lost when the server restarts.
- The Anthropic SDK path is tested against a local fake of the Messages API, not the real service.
- Staying in scope (refusing questions about other companies or topics) is a prompt rule only. Retrieval can still return a look-alike article, and it has not been tested with a real model.
- CI (`.github/workflows/ci.yml` at the repository root, read-only token) runs lint and tests on every push; it first passed on 2026-12-12. Actions are pinned by major version tag, not by commit hash, and pinned dependencies are not hash-locked or scanned for vulnerabilities.
- The bot version fingerprint covers this package's code and the indexed text, not library versions.
- **No real authentication.** The customer's identity is "whoever types a matching email". Acceptable for a fake registry and a demo; a real system needs authenticated sessions.
- **Retrieval quality is only lightly measured** (15 of 18 top results, 18 of 18 in the top three, on 421 chunks). The relevance threshold (0.62) lets through a look-alike off-topic question (bank password). See `.doc/RAG.md`.
- **The embedding model is downloaded from the internet on first use** (about 80 MB, by Chroma, into `~/.cache/chroma`) with no checksum verification on our side.
- The knowledge base is trusted, written by us. A real, user-editable knowledge base needs review and access control; the injection defenses above reduce the damage but do not stop a model from repeating false or harmful text from an article.
- Prompt injection through the customer's message is only partly mitigated: the *actions* are guarded in code, the *wording of the reply* is not.
- No personal data scrubbing: the customer's message and retrieved text go to the LLM provider as-is. Do not use real customer data.
- The HTTP server has no authentication or per-client rate limit; only the process-wide call budget limits spend. It uses the standard library server, which is fine locally and not for production.
- Run against a real model only on small sets of questions; the quality and safety of its answers have not been evaluated systematically.
- The agent loop uses Anthropic's message format directly, so another provider needs an adapter in `llm.py`.
- The Stop hook was tested only on synthetic transcripts (same caveat as in the Radar project).
