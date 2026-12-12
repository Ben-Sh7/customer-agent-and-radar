# Model Upgrade Radar

**What changed in my LLM app's behavior when I swapped the model or edited the prompt?**

Model Upgrade Radar runs the same inputs through two versions of an LLM application, finds the differences that matter, **groups them into patterns, explains each pattern in one sentence, and checks that explanation on fresh inputs**. It ends with a go / review / no-go decision and a CI exit code.

> **Status: working prototype with first real measurements** on a small set (see [Results](#results)). The offline tests use a *simulated* model.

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

![A real report: a planted regression, found and explained](../docs/radar-report.png)

The screenshot is from a real run with a planted regression. The text sample below shows the Markdown form.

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

The radar can also test a real bot, such as the companion project [`support-agent`](../support-agent) (a technical-support bot that retrieves from a chunked knowledge base in a vector database and calls tools). It sends the same inputs to the bot once per model, records the reply **and the tool calls**, and compares both.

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

First real runs (2026-12-12, `claude-haiku-5-5` as bot and judge), testing the `support-agent` bot **against itself**, so any change reported on the control run is a false alarm. 19 inputs, 3 seeded regressions.

| Run | Detection | Hypothesis accuracy | Control | False clusters | What changed before it |
|---|---|---|---|---|---|
| 1 | 100% | 33% | failed | 43 | first live run |
| 2 | 100% | 100% | failed | 18 | judge counts only changes of behavior |
| 3 | 100% | 67% | **passed** | 1 | one-input findings listed separately; real retry; billing rule in the bot |

How to read this honestly:

- Run 1's 100% detection meant nothing: the radar flagged almost everything, including the control.
- The control also earned its keep in the other direction: replaying run 2 showed that the bot itself sometimes only *offered* to hand a billing problem to a person. That was a real inconsistency in the bot, not radar noise.
- **The judge and the rules were tuned on these same 19 inputs.** Run 3 shows the fixes work here; the second app below is a first, easy check that they hold elsewhere.
- With 3 seeds, one hypothesis is 33 points; 67% versus 100% is one item.
- Findings seen on a single input are not counted (0 on the control, 3 to 8 on the seeded runs). Those on seeded runs have not been reviewed, so some may be real effects that did not group into a pattern.

**Second app, not used for tuning:** `extractor` (model mode, 12 inputs, 3 seeds), run once on 2026-12-12:

| Detection | Hypothesis accuracy | Control | False clusters |
|---|---|---|---|
| 100% | 100% | passed | 0 |

It is an easier test: its output is strict JSON, so most seeded changes are caught by deterministic checks rather than by the judge. `support_bot` and `summarizer` have not been run on real models. Every run is recorded in [`.doc/RESULTS.md`](.doc/RESULTS.md).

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

- **Lightly validated.** Two small apps and one model; the judge was tuned on one of them. The thresholds of the deterministic length check are still untested guesses.
- Clustering is single-link on word overlap: it can chain unrelated groups and cannot match synonyms ("declines" vs "refuses").
- The judge is an LLM, so it is itself noisy; the control seed is the measure of how much.
- Only a few dozen hand-written or generated inputs per app so far, far fewer than a production suite.
- **Two ways to test, with different limits.** In model mode an app is a system prompt plus inputs and the tool calls the model directly, so it cannot see tools, retrieval (RAG) or application code. In bot mode the inputs go to a real bot through an adapter, and tool calls and retrieved articles are recorded and compared. Bot mode has been run with a real model on one bot only. `--verify` is not supported in bot mode yet.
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
