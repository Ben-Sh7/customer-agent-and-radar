# Maintaining this template

Agents may edit `.claude/`, `CLAUDE.md`, `AGENTS.md` when a rule is missing, wrong, or outdated.

When you do:
1. Make the smallest change that fixes the gap. One concern per edit.
2. Add a dated line to the changelog below with the reason.
3. Keep `CLAUDE.md` and `AGENTS.md` consistent (AGENTS.md only points to CLAUDE.md and the quick reference).
4. Do not loosen safety rules (secrets, no-network tests, honest reporting) without the user's explicit approval.
5. Do not store facts the code or git history already records.

## Changelog
- 2026-12-10: initial template.
- 2026-12-10: seed-regression skill now uses `affected_keywords` (scales to hundreds of inputs) instead of hand-listed ids.
- 2026-12-10: added `rules/guardrails.md` (mandatory add/edit/remove review on every task) and wired it into CLAUDE.md, AGENTS.md and the planner, implementer, reviewer and eval-designer agents.
- 2026-12-10: added Stop hook `guardrails_review.py` that enforces the `Guardrails review:` line after edits.
- 2026-12-10: no template change; example apps and gen-inputs follow the existing add-example-app skill.