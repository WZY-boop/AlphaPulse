# AlphaPulse Unified Strategy Runtime Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Connect existing SMA and portfolio signal generation into the Phase 1-3 trading kernel through a narrow adapter and paper runtime.

**Architecture:** Keep legacy backtest functions intact. Add `alphapulse.app.trading.strategy_runtime` as an app-layer adapter that converts legacy `generate_signals` DataFrames into typed trading-domain `Signal` + next-bar execution intents, then runs those intents through `PaperTradingLoop`. The canonical path remains `Signal -> OrderRequest -> Risk/Audit -> PaperGateway -> Portfolio`, with no AI/API/Java/Vue dependency introduced.

**Tech Stack:** Python 3.11, Pandas, Pydantic v2 trading models, pytest, Ruff, Black, MyPy.

---

## Scope

Included:

- Adapter for single-symbol legacy strategies such as `SMACrossStrategy`.
- Adapter for portfolio legacy strategies such as `PortfolioSMACrossStrategy`.
- Conversion from legacy signal rows to typed `Signal`, deterministic `request_id`, deterministic `idempotency_key`, and next-bar `Bar`.
- A small `StrategyPaperRuntime` that submits adapted intents into `PaperTradingLoop` and returns emitted events, trading results, account, and positions.
- Unit tests proving both SMA and portfolio adapters execute through the existing paper trading kernel event chain.
- Public exports and project tracking docs.

Excluded:

- Rewriting `backtest_sma_cross` or `backtest_portfolio_sma_cross`.
- Exact parity with the legacy equity curve or portfolio allocation math.
- API endpoints, UI workbench screens, Java integration, live trading, or Agent/MCP commands.
- Stop-loss/take-profit migration and dynamic sizing beyond fixed lot quantity.

## File Structure

- Create `python-engine/src/alphapulse/app/trading/strategy_runtime.py`
  - `StrategyOrderIntent`: signal plus next-bar order execution metadata.
  - `StrategyRuntimeResult`: runtime output with events, results, account, and positions.
  - `LegacyStrategySignalAdapter`: converts single-symbol and portfolio legacy strategy signals.
  - `StrategyPaperRuntime`: submits intents through `PaperTradingLoop`.
- Create `python-engine/tests/unit/trading/test_strategy_runtime.py`
  - End-to-end adapter tests for SMA and portfolio strategies.
- Modify `python-engine/src/alphapulse/app/trading/__init__.py`
  - Export Strategy Runtime services.
- Modify `python-engine/tests/unit/trading/test_public_imports.py`
  - Smoke-test new exports.
- Modify `task_plan.md`, `progress.md`, and `findings.md`
  - Record Strategy Runtime scope and verification.

## Task 1: Single-Symbol SMA Adapter

**Files:**

- Create: `python-engine/tests/unit/trading/test_strategy_runtime.py`
- Create: `python-engine/src/alphapulse/app/trading/strategy_runtime.py`

- [x] **Step 1: Write failing test**

Use existing `SMACrossStrategy(fast=2, slow=3)` against deterministic OHLC prices that produce one buy signal. Assert the adapter creates one typed `StrategyOrderIntent`, and `StrategyPaperRuntime` publishes the existing kernel event chain:

```text
SIGNAL -> ORDER_REQUEST -> AUDIT -> ORDER -> ORDER -> TRADE -> POSITION -> ACCOUNT
```

- [x] **Step 2: Run and verify red**

Run:

```powershell
python -m pytest tests/unit/trading/test_strategy_runtime.py -q --no-cov
```

Expected: fail because `alphapulse.app.trading.strategy_runtime` does not exist.

- [x] **Step 3: Implement minimal adapter/runtime**

Implement fixed-lot single-symbol signal adaptation and runtime submission through `PaperTradingLoop`.

- [x] **Step 4: Verify green**

Run:

```powershell
python -m pytest tests/unit/trading/test_strategy_runtime.py -q --no-cov
```

Expected: pass.

## Task 2: Portfolio Strategy Adapter

**Files:**

- Modify: `python-engine/tests/unit/trading/test_strategy_runtime.py`
- Modify: `python-engine/src/alphapulse/app/trading/strategy_runtime.py`

- [x] **Step 1: Write failing test**

Use existing `PortfolioSMACrossStrategy(fast=2, slow=3)` with two symbols that each produce one buy signal. Assert two intents produce two full paper trading chains and two recovered positions.

- [x] **Step 2: Run and verify red**

Run:

```powershell
python -m pytest tests/unit/trading/test_strategy_runtime.py -q --no-cov
```

Expected: fail until portfolio adaptation is implemented.

- [x] **Step 3: Implement portfolio adaptation**

Convert `Dict[str, DataFrame] -> Dict[str, signal DataFrame]` output into sorted `StrategyOrderIntent` values and preserve unique request ids per symbol/date.

- [x] **Step 4: Verify green**

Run:

```powershell
python -m pytest tests/unit/trading/test_strategy_runtime.py -q --no-cov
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

Export `LegacyStrategySignalAdapter`, `StrategyOrderIntent`, `StrategyPaperRuntime`, and `StrategyRuntimeResult`.

- [x] **Step 2: Update docs**

Record the adapter-first Strategy Runtime path and explicitly note that legacy backtest functions remain intact.

- [x] **Step 3: Run scoped quality gates**

Run from `python-engine`:

```powershell
python -m pytest tests/unit/trading -q --no-cov
python -m ruff check --no-cache src/alphapulse/domain/trading src/alphapulse/app/trading tests/unit/trading
python -m mypy src/alphapulse/domain/trading src/alphapulse/app/trading
python -m black --check src/alphapulse/domain/trading src/alphapulse/app/trading tests/unit/trading
```

Expected: all scoped gates pass.

## Self-Review

- Spec coverage: the plan covers SMA signal adaptation, portfolio signal adaptation, paper runtime submission, public exports, docs, and scoped verification.
- Placeholder scan: no deferred implementation placeholders are used.
- Type consistency: all new runtime services use existing Phase 1-3 domain/app trading models and avoid legacy trading dataclasses.
