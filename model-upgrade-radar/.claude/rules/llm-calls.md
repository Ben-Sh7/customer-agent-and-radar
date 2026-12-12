# LLM calls

- All model access goes through the `ModelClient` protocol in `radar/clients.py`; no direct SDK calls elsewhere. This keeps the tool provider-agnostic.
- API keys come from environment variables only.
- Calls have timeouts, bounded retries with backoff, and a concurrency limit.
- Cache responses on disk keyed by (model, prompt, input, params) so reruns are free and reproducible.
- Judge/hypothesis calls request structured JSON and validate it against a schema; on invalid output, retry once, then record the item as `unjudged` instead of guessing.
- Log token usage per run and print estimated cost in the report.
