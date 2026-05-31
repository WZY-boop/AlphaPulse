# AlphaPulse Strategy Runtime Read Model Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Convert Strategy Runtime kernel events into a stable backtest-style read model that APIs, UI, audit views, and replay can consume.

**Architecture:** Keep the trading kernel event stream authoritative. Add a pure app-layer read model builder that consumes `Event` iterables from either `StrategyRuntimeResult.events` or `JsonlEventStore.read_events()` and produces `KernelBacktestResult`: trade records, order timeline, position/account snapshots, equity curve, final account, and final positions. No legacy backtest rewrite, database schema, API, Java, or Vue changes are included.

**Tech Stack:** Python 3.11, Pydantic v2 trading models, stdlib dataclasses, pytest, Ruff, Black, MyPy.

---

## Scope

Included:

- Read model dataclasses for orders, trades, positions, accounts, and equity points.
- `KernelBacktestResult` summary object.
- `KernelBacktestResultBuilder.build(events)` from typed or raw event payloads.
- Tests proving read-model parity from in-memory runtime events and persisted JSONL replay.
- Public exports and planning doc updates.

Excluded:

- Legacy `BacktestResult` / `PortfolioBacktestResult` compatibility conversion.
- Metric calculation beyond exposing the equity curve and final account/positions.
- API endpoints, Vue screens, Java integration, migrations, or database tables.
- Strategy sizing changes or portfolio allocation migration.

## File Structure

- Create `python-engine/src/alphapulse/app/trading/read_model.py`
  - `OrderTimelinePoint`, `TradeTimelinePoint`, `PositionTimelinePoint`, `AccountTimelinePoint`, `EquityPoint`.
  - `KernelBacktestResult`.
  - `KernelBacktestResultBuilder`.
- Create `python-engine/tests/unit/trading/test_read_model.py`
  - In-memory Strategy Runtime events build the expected result.
  - JSONL replay events build the same result.
  - Portfolio runtime events expose multiple trades, equity points, and final positions.
- Modify `python-engine/src/alphapulse/app/trading/__init__.py`
  - Export read model services.
- Modify `python-engine/tests/unit/trading/test_public_imports.py`
  - Smoke-test new exports.
- Modify `task_plan.md`, `progress.md`, and `findings.md`
  - Record the read-model boundary and verification.

## Task 1: In-Memory Runtime Read Model

**Files:**

- Create: `python-engine/tests/unit/trading/test_read_model.py`
- Create: `python-engine/src/alphapulse/app/trading/read_model.py`

- [x] **Step 1: Write failing test**

Run an existing `SMACrossStrategy` through `LegacyStrategySignalAdapter` and `StrategyPaperRuntime`, then assert `KernelBacktestResultBuilder().build(result.events)` returns one trade, one equity point, final account cash/equity, and final position quantity.

- [x] **Step 2: Run and verify red**

Run:

```powershell
python -m pytest tests/unit/trading/test_read_model.py -q --no-cov
```

Expected: fail because `alphapulse.app.trading.read_model` does not exist.

- [x] **Step 3: Implement minimal read model**

Implement dataclasses and event scanning for `ORDER`, `TRADE`, `POSITION`, and `ACCOUNT` events.

- [x] **Step 4: Verify green**

Run:

```powershell
python -m pytest tests/unit/trading/test_read_model.py -q --no-cov
```

Expected: pass.

## Task 2: JSONL Replay And Portfolio Read Model

**Files:**

- Modify: `python-engine/tests/unit/trading/test_read_model.py`
- Modify: `python-engine/src/alphapulse/app/trading/read_model.py`

- [x] **Step 1: Write failing tests**

Cover:

- JSONL persisted events produce the same `KernelBacktestResult` values as in-memory runtime events.
- Two-symbol portfolio runtime events produce two trades, two equity points, and two final positions.

- [x] **Step 2: Run and verify red**

Run:

```powershell
python -m pytest tests/unit/trading/test_read_model.py -q --no-cov
```

Expected: fail until persisted/replayed events and portfolio final-position handling are supported.

- [x] **Step 3: Implement replay-safe builder behavior**

Make the builder accept typed or dict payloads, keep account snapshots in event order, and compute final positions by latest snapshot per symbol.

- [x] **Step 4: Verify green**

Run:

```powershell
python -m pytest tests/unit/trading/test_read_model.py -q --no-cov
```

Expected: pass.

## Task 3: Public Exports, Docs, And Gates

**Files:**

- Modify: `python-engine/src/alphapulse/app/trading/__init__.py`
- Modify: `python-engine/tests/unit/trading/test_public_imports.py`
- Modify: `task_plan.md`
- Modify: `progress.md`
- Modify: `findings.md`

- [x] **Step 1: Export services**

Export `KernelBacktestResult`, `KernelBacktestResultBuilder`, and timeline point dataclasses.

- [x] **Step 2: Update docs**

Record that the Strategy Runtime now has a stable read model while legacy backtest result parity and metric calculation remain future work.

- [x] **Step 3: Run scoped quality gates**

Run from `python-engine`:

```powershell
python -m pytest tests/unit/trading -q --no-cov
python -m ruff check --no-cache src/alphapulse/domain/trading src/alphapulse/app/trading tests/unit/trading
python -m mypy --cache-dir .mypy_cache_trading src/alphapulse/domain/trading src/alphapulse/app/trading
python -m black --check src/alphapulse/domain/trading src/alphapulse/app/trading tests/unit/trading
```

Expected: all scoped gates pass.

## Self-Review

- Spec coverage: the plan covers in-memory events, JSONL replay, portfolio events, public exports, docs, and scoped verification.
- Placeholder scan: no deferred implementation placeholders are used.
- Type consistency: the read model consumes existing trading-domain models and does not introduce legacy float/dataclass trading facts.
