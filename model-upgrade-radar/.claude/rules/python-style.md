# Python style

- Python 3.11+, full type hints, `from __future__ import annotations`.
- Data containers are `@dataclass(frozen=True)` or pydantic models; no loose dicts across module boundaries.
- Small pure functions; side effects (network, disk) only in `runner.py` and `report.py`.
- Errors: raise specific exceptions, never swallow. LLM output is untrusted: validate before use.
- Formatting and lint: ruff (`ruff format`, `ruff check`).
- No new dependency without a one-line justification in `.doc/DECISIONS.md`.
