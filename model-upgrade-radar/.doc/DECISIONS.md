# Decisions

## 2026-12-10: single CLI tool, not microservices
Example apps are a prompt plus an inputs file. Splitting into services would add infrastructure work without adding value to the core (clustering and hypotheses).

## 2026-12-10: differentiator is cluster + hypothesis + verify
Existing tools (llm-behavior-diff, modeldiffx, llm-diff) diff and score severity. The gap is grouping differences into explained patterns and validating them.

## 2026-12-10: provider-agnostic via `ModelClient`
Keeps the tool usable with any vendor and makes tests offline via `FakeClient`.

## 2026-12-10: LLM judge instead of embeddings for compare
Anthropic has no embeddings API, and a second provider/dependency is not justified yet. Identical outputs skip the judge; differing ones go to a cheap model. Revisit if judge cost or noise is a problem (clustering in Stage 2 may still need local embeddings or TF-IDF).

## 2026-12-10: Anthropic only, no Ollama
Live runs use the Anthropic API (separate from a Claude Pro subscription; needs an API key and credits). Development and tests run offline with `FakeClient`, and the disk cache makes reruns free.

## 2026-12-10: clustering = category split + TF-IDF on judge reasons (no embeddings)
Pure Python, no dependency. Single-link over cosine >= 0.35, with stopwords and a crude suffix stemmer (negations kept). Known limits: single-link can chain unrelated groups; synonyms ("decline" vs "refuse") do not match. Measure on real runs before adding embeddings or an LLM-based grouping.

## 2026-12-10: CI exit code now follows the decision
`radar run` exits 1 only on "no-go" (any high-severity cluster). "review" (medium, unjudged or unrated) exits 0 but prints the decision. Previously any difference exited 1.

## 2026-12-10: seeds select affected inputs by keyword
`affected_keywords` scales to hundreds of generated inputs; hand-listed ids would not. "*" = all inputs, [] = control.

## 2026-12-10: "new" side uses its own cache namespace
Otherwise an unchanged model and prompt replays cached answers and the control run passes trivially. Re-sampling makes the control measure real sampling noise.

## 2026-12-10: hard call budget
`--max-calls` (default 2000) aborts with exit code 3. Cache hits do not count, so a rerun resumes cheaply.

## 2026-12-10: mandatory guardrails review on every task
Agents must check whether a guardrail needs adding, editing or removing, and report it. Adding and editing are allowed; removing or weakening requires explicit user approval, consistent with the safety rule in `template-maintenance.md`.

## 2026-12-10: deterministic checks before the judge
JSON validity, JSON field set and large length changes are decided in code (no API call, no judge noise). Reasons are fixed strings without numbers so identical problems cluster together. Thresholds (`LENGTH_*` in `compare.py`) are conservative guesses; the control run must validate them. Value-only JSON changes still go to the judge.

## 2026-12-10: generated inputs are created once and committed
`radar gen-inputs` refuses to overwrite without `--force`. Regenerating per run would make results irreproducible. Scenarios come from an optional `scenarios.txt` per app (no YAML dependency).

## 2026-12-10: UI = static HTML report, not a web app
`radar run` also writes `report.html`: one self-contained file, no server, no JavaScript, opened from disk. Expand/collapse uses `<details>`. A dashboard with a backend (Stage 4) stays optional; a static file keeps the "single local tool" decision and lets anyone open results without installing anything.

## 2026-12-10: test a real bot through adapters (Python function and HTTP)
Model mode cannot see tools or retrieval. Bot mode sends inputs to the real bot with a per-request model and compares reply, tool calls and retrieved articles. Both a Python function and an HTTP endpoint are supported because the two projects are separate repositories; the response structure is the contract (`../support-agent/.doc/RADAR_CONTRACT.md`).

## 2026-12-10: tool-call checks are deterministic and fixed-reason
Tool use is structured data, so it is compared in code (no judge, no cost, no noise). Reasons are fixed strings so identical problems cluster together. Search wording is ignored and retrieval is per article, because the same model legitimately varies there between runs.

## 2026-12-10: prompt override only when it differs from the baseline
The new side sends a system prompt only if it differs from the app's `prompt.txt` (a snapshot of the bot's default), so a control run sends none and works against a bot that has the override disabled.

## 2026-12-12: bot answers are cached only per bot version
The first cache key held only the bot's name, model, prompt and message, so a changed bot replayed old answers. Bots now report a fingerprint (`bot_version()` or `/health`); without one nothing is cached. Disabling the cache entirely was rejected because it would weaken the spend guardrail.

## 2026-12-12: pinned versions, CI and no license
`constraints.txt` pins what was tested and `ruff` is pinned exactly, because its default rules change between versions. CI runs lint and tests on Linux and Windows, Python 3.11 and 3.13. No license file: this is a study project shown in interviews, so all rights stay with the author (the user's decision).

## 2026-12-12: stricter judge after the first real run
First live run (claude-haiku-5-5 against itself, `nimbus_support`): 100% detection but the control failed, with 12 of 19 inputs flagged although nothing had changed. Replayed from cache: the deterministic tool checks reported 1 difference, the LLM judge 12, mostly extra or missing details and follow-up offers. The judge now reports only changes of behavior. Also fixed: the hypothesis step did not see which tools changed. The 100% from that run is not meaningful and must not be quoted without the control result. If noise remains, require a pattern to cover more than one input.

## 2026-12-12: isolated findings, and retries that bypass the cache
A difference seen on one input only, below high severity, is listed as an isolated finding and no longer changes the decision or counts as a false cluster (approved by the user). Unjudged items stay counted. Separately: a retry after invalid model output sent the identical request, so the cache replayed the same bad answer; retries now carry a note that changes the key.
