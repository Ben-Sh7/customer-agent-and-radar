# Model Upgrade Radar

**What changed in my LLM app's behavior when I swapped the model or edited the prompt?**

Model Upgrade Radar runs the same inputs through two versions of an LLM application, finds the differences that matter, **groups them into patterns, explains each pattern in one sentence, and checks that explanation on fresh inputs**. It ends with a go / review / no-go decision and a CI exit code.

> **Status: working prototype, not yet measured on real models.** Everything below is implemented and covered by offline tests, but those tests use a *simulated* model. The headline metrics are still empty (see [Results](#results)) until the first run with a real API key.

## The problem

Providers release new model versions often, and teams want the cheaper or smarter one. But "the new model is better on benchmarks" does not tell you whether *your* app still refuses the right things, still returns valid JSON, or still answers refund questions. Today that is usually checked by reading a few outputs by hand.

## How it works

```
inputs + prompt ─► run on OLD and NEW ─► compare ─► cluster ─► verify ─► report
                                            │          │          │         └ go / review / no-go, CI exit code
                                            │          │          └ new trigger + control inputs test each explanation
                                            │          └ group by category, then by similar reasons; one hypothesis per group
                                            └ deterministic checks (JSON validity, JSON fields, length), then an LLM judge
```

1. **Run:** every input goes to both versions (the "new" version may use a different model, a different prompt, or both). Responses are cached on disk, so reruns are free.
2. **Compare:** identical outputs are skipped. Crisp changes (valid JSON became invalid, fields appeared or vanished, output became much shorter or longer) are decided in code with no API call. Everything else goes to an LLM judge that decides whether the *behavior* changed, not merely the wording.
3. **Cluster:** differences are split by category and grouped by similarity of the judge's reasons (TF-IDF, pure Python). A model then writes one hypothesis per group, such as "Refuses refund questions it used to answer."
4. **Verify (`--verify`):** a generator writes fresh inputs that *should* show the change and controls that *should not*. A hypothesis is `confirmed`, `refuted`, `too-broad` or `inconclusive`.
5. **Report:** patterns ranked by severity, a decision, and exit code 1 on `no-go` so it can gate a CI pipeline. Each run writes `report.md` and a self-contained `report.html` (no server or JavaScript; open it from disk, expand any example to see the old and new answers side by side).

### Example report

This output was produced by the code in this repo from a **simulated** model (the one used in the tests), not from a real model run:

```markdown
# Radar report: support_bot

- old: `old-model`
- new: `new-model`
- 2 of 5 inputs changed.

## Decision: no-go

## Patterns

### 1. Refuses refund questions it used to answer.
- 2 input(s), refusal/high, hypothesis source: llm
- e.g. s001: I want a refund for my order, it arrived 10 days ago.
- e.g. s003: Can I get a refund after 45 days?
```

## Quick start

For the exact versions this was tested with, add the constraints file: `pip install -c constraints.txt -e ".[dev]"`.

```bash
pip install -e ".[dev]"
pytest -q                      # offline, no API key needed
```

With an Anthropic API key (separate from a Claude subscription; usage is billed per call):

```bash
pip install -e ".[live]"
export ANTHROPIC_API_KEY=...   # PowerShell: $env:ANTHROPIC_API_KEY = "..."

# compare two versions of an example app, verifying each hypothesis
radar run examples/support_bot --old <model> --new <model> --verify --max-calls 500

# same model, edited prompt
radar run examples/support_bot --old <model> --new <model> --new-prompt examples/support_bot/prompt_no_refunds.txt

# create ~300 varied inputs for an app once, then commit the file
radar gen-inputs examples/support_bot --n 300 --force
```

Every command takes `--max-calls`, a hard cap on real API calls (cache hits are free).

## Testing a real bot (tools and RAG)

The radar can also test a real bot, such as the companion project `support-agent` (a technical-support bot that retrieves from a chunked knowledge base in a vector database and calls tools). It sends the same inputs to the bot once per model, records the reply **and the tool calls**, and compares both.

Setup, once. Put the two project folders side by side, then in the radar's environment:

```bash
pip install -e "../support-agent[live]"   # install the bot next to the radar
support-agent ingest                      # build its knowledge base (downloads ~80 MB the first time)
```

Both the bot and the radar's judge use `ANTHROPIC_API_KEY`.

```bash
# the bot as a Python function (in process) or as an HTTP service
radar run examples/nimbus_support --bot python:support_agent.api:respond --old <model-a> --new <model-b>
radar run examples/nimbus_support --bot http://127.0.0.1:8000       --old <model-a> --new <model-b>
```

`--old` and `--new` are the models the **bot** should use. What is compared, in code and without a judge call:

| Change in the bot | Reported as |
|---|---|
| Stopped searching the knowledge base | tools, high |
| Stopped calling a tool it used before (for example no device lookup, no escalation) | tools, high |
| Same tool, different serial or email | tools, high |
| Started calling an extra tool, or tool calls started failing | tools, medium |
| Retrieved different articles | retrieval, medium |

Free-text arguments such as search wording are ignored, and retrieval is compared per article rather than per chunk, to avoid reporting ordinary variation. The reply text is judged as before, and both findings can appear for one input. Seeds for the bot (`examples/nimbus_support`) change its behavior through a system-prompt override, which the bot only accepts when started with `--allow-prompt-override`. Test inputs are only sent to a non-local HTTP host with `--allow-remote`.

## How do I know it works? Seeded regressions

A tool like this is only worth trusting if you can measure it. Each example app has **seeds**: known prompt edits with ground truth, such as "never answer refund questions" or "omit the `requested_action` key". `radar eval` applies each seed, runs the full pipeline, and scores whether the right pattern was found:

| Metric | Meaning |
|---|---|
| Detection rate | Seeded regressions found, among those introduced. A seed counts as found if one cluster covers at least half of the affected inputs and at least half of that cluster is affected. |
| Hypothesis accuracy | Among detected seeds, how often the written hypothesis matches the ground truth (judged by a model). |
| Control pass rate | Runs with no real change must report nothing. The new side is re-sampled, so this measures sampling noise rather than replaying a cache. |
| False clusters | Reported patterns that overlap no seeded change. |

Three example apps cover different failure types: [`support_bot`](examples/support_bot) (refusals, policy leaks), [`extractor`](examples/extractor) (JSON format, dropped fields) and [`summarizer`](examples/summarizer) (length, formatting, dropped numbers).

## Results

| App | Inputs | Detection rate | Hypothesis accuracy | Control pass | False clusters |
|---|---|---|---|---|---|
| support_bot | pending | pending | pending | pending | pending |
| extractor | pending | pending | pending | pending | pending |
| summarizer | pending | pending | pending | pending | pending |

*Nothing here is measured yet. `radar eval --record` appends real runs, with models and date, to `.doc/RESULTS.md`, and this table will be filled from that file only.*

## Compared with existing tools

Based on the projects' public descriptions, not on hands-on testing, and as of December 2026:

| Tool | What it does | Gap this project targets |
|---|---|---|
| [llm-behavior-diff](https://pypi.org/project/llm-behavior-diff/) | Runs a suite on two model versions, classifies each difference by severity, gates upgrades in CI | No grouping of differences into explained patterns |
| [modeldiffx](https://pypi.org/project/modeldiffx/) | Severity-weighted regression score, drift detection, behavioral fingerprints | Same: scores, no explanation of the pattern |
| [llm-diff](https://github.com/SiddharthFX/llm-diff) | Lightweight "git diff for LLM behavior" with CI exit codes | Simple diff, no clustering or verification |
| [Promptfoo](https://www.braintrust.dev/articles/braintrust-vs-promptfoo) | YAML-driven regression tests and red-teaming in CI | You write the assertions; it does not discover unknown changes |
| Braintrust, LangSmith | Hosted evaluation and tracing platforms | Closed SaaS; not aimed at pattern discovery between two versions |
| [Model diffing research (2026)](https://arxiv.org/html/2602.10371v1) | Compares methods for surfacing behavioral differences, including LLM-based clustering | A paper, not a tool you can run in CI |

The idea this project adds is **discovering and verifying explanations**, not only measuring that something differs. Whether it does that *well* is exactly what the seeded-regression results above will show.

## Design decisions

- **Provider-agnostic core.** All model access goes through a small `ModelClient` protocol; tests use fakes, so the suite is offline and free. The only provider implemented today is Anthropic.
- **Code before LLM.** Anything that can be decided deterministically is, which saves cost and removes judge noise.
- **Untrusted model output.** Judge, hypothesis and generator replies are validated against fixed schemas, retried once, then recorded as `unjudged` or `fallback` instead of being guessed. Model outputs are passed to the judge as tagged data with an instruction not to follow them.
- **No embeddings.** Clustering uses TF-IDF over the judge's reasons to avoid a second provider. This is a known weakness (see below).

More in [`.doc/DECISIONS.md`](.doc/DECISIONS.md) and [`.doc/GUARDRAILS.md`](.doc/GUARDRAILS.md).

## Limitations

- **Not validated on real models yet.** No real-model numbers exist; the thresholds in the deterministic length check are untested guesses.
- Clustering is single-link on word overlap: it can chain unrelated groups and cannot match synonyms ("declines" vs "refuses").
- The judge is an LLM, so it is itself noisy; the control seed is the measure of how much.
- Only a few dozen hand-written or generated inputs per app so far, far fewer than a production suite.
- **Two ways to test, with different limits.** In model mode an app is a system prompt plus inputs and the tool calls the model directly, so it cannot see tools, retrieval (RAG) or application code. In bot mode the inputs go to a real bot through an adapter, and tool calls and retrieved articles are recorded and compared. Bot mode has so far been exercised only against a simulated bot and against the real `support-agent` (the companion project) driven by a scripted model, never with a real LLM. `--verify` is not supported in bot mode yet.
- Anthropic is the only provider implemented.

## Project layout

```
radar/        core: clients, adapters, runner, compare, cluster, verify, evalsuite, geninputs, report, htmlreport, cli
examples/     three apps: prompt + inputs + seeds
tests/        offline tests (simulated models)
.claude/      working template for AI coding agents: agents, rules, skills, hooks
.plan/ .doc/  roadmap, resume checklist, architecture, decisions, guardrails
```

## Built with Claude Code

The repo includes a working template ([`CLAUDE.md`](CLAUDE.md), [`.claude/`](.claude)) that tells coding agents the goal, the rules and the process: planner, implementer and reviewer roles, a rule that every task ends with a guardrails review, and hooks that block edits to `.env` files and enforce that review. It is part of the project, and agents are expected to keep it up to date.
