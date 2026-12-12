# Measured runs (real model)

Read every detection rate together with its control row.

- First run: invalid as evidence. The control failed (the judge reported ordinary rewording as change), so "100% detection" means nothing.
- Second run: after making the judge stricter. False clusters fell from 43 to 18, hypothesis accuracy rose from 33% to 100%, the control still failed with 6.
- The fixes made after the second run (isolated findings, a real retry, a billing rule in the bot) are **not measured yet**.

Small sample: 19 inputs, 3 seeded regressions, one model compared with itself.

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
