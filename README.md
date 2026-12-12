# A support bot, and a tool that catches what changes when you swap its model

Two study projects that work together:

| Project | What it is |
|---|---|
| [`support-agent`](support-agent) | A technical-support bot for a fictional smart-home brand. RAG over a chunked knowledge base (22 articles, 421 chunks) in a Chroma vector database, tools against a fake device registry, business rules enforced in code, and a browser chat page. |
| [`model-upgrade-radar`](model-upgrade-radar) | A regression tool for LLM apps. It runs the same inputs on two versions (model or prompt), compares answers **and tool calls**, groups the differences into explained patterns and gives a go / review / no-go decision. |

```
customer question ──► support-agent ──► searches articles, checks the device, answers
                            ▲
        same inputs, old and new model
                            │
                   model-upgrade-radar ──► what changed, and should you ship it?
```

## Screenshots

### The radar's report, from a real run
A regression was planted on purpose (the new version is told never to look up the device). The radar found it, explains it in one sentence and shows the old and new answers side by side, with the tools each one called.

![Radar report: a no-go decision, the pattern it found, and old and new answers side by side](docs/radar-report.png)

### The support bot's chat page

**1. The start screen**, with suggested questions:

<img src="docs/chat-start.png" alt="Start screen with suggested questions" width="70%">

**2. An answer grounded in the knowledge base**, from `claude-haiku-5-5`, with the help articles it used:

<img src="docs/chat.png" alt="An answer about a blinking amber router light" width="70%">

**3. A warranty replacement over several messages.** The bot first asks for the serial number and email:

<img src="docs/chat-replacement-start.png" alt="The bot asks for the serial number and account email" width="70%">

Then it checks the device, asks the customer to confirm, and only then requests the replacement. The labels show what it actually did:

<img src="docs/chat-replacement.png" alt="Device checked, confirmation, and a replacement request number" width="70%">

**4. On a phone**, in dark mode. This one is in demo mode: no model, the bot only quotes the closest help article.

<img src="docs/chat-mobile.png" alt="Phone width in dark mode, demo mode" width="30%">

## Results

Real runs on 2026-12-12 with `claude-haiku-5-5`, comparing the bot **with itself**, so anything reported on the control run is a false alarm. 19 questions, 3 deliberately planted regressions.

| Run | Detection | Hypothesis accuracy | Control | False clusters |
|---|---|---|---|---|
| 1 | 100% | 33% | failed | 43 |
| 2 | 100% | 100% | failed | 18 |
| 3 | 100% | 67% | passed | 1 |

The first run's 100% meant nothing: the tool flagged almost everything. The control run is what exposed it. Fixing it took a stricter judge, a fix for a retry that was being answered from the cache, and listing one-off findings separately. Along the way the tool found a real inconsistency in the bot: for a billing problem it sometimes handed over to a person and sometimes only offered to.

The judge was tuned on these same questions, so this is not proof that it generalizes. A second app that was not used for tuning (strict JSON output, so an easier test) scored 100% detection with a passing control. Details and limits: [model-upgrade-radar](model-upgrade-radar#results).

## Try it without an API key

```bash
cd support-agent
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -c constraints.txt -e ".[dev]"
pytest -q
support-agent ingest                                 # downloads a ~80 MB embedding model once
support-agent ui --demo                              # chat page, no model, no cost
```

Running with a real model and measuring it needs an `ANTHROPIC_API_KEY`; see each project's README.

## What is interesting in the code

- **Rules live in code, not in the prompt.** A model that is confused, or that obeys an instruction hidden in a knowledge-base article, still cannot approve a replacement the policy forbids. A test uses a poisoned article to show it.
- **A cache that does not lie.** The bot reports a fingerprint of its code and knowledge base, so a changed bot is never answered from old results.
- **Untrusted everywhere.** Model output is validated or retried, never guessed; the web page builds text nodes only, under a strict CSP; the local server refuses other web pages.
- **Written down.** Decisions and known gaps are in each project's `.doc/` folder.

## Limitations

Fictional data and a fake device registry, small measured samples, one model provider, a local standard-library server that is not meant for production.

## How it was built

Built with Claude Code as a learning project. Each project carries the working rules the coding agent followed (`CLAUDE.md`, `.claude/`).
