# AlphaPulse Phase 2 Minimal Trading Loop Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Connect the Phase 1 trading-kernel skeleton into a deterministic paper-trading loop that turns a strategy signal into risk/audit, order, trade, position, and account events.

**Architecture:** Keep the trading core in `python-engine` and stay in-process for MVP. Add narrow app-layer services around the existing Phase 1 domain models: a risk pre-check stub, deterministic paper gateway, in-memory portfolio state, and a coordinator that publishes every step through `EventEngine`. AI, REST APIs, persistence, Java, and Vue remain out of Phase 2 scope.

**Tech Stack:** Python 3.11, Pydantic v2, pytest, Ruff, Black, MyPy.

---

## Scope

Included:

- Risk pre-check stub with deterministic allow/reject decisions.
- Audit event for every risk decision.
- Deterministic paper gateway fill model for market and limit orders.
- Order service / execution coordinator for `Signal -> OrderRequest -> RiskDecision -> PaperGateway`.
- In-memory portfolio/account updates after fills.
- End-to-end unit test that verifies event order and resulting portfolio state.

Excluded:

- Live brokerage gateways.
- Persistence, replay, outbox, or durable audit store.
- Java API, Python FastAPI endpoints, Vue screens, and Agent/MCP commands.
- Strategy runtime migration and full backtest integration.
- Partial fills, margin, shorting, and A-share T+1 settlement rules.

## File Structure

- Create `python-engine/src/alphapulse/app/trading/risk.py`
  - `RiskPreCheck`: deterministic MVP guardrails.
- Create `python-engine/src/alphapulse/app/trading/paper_gateway.py`
  - `PaperGateway`: deterministic next-bar matching and paper order/trade creation.
- Create `python-engine/src/alphapulse/app/trading/portfolio.py`
  - `InMemoryPortfolio`: account and position state update after trades.
- Create `python-engine/src/alphapulse/app/trading/order_service.py`
  - `PaperTradingLoop`: coordinator that emits signal, request, audit, order, trade, position, and account events.
- Modify `python-engine/src/alphapulse/domain/trading/enums.py`
  - Add `EventType.AUDIT`.
- Modify `python-engine/src/alphapulse/domain/trading/__init__.py`
  - Export the new event type through the existing enum export.
- Modify `python-engine/src/alphapulse/app/trading/__init__.py`
  - Export Phase 2 services.
- Create `python-engine/tests/unit/trading/test_minimal_trading_loop.py`
  - End-to-end allow and reject loop tests.
- Create `python-engine/tests/unit/trading/test_paper_gateway.py`
  - Deterministic fill model tests.

## Task 1: End-to-End Trading Loop Test

**Files:**

- Create: `python-engine/tests/unit/trading/test_minimal_trading_loop.py`

- [x] **Step 1: Write the failing tests**

Add tests that instantiate `EventEngine`, `RiskPreCheck`, `PaperGateway`, `InMemoryPortfolio`, and `PaperTradingLoop`. The allow-path test must publish events in this order:

```text
SIGNAL -> ORDER_REQUEST -> AUDIT -> ORDER -> ORDER -> TRADE -> POSITION -> ACCOUNT
```

The reject-path test must publish:

```text
SIGNAL -> ORDER_REQUEST -> AUDIT -> RISK_REJECT
```

- [x] **Step 2: Run and verify red**

Run from `python-engine`:

```powershell
python -m pytest tests/unit/trading/test_minimal_trading_loop.py -q --no-cov
```

Expected: fail because Phase 2 services are not implemented yet.

## Task 2: Deterministic Paper Gateway

**Files:**

- Create: `python-engine/tests/unit/trading/test_paper_gateway.py`
- Create: `python-engine/src/alphapulse/app/trading/paper_gateway.py`

- [x] **Step 1: Write focused gateway tests**

Cover market buy next-open fill, limit buy gap-below fill, limit sell gap-above fill, and an unfilled limit order that remains accepted with no trade.

- [x] **Step 2: Run and verify red**

Run:

```powershell
python -m pytest tests/unit/trading/test_paper_gateway.py -q --no-cov
```

Expected: fail because `PaperGateway` does not exist.

- [x] **Step 3: Implement minimal gateway**

`PaperGateway.submit_order(order_request, next_bar)` should create deterministic IDs, emit accepted and filled order snapshots through its return value, and disable partial fills.

- [x] **Step 4: Verify green**

Run:

```powershell
python -m pytest tests/unit/trading/test_paper_gateway.py -q --no-cov
```

Expected: pass.

## Task 3: Risk, Portfolio, And Coordinator

**Files:**

- Create: `python-engine/src/alphapulse/app/trading/risk.py`
- Create: `python-engine/src/alphapulse/app/trading/portfolio.py`
- Create: `python-engine/src/alphapulse/app/trading/order_service.py`
- Modify: `python-engine/src/alphapulse/domain/trading/enums.py`
- Modify: `python-engine/src/alphapulse/app/trading/__init__.py`

- [x] **Step 1: Implement `EventType.AUDIT`**

Add the event enum member used by risk audit events.

- [x] **Step 2: Implement `RiskPreCheck`**

Support symbol allowlist, max order quantity, available cash check for buys, and long-only sell check using portfolio positions. Return the existing `RiskDecision` model.

- [x] **Step 3: Implement `InMemoryPortfolio`**

Hold one `Account` plus symbol positions. Apply fills deterministically and recompute account equity from cash plus position market value.

- [x] **Step 4: Implement `PaperTradingLoop`**

Create `OrderRequest` from a `Signal`, publish all events through `EventEngine`, stop before gateway on rejection, and return a structured result for tests and future API layers.

- [x] **Step 5: Verify green**

Run:

```powershell
python -m pytest tests/unit/trading/test_minimal_trading_loop.py tests/unit/trading/test_paper_gateway.py -q --no-cov
```

Expected: pass.

## Task 4: Public Exports And Quality Gates

**Files:**

- Modify: `python-engine/src/alphapulse/app/trading/__init__.py`
- Modify: `python-engine/tests/unit/trading/test_public_imports.py`
- Modify: `task_plan.md`
- Modify: `progress.md`
- Modify: `findings.md`

- [x] **Step 1: Export services**

Export `InMemoryPortfolio`, `PaperGateway`, `PaperTradingLoop`, `RiskPreCheck`, and result models from `alphapulse.app.trading`.

- [x] **Step 2: Update public import smoke test**

Ensure Phase 2 services import cleanly from the public app package.

- [x] **Step 3: Run scoped quality gates**

Run from `python-engine`:

```powershell
python -m pytest tests/unit/trading -q --no-cov
python -m ruff check --no-cache src/alphapulse/domain/trading src/alphapulse/app/trading tests/unit/trading
python -m mypy src/alphapulse/domain/trading src/alphapulse/app/trading
python -m black --check src/alphapulse/domain/trading src/alphapulse/app/trading tests/unit/trading
```

Expected: all scoped gates pass. Full repository pytest is not a Phase 2 gate until the known existing non-trading failures are resolved.

## Self-Review

- Spec coverage: the plan covers risk pre-check, audit event, paper gateway deterministic fills, order service coordination, portfolio/account updates, and end-to-end test coverage.
- Placeholder scan: no `TBD`, `TODO`, or deferred implementation placeholder is used.
- Type consistency: all new app services consume Phase 1 domain models and `EventEngine`; no API, Java, Vue, persistence, or AI path is introduced.
