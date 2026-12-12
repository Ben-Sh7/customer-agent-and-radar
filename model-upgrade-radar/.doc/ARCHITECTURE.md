# Architecture

```
model mode:  inputs.jsonl + prompt ─► runner ─► model (old) / model (new)
bot mode:    inputs.jsonl ─► runner ─► adapter ─► bot (old model) / bot (new model)
                                   │
                                compare   tool-call checks, then format/length checks,
                                   │      then an LLM judge for what is left
                                cluster   by category, then TF-IDF similarity of reasons,
                                   │      one LLM hypothesis per cluster
                                verify    (model mode only, --verify) probe each hypothesis
                                   │
                                report    report.md + report.html, exit code for CI
```

## Modules (`radar/`)
- `clients.py`: `ModelClient` protocol, `FakeClient`, `AnthropicClient`, disk cache, call budget.
- `adapters.py`: `PythonAdapter`, `HttpAdapter`, response validation, versioned bot cache.
- `appio.py`: load example apps, read and write result JSONL.
- `runner.py`: runs inputs concurrently against a model or a bot.
- `compare.py`: decides which pairs differ meaningfully.
- `cluster.py`: groups differences and writes hypotheses.
- `verify.py`: tests hypotheses on generated inputs.
- `pipeline.py`: `compare_versions` (models) and `compare_bot`.
- `evalsuite.py`: seeded-regression suite and metrics.
- `geninputs.py`: generates test inputs once.
- `report.py`, `htmlreport.py`: Markdown and static HTML reports.
- `cli.py`: `radar run`, `radar eval`, `radar gen-inputs`.

Retries and timeouts come from the Anthropic SDK and the HTTP adapter, not from the runner.

## Examples
`support_bot`, `extractor`, `summarizer` (model mode) and `nimbus_support` (bot mode, tests the
separate `support-agent` project). Each has a prompt, inputs and seeds. `app.yaml` is a
human-readable description only; no code reads it.

## Why this is not microservices
A single local command-line tool. Result files make runs inspectable without another call.
