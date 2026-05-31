# AlphaPulse Phase 4 Kernel Metrics Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build deterministic read-side summary metrics on top of `KernelBacktestResult`.

**Architecture:** Keep canonical kernel events and `KernelBacktestResult` authoritative. Add a pure app-layer metrics builder that consumes the read model and produces equity, drawdown, turnover, fee, and closed-trade statistics without touching strategy execution, risk, order matching, persistence, API, Java, Vue, or AI paths.

**Tech Stack:** Python 3.11, stdlib dataclasses, Decimal, pytest, Ruff, Black, MyPy.

---

## File Structure

- Create `python-engine/src/alphapulse/app/trading/metrics.py`
  - `ClosedTradeMetric`
  - `KernelBacktestMetrics`
  - `KernelBacktestMetricsBuilder`
- Create `python-engine/tests/unit/trading/test_metrics.py`
  - Strategy Runtime one-buy summary metrics
  - equity return/drawdown metrics
  - FIFO closed-trade PnL metrics
  - JSONL replay parity
- Modify `python-engine/src/alphapulse/app/trading/__init__.py`
  - Export metrics read-side types.
- Modify `python-engine/tests/unit/trading/test_public_imports.py`
  - Smoke-test public exports.

## Task 1: Kernel Metrics Summary

- [x] Write failing test for one-buy SMA runtime metrics.
- [x] Verify red because `alphapulse.app.trading.metrics` is missing.
- [x] Implement minimal metrics dataclasses and summary builder.
- [x] Verify green with `python -m pytest tests/unit/trading/test_metrics.py -q --no-cov`.
- [x] Commit `feat: add kernel metrics summary`.

## Task 2: Equity Risk Metrics

- [x] Write failing test for total return and max drawdown over equity path `100 -> 90 -> 120 -> 84 -> 126`.
- [x] Verify red because max drawdown is still zero.
- [x] Implement total return and max drawdown calculation.
- [x] Verify green with `python -m pytest tests/unit/trading/test_metrics.py -q --no-cov`.
- [x] Commit `feat: add kernel equity risk metrics`.

## Task 3: Closed Trade Metrics

- [x] Write failing test for one winning and one losing round trip.
- [x] Verify red because no closed trades are produced.
- [x] Implement long-only FIFO matching by symbol.
- [x] Verify green with `python -m pytest tests/unit/trading/test_metrics.py -q --no-cov`.
- [x] Commit `feat: add closed trade metrics`.

## Task 4: Replay Parity And Exports

- [x] Add JSONL replay parity test for metrics built from replayed read model output.
- [x] Add failing public import smoke coverage for metrics exports.
- [x] Export metrics types from `alphapulse.app.trading`.
- [x] Verify focused tests.
- [x] Commit `chore: export kernel metrics`.

## Quality Gate

Run from `python-engine`:

```powershell
python -m pytest tests/unit/trading -q --no-cov
python -m ruff check --no-cache src/alphapulse/domain/trading src/alphapulse/app/trading tests/unit/trading
python -m mypy --cache-dir .mypy_cache_trading src/alphapulse/domain/trading src/alphapulse/app/trading
python -m black --check src/alphapulse/domain/trading src/alphapulse/app/trading tests/unit/trading
```

Expected: all scoped gates pass. Full repository pytest remains outside the Phase 4 acceptance gate because unrelated legacy failures are already tracked.

## Self-Review

- Spec coverage: the plan covers summary metrics, drawdown, closed-trade PnL, JSONL parity, exports, and scoped verification.
- Placeholder scan: no deferred implementation placeholders are used.
- Type consistency: metrics consume `KernelBacktestResult` and trading-domain `Trade` facts; no legacy float/dataclass result shape is introduced.
