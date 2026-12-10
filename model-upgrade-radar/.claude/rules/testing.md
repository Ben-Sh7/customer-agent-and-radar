# Testing

- Tests never call a real model API. Use `radar.clients.FakeClient`, which returns scripted responses keyed by input.
- Every behavior change ships with a test that fails without it.
- Seeded-regression tests live in `tests/seeded/` and use recorded fixtures, so they are deterministic and free.
- Live-model runs are separate, opt-in (`RADAR_LIVE=1`), and their results are written to `.doc/RESULTS.md`, never asserted in unit tests.
- Randomness (sampling, clustering) takes an explicit seed.
