# Roadmap

Mark a stage done only when its exit criteria are verified.

## Stage 0: skeleton (done)
- [x] Project layout, agent template, rules, stubs
- Exit: `pytest -q` passes on the smoke test.

## Stage 1: run + compare (code done, live run pending)
- [x] `ModelClient` protocol, `FakeClient`, `AnthropicClient`, disk cache
- [x] `runner`: concurrent runs, results stored as JSONL
- [x] `compare`: LLM judge flags behavior changes (no embeddings, see DECISIONS)
- [x] CLI `radar run`, Markdown report, exit code 1 when changes are found
- [ ] First live run on `support_bot` (needs ANTHROPIC_API_KEY + `pip install -e ".[live]"`)
- [ ] Expand `support_bot` inputs from 5 to ~300
- Exit: report lists differing inputs for `examples/support_bot` from a real run.

## Stage 2: cluster + hypotheses (the differentiator) (code done, offline)
- [x] Cluster differences: split by judge category, then TF-IDF similarity of reasons
- [x] One LLM hypothesis per cluster, validated, with fallback to the most common reason
- [x] `report`: patterns section, go / review / no-go decision, CI exit code 1 on no-go
- [ ] Check cluster quality and hypotheses on a real run (needs API key)
- Exit: seeded regression is reported as a cluster with a correct hypothesis.

## Stage 3: verify + measure (code done, offline; live measurement pending)
- [x] `verify`: trigger/control inputs per hypothesis -> confirmed / refuted / too-broad / inconclusive
- [x] Seeded-regression suite (`radar eval`) for support_bot: 3 seeds + control, metrics, `--record`
- [x] Call budget (`--max-calls`), judge prompt-injection hardening
- [x] Three example apps with seeds (support_bot, extractor, summarizer); `radar gen-inputs` to expand inputs
- [x] Deterministic checks (JSON validity/fields, length) decided in code before the judge
- [ ] Run the seeded suite on all 3 apps with real models
- [ ] Record detection rate in `.doc/RESULTS.md` from a REAL run

**The live run needs an API key; see the unchecked items above.**

## Stage 4 (optional): web dashboard
- [x] Static HTML report per run (`report.html`)
- [ ] Browse/compare multiple runs (needs a small server or an index page)

## Portfolio
- [x] README (honest: results table is empty until a real run)
- [ ] Fill the README results table from `.doc/RESULTS.md` after the first real `radar eval --record`
- [ ] Replace the simulated example report with a real one

## Stage 5: test a real tool-using bot (built, offline; live run pending)
Target: `../support-agent` (project 1 of 2): a technical-support bot with RAG (chunked knowledge base in a Chroma vector database) and tools. Contract: `../support-agent/.doc/RADAR_CONTRACT.md`.
- [x] `radar/adapters.py`: `PythonAdapter("module:function")` and `HttpAdapter(url)`, strict validation of the bot's response, remote hosts refused without `--allow-remote`, disk cache, call budget
- [x] Results store tool calls; `radar run|eval --bot ... --old <model> --new <model>`
- [x] Deterministic tool-call and retrieval checks (new categories `tools` and `retrieval`)
- [x] Reports (Markdown and HTML) show old and new tool summaries
- [x] `examples/nimbus_support`: 17 hand-written inputs; seeds `no_search`, `skip_lookup`, `never_escalate` and a control
- [x] Integration checked once: the real bot (real index, real MiniLM embeddings, scripted LLM) through both adapters
- [ ] **Run with a real LLM** (needs an API key for the bot and for the radar's judge): measure detection, tune the heuristics, record in `.doc/RESULTS.md`
- [ ] `--verify` in bot mode
- [ ] More inputs for `nimbus_support` (`radar gen-inputs`, then commit)
- [ ] Automatic check that `prompt.txt` still equals the bot's default prompt
