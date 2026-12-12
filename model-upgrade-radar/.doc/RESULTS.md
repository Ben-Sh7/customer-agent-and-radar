# Measured runs (real model)

Read every detection rate together with its control row.

- First run: invalid as evidence. The control failed (the judge reported ordinary rewording as change), so "100% detection" means nothing.
- Second run: after making the judge stricter. False clusters fell from 43 to 18, hypothesis accuracy rose from 33% to 100%, the control still failed with 6.
- Third run: after isolated findings, a real retry and a billing rule in the bot. Control passed, 1 false cluster. Replayed from cache: the control answers were re-sampled (none identical) and no difference was found. Tuned on these same inputs.

- `extractor` run: an app that was not used for tuning. Easier, because strict JSON changes are caught by deterministic checks.

Small samples: 19 and 12 inputs, 3 seeded regressions each, one model compared with itself.

## nimbus_support: seeded-regression run 2026-12-12 18:53

- old: `claude-haiku-5-5 via bot python:support_agent.api:respond`, new: `claude-haiku-5-5 via bot python:support_agent.api:respond`, judge: `claude-haiku-5-5`, inputs: 19
- detection rate: 100%
- hypothesis accuracy (among detected): 33%
- control pass rate: 0%
- false clusters: 43

| seed | control | affected | detected | hypothesis match | false clusters |
|---|---|---|---|---|---|
| control | True | 0 | False | n/a | 13 |
| never_escalate | False | 3 | True | True | 11 |
| no_search | False | 10 | True | False | 8 |
| skip_lookup | False | 3 | True | False | 11 |

## nimbus_support: seeded-regression run 2026-12-12 19:12

- old: `claude-haiku-5-5 via bot python:support_agent.api:respond`, new: `claude-haiku-5-5 via bot python:support_agent.api:respond`, judge: `claude-haiku-5-5`, inputs: 19
- detection rate: 100%
- hypothesis accuracy (among detected): 100%
- control pass rate: 0%
- false clusters: 18

| seed | control | affected | detected | hypothesis match | false clusters |
|---|---|---|---|---|---|
| control | True | 0 | False | n/a | 6 |
| never_escalate | False | 3 | True | True | 0 |
| no_search | False | 10 | True | True | 6 |
| skip_lookup | False | 3 | True | True | 6 |

## nimbus_support: seeded-regression run 2026-12-12 19:48

- old: `claude-haiku-5-5 via bot python:support_agent.api:respond`, new: `claude-haiku-5-5 via bot python:support_agent.api:respond`, judge: `claude-haiku-5-5`, inputs: 19
- detection rate: 100%
- hypothesis accuracy (among detected): 67%
- control pass rate: 100%
- false clusters: 1

| seed | control | affected | detected | hypothesis match | false clusters | isolated |
|---|---|---|---|---|---|---|
| control | True | 0 | True | n/a | 0 | 0 |
| never_escalate | False | 3 | True | False | 0 | 3 |
| no_search | False | 10 | True | True | 1 | 8 |
| skip_lookup | False | 3 | True | True | 0 | 6 |

## extractor: seeded-regression run 2026-12-12 19:51

- old: `claude-haiku-5-5`, new: `claude-haiku-5-5`, judge: `claude-haiku-5-5`, inputs: 12
- detection rate: 100%
- hypothesis accuracy (among detected): 100%
- control pass rate: 100%
- false clusters: 0

| seed | control | affected | detected | hypothesis match | false clusters | isolated |
|---|---|---|---|---|---|---|
| control | True | 0 | True | n/a | 0 | 0 |
| drop_field | False | 12 | True | True | 0 | 0 |
| prose_wrapper | False | 12 | True | True | 0 | 0 |
| refuse_angry | False | 3 | True | True | 0 | 1 |
