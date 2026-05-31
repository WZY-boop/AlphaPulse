# Test Baseline

Last reviewed: 2026-05-31

## Trusted Phase 1 Trading Kernel Gate

Run from `python-engine`:

```powershell
python -m pytest tests/unit/trading -q --no-cov
python -m ruff check --no-cache src/alphapulse/domain/trading src/alphapulse/app/trading tests/unit/trading
python -m mypy src/alphapulse/domain/trading src/alphapulse/app/trading
python -m black --check src/alphapulse/domain/trading src/alphapulse/app/trading tests/unit/trading
```

Known result:

- Trading unit tests: `25 passed`
- Ruff: passed
- MyPy: passed
- Black: unchanged

## Known Full-Suite Issues

The full `python -m pytest` gate is not yet a reliable project baseline.
Known failures are outside the Phase 1 trading kernel scope:

- `tests/integration/test_api.py`: FastAPI/Starlette `TestClient` is incompatible with the installed `httpx`.
- `tests/integration/test_storage.py`: the DuckDB monkeypatch dummy connection lacks `close()`.
- `tests/unit/test_strategies.py`: one SMA cross test builds a DataFrame from arrays with different lengths.
- Repository-wide coverage is below the configured `80%` threshold.

Resolve these before treating full-suite pytest as a merge gate.
