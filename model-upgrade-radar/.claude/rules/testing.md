# Testing

- Tests never call a real model API. Use `radar.clients.FakeClient`, a small function-based fake, or `tests/fake_bot.py`.
- Every behavior change ships with a test that fails without it.
- Offline tests use simulated models, so they prove the machinery, not real-model quality.
- Live runs are manual (`radar run` / `radar eval` with an API key). Record their results with `--record` in `.doc/RESULTS.md`; never assert them in unit tests.
- Anything random takes an explicit seed.
