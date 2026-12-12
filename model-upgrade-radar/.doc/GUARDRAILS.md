# Guardrails

Controls that keep the tool, and the agents working on it, safe and honest. None of these is a substitute for reviewing results.

## Tool runtime (what the radar does when it runs)
| Risk | Guardrail | Where |
|---|---|---|
| Runaway API spend | Hard cap on real API calls, run aborts with exit code 3 | `Budget`, `--max-calls` |
| Paying twice for the same call | On-disk response cache (cache hits are free) | `CachedClient` |
| Judge/hypothesis model returns junk | JSON validated against allowed values, one retry, then `unjudged` / `fallback` (never guessed) | `compare.py`, `cluster.py` |
| Prompt injection via model outputs reaching the judge | Content wrapped in XML tags, system prompts state it is data not instructions, output strictly validated | `JUDGE_SYSTEM`, `HYPOTHESIS_SYSTEM` |
| A wrong hypothesis presented as fact | Hypothesis source shown in the report; `--verify` tests it on fresh trigger and control inputs | `verify.py` |
| Noise mistaken for regression | Control seed re-samples the same model and must report nothing | `evalsuite.py` |
| Vacuous seeds | A seed matching no inputs raises an error | `score_seed` |
| Judge noise on crisp changes | Format (JSON validity/fields) and large length changes decided by deterministic checks, no LLM | `check_pair` in `compare.py` |
| Model or input text injecting script into the HTML report | Every dynamic string is HTML-escaped; page has no JavaScript and a Content-Security-Policy `default-src 'none'` that blocks scripts and all network access | `radar/htmlreport.py`, `tests/test_htmlreport.py` |
| Test inputs leaving the machine when testing a bot | `HttpAdapter` refuses any non-loopback host unless `--allow-remote`, and only accepts http/https URLs | `adapters.py`, `tests/test_bot.py` |
| Malformed or hostile bot responses | Strict schema validation, size caps (reply 20k characters, 50 tool calls, 50k per result, 1 MB response) and a request timeout; invalid responses raise a clear error | `adapters.py` |
| A `--bot` spec used to import arbitrary code paths | Python specs must match `package.module:function` | `adapters.py` |
| Spend through the bot | Each real bot request counts against `--max-calls`; cache hits are free; the bot also enforces its own LLM budget | `adapters.py` |
| Prompt-change tests against a bot that forbids them | A 403 is mapped to a hint to start the bot with `--allow-prompt-override`; the radar never sends a prompt unless it differs from the baseline | `adapters.py`, `pipeline.py` |
| Tool-call noise reported as regressions | Free-text arguments ignored, only short identifier-like values compared; retrieval compared per article; the new side is re-sampled in the control run | `compare.py` |
| A changed bot answered from the cache (a regression reported as "no change") | The bot's version fingerprint is part of the cache key; a bot that reports none is not cached | `adapters.py`, `tests/test_bot.py` |
| A refused or cut-off answer compared as if it were complete | The reply carries a visible marker for `refusal` and `max_tokens` | `clients.py`, `tests/test_anthropic_client.py` |
| Overwriting curated or reproducible inputs | `gen-inputs` refuses to overwrite without `--force`; spend capped by `--max-calls` (default 200) | `cli.py` |
| Secrets | API key only from environment; `.env*` ignored by git | `.gitignore`, hook |

## Agent workflow (what Claude agents may and may not do here)
| Risk | Guardrail | Where |
|---|---|---|
| Editing secret files | PreToolUse hook blocks `.env`, `.env.*` (not `.env.example`) | `.claude/hooks/protect_files.py` |
| Reading secrets, force-push | Denied in permissions | `.claude/settings.json` |
| Network calls in tests | Rule: tests use fakes only | `.claude/rules/testing.md` |
| Invented results | Only measured live runs go into `RESULTS.md` | `eval-designer` agent, `RESUME.md` |
| Claiming done without verifying | Rule: run `pytest`/`ruff` and report real output | `CLAUDE.md` |
| Skipping the guardrails review | Stop hook blocks finishing once if project files were edited and the reply has no `Guardrails review:` line | `.claude/hooks/guardrails_review.py` |
| Template drift or loosened safety rules | Edits must be small, logged, and safety rules need user approval | `.claude/rules/template-maintenance.md` |

## Known gaps
- A real regression that affects a single input below high severity is only listed as an isolated finding; it does not change the go/no-go decision.
- CI (`.github/workflows/ci.yml` at the repository root, read-only token) runs lint and tests on every push; it first passed on 2026-12-12. Actions are pinned by major version tag, not by commit hash, and pinned dependencies are not hash-locked or scanned for vulnerabilities.
- The Stop hook checks only that the `Guardrails review:` line exists, not that the review was done well. It sees edits made with Edit/Write tools, not files changed through shell commands.
- The Stop hook reads Claude Code's transcript file format and was tested only on synthetic transcripts. If the format differs, it fails open (does nothing) instead of blocking. Verify it once in a real session.
- Hook commands use paths relative to the working directory, so they only work when Claude Code is started from the project folder.
- The hook only guards Edit/Write, not shell commands that write files.
- Length thresholds in the deterministic checks are unvalidated guesses; sampling noise could produce false length clusters. The control seed is the test for this, but it has not run on a real model.
- `gen-inputs` asks the model not to produce real personal data, but nothing verifies that.
- No PII scrubbing: inputs and outputs are sent to the API as-is. Do not use real customer data.
- No rate-limit handling beyond the SDK's built-in retries.
- The HTML report was checked visually once in Edge (dark mode) on simulated data only; light mode and phone width were not checked in a browser.
- `PythonAdapter` imports and runs the named module in this process with full permissions. The spec comes from the command line, so only point it at code you trust.
- The tool-call and retrieval checks are heuristics (identifier-like arguments are short tokens without spaces; retrieval overlap threshold 0.5 per article) and assume the bot's tool names (`search_knowledge_base`). They have been exercised on a simulated bot and on the real support-agent with a scripted model, never on a real LLM.
- `nimbus_support/prompt.txt` is a snapshot of the bot's default prompt; nothing checks that it still matches, so a drifted snapshot would make the "new" side differ for the wrong reason.
- Bot-mode comparison reports tool changes and reply changes separately; a reply regression on an input whose tool use also changed is reported as its own finding.
- Bot caching trusts the bot's own version string: a bot whose version does not change when its behavior does would still be answered from the cache. Use a fresh `--cache-dir` when in doubt.
