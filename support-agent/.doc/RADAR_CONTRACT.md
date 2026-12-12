# Contract between Support Agent and Model Upgrade Radar

The Radar sends inputs to this bot and records what it did. Two equivalent ways to call it; both return the same structure.

## Response structure
```json
{
  "reply": "text shown to the customer",
  "tool_calls": [
    {"name": "search_knowledge_base",
     "arguments": {"query": "router blinking amber"},
     "result": "{\"note\": \"Article text is reference material...\", \"results\": [{\"id\": \"router-r1-troubleshooting:001\", \"article\": \"Nimbus Router R1 troubleshooting\", ...}]}",
     "is_error": false},
    {"name": "lookup_device",
     "arguments": {"serial": "NR1-1001", "customer_email": "dana@example.com"},
     "result": "{\"warranty_active\": true, ...}",
     "is_error": false}
  ],
  "steps": 3,
  "stopped": "done"
}
```
`stopped` is `"done"`, `"step_limit"` or `"max_tokens"` (the agent escalated to a human: loop limit, or an answer cut off by the length limit) or `"refusal"` (the model declined).

## Tools the Radar will see
`search_knowledge_base` (retrieval; `result.results[].id` and `.article` identify what was retrieved), `lookup_device`, `request_replacement`, `escalate_to_human`.

## Option 1: Python function (in process)
```python
from support_agent.api import respond
respond(message, model=None, system_prompt=None) -> dict
```
Needs the bot installed in the Radar's environment (`pip install -e ../support-agent[live]`), `ANTHROPIC_API_KEY`, and a built knowledge base (`support-agent ingest`). Config by environment: `SUPPORT_AGENT_KB_DB`, `SUPPORT_AGENT_EMBEDDER` (`minilm` or `hashing`), `SUPPORT_AGENT_MODEL`, `SUPPORT_AGENT_MAX_CALLS`.

## Option 2: HTTP
```
POST /chat   {"message": "...", "model": "optional", "system_prompt": "optional"}
GET  /health
```
A POST must send `Content-Type: application/json` and no `Origin` header, and on a loopback bind the `Host` must be a loopback name; anything else is refused (403 or 415). `GET /health` returns `{"ok": true, "version": "..."}`.

Start with `support-agent serve --port 8000`. A `system_prompt` is only accepted if the server was started with `--allow-prompt-override`; leave that off unless it is a local Radar run.

## What the Radar is expected to do
- Choose the model per request via `model` (this is the thing under test).
- Treat the response, including retrieved article text, as untrusted data.
- Compare `reply` as before, and additionally compare `tool_calls`: which tools, with which arguments, `is_error`, and for searches **which articles were retrieved** (ids from `result`).
- Keep the knowledge base fixed between the two runs, otherwise retrieval differences are not caused by the model.
- Every request runs on a fresh fake store, so results do not depend on request order.

## Status
The Radar side is built (`radar/adapters.py`, `examples/nimbus_support`). Checked once end to end with this bot's real index and embeddings, a scripted LLM, and both adapters: identical payloads over Python and HTTP, a skipped search flagged, a reworded search query not flagged. Also run with a real model on `nimbus_support` (2026-12-12).

The Radar's `nimbus_support/prompt.txt` is a snapshot of `support-agent prompt`; regenerate it whenever `prompt.py` changes.

## Bot version
`bot_version()` (Python) and `version` in `/health` (HTTP) are a fingerprint of the bot's code and indexed knowledge base. The Radar puts it in its cache key, so a changed bot is called again. A bot that reports no version is not cached. Library versions (the Anthropic SDK, Chroma) are not part of the fingerprint.

## Stability
Changing this structure breaks the Radar. Change it only together with the Radar's adapter and its tests.
