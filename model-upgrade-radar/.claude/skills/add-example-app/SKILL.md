---
name: add-example-app
description: Scaffold a new example app under examples/ (prompt, inputs, config) for testing the radar. Use when adding a new test application.
---

# Add an example app

1. Create `examples/<name>/` with:
   - `prompt.txt`: the app's system prompt (the "old" version).
   - `inputs.jsonl`: 200-500 lines of `{"id": "...", "input": "..."}`. Include edge cases and ambiguous inputs. Generate synthetically with a model if needed and save the file (do not regenerate on each run).
   - `app.yaml`: `name`, `description`, `failure_modes` (e.g. refusal, format, length).
2. Add a smoke test in `tests/` that loads the app and validates the files.
3. List the app in `.doc/ARCHITECTURE.md` under Examples.
4. Hand off to `eval-designer` to add seeded regressions.

Note: `app.yaml` is a human-readable description; the code does not read it.
