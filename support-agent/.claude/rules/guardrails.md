# Guardrails review (every change, every agent)

`.doc/GUARDRAILS.md` is the source of truth for what protects the tool and the agent workflow. On **every** task that changes code, prompts, tests, settings, hooks, rules or dependencies, run this check before declaring the task done.

## The check
Ask, for the change you made or planned:
1. **Add:** does it introduce a new risk? Typical triggers: a new API call or provider, a new place where model output is used or parsed, a new file/secret/path, new user-controlled input, a new command or permission, a loop that can spend money, a new dependency.
2. **Edit:** does it make an existing guardrail wrong, too weak, too strict or out of date? (For example a renamed flag, a moved file, a changed default or threshold.)
3. **Remove:** is a guardrail now redundant, dead, or blocking legitimate work?

## What to do with the answer
- **Add / edit:** make the change in the same diff as the code, with a test where it is testable, and update the tables and "Known gaps" in `.doc/GUARDRAILS.md`.
- **Remove or weaken:** do NOT do it on your own. Propose it to the user with the reason and the risk it leaves, and wait for explicit approval (see `template-maintenance.md`, rule 4). Only after approval, remove it and record the decision in `.doc/DECISIONS.md`.
- **No change needed:** say so in one line in your final report ("Guardrails review: no change, because ..."). Never skip the line.

## Always in scope
Spend and rate limits, secrets and `.env` handling, prompt injection through model inputs/outputs, validation of untrusted LLM output, honest reporting of results (no invented numbers), personal data sent to APIs, and what the agent's own permissions and hooks allow.

## Enforcement
A Stop hook (`.claude/hooks/guardrails_review.py`) blocks finishing once when project files were edited and the reply lacks a `Guardrails review:` line. Satisfy it properly; do not just paste the line.

## Keep it honest
- A guardrail that is documented but not enforced (or not tested) is listed under "Known gaps", not in the main tables.
- Prefer enforcement in code, hooks or permissions over prose. If only a rule in text exists, say so.
