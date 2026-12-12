# AGENTS.md

Entry point for any coding agent (Claude, Cursor, Copilot, etc.).

**Read `CLAUDE.md` first**: it holds the project goal, pipeline, commands and working rules. Do not duplicate its content here.

Quick reference:
- Language: Python 3.11+, package `radar/`, CLI via `radar`.
- Run `pytest -q` and `ruff check .` before declaring any task done.
- No network calls in tests; use `FakeClient`.
- Never commit secrets; API keys come from environment variables only.
- Plans live in `.plan/`, design docs in `.doc/`, agent/rule/skill definitions in `.claude/`.
- On every task, do the guardrails review in `.claude/rules/guardrails.md` and end your report with a `Guardrails review:` line. Never remove or weaken a guardrail without explicit user approval.
