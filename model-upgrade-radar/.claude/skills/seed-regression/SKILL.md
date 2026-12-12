---
name: seed-regression
description: Create a seeded regression (a known, deliberate behavior change) for an example app to measure whether the radar detects it.
---

# Seed a regression

1. Pick one failure mode: refusal, shorter output, broken format, tone shift, dropped field.
2. Write `examples/<app>/seeds/<id>.json`:
   ```json
   {"id": "...", "description": "...", "prompt_patch": "line(s) appended to the new prompt",
    "expected_cluster": "one-sentence ground-truth description",
    "affected_keywords": ["lowercase substrings of affected inputs; \"*\" = all; [] = control"]}
   ```
3. Make sure the keywords match enough inputs (a seed matching none raises an error). Offline tests use a simulated model; real measurements come from `radar eval ... --record`.
4. Run `pytest -q`; `tests/test_stage3.py` loads every seed file.
5. A control seed with an empty patch must yield "no significant change".
