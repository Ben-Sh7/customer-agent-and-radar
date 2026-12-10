# Architecture

```
inputs.jsonl + prompt(s) ──► runner ──► results_old.jsonl / results_new.jsonl
                                              │
                                           compare  (exact-match skip + LLM judge)
                                              │  flagged differences
                                           cluster  (embed → cluster → hypothesis per cluster)
                                              │  hypotheses
                                           verify   (new inputs probe each hypothesis)
                                              │
                                           report   (md/html + exit code for CI)
```

## Modules (`radar/`)
- `clients.py`: `ModelClient` protocol, `FakeClient`, `AnthropicClient`, `CachedClient` (disk cache).
- `adapters.py`: bot adapters (`PythonAdapter`, `HttpAdapter`), response validation, bot cache and budget. Used by `radar run|eval --bot`.
- `appio.py`: load example apps, read/write result JSONL.
- `pipeline.py`: run old/new, compare, return a `Comparison`.
- `runner.py`: executes inputs concurrently with retries; writes JSONL.
- `compare.py`: decides which input pairs differ meaningfully.
- `cluster.py`: groups differences and produces hypotheses.
- `verify.py`: tests hypotheses on generated inputs.
- `report.py`: Markdown report and the go/no-go decision.
- `htmlreport.py`: single-file static HTML report (no JS, escaped, CSP), written next to the Markdown one.
- `cli.py`: `radar run | compare | report`.

## Examples
- `support_bot`

## Why this is not microservices
Single local tool with a file-based pipeline; each stage reads and writes JSONL, so stages are testable and replayable without network.
