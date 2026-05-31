# AlphaPulse Phase 3 JSONL Audit Recovery Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a local append-only JSONL event log and replay path so the Phase 2 paper trading loop can persist audit evidence and recover portfolio state.

**Architecture:** Keep persistence at the Python app boundary. `JsonlEventStore` is a general `EventEngine` subscriber that durably appends every trading `Event` as one JSON line, and `PortfolioRecovery` replays persisted `TRADE` events into `InMemoryPortfolio` from a known starting account. `PaperTradingLoop` rejects duplicate request ids so retries cannot create duplicate paper orders while a recovered runtime is seeded from persisted command events.

**Tech Stack:** Python 3.11, Pydantic v2, stdlib JSON/Path/fsync, pytest, Ruff, Black, MyPy.

---

## Scope

Included:

- Append-only local JSONL event store with parent-directory creation, flush, and fsync.
- Event readback that restores `Event`, `ExecutionContext`, and known typed payload models.
- Portfolio recovery from persisted events using existing `InMemoryPortfolio.apply_trade`.
- Duplicate `request_id` rejection in `PaperTradingLoop`, with optional seed ids from recovered logs.
- Unit tests for durable append/read, full loop persistence, replay correctness, and duplicate request handling.
- Public exports and planning doc updates.

Excluded:

- SQLite, DuckDB, migrations, query indexes, or REST APIs.
- Multi-process locking, distributed event buses, outbox tables, or Java/Vue integration.
- Replaying strategy logic, risk decisions, or gateway matching from scratch.
- Real broker persistence or live trading support.

## File Structure

- Create `python-engine/src/alphapulse/app/trading/event_store.py`
  - `JsonlEventStore`: append-only writer and reader for persisted events.
  - `decode_event_payload`: reconstructs known Pydantic payload models from raw JSON.
- Create `python-engine/src/alphapulse/app/trading/recovery.py`
  - `PortfolioRecovery`: rebuilds an `InMemoryPortfolio` from persisted trade events.
  - `recover_processed_request_ids`: extracts durable command request ids for idempotent runtime seeding.
- Modify `python-engine/src/alphapulse/app/trading/order_service.py`
  - Add duplicate request-id guard and optional seed set.
- Modify `python-engine/src/alphapulse/app/trading/__init__.py`
  - Export Phase 3 persistence and recovery services.
- Create `python-engine/tests/unit/trading/test_jsonl_event_store.py`
  - Durable append/read and typed payload restoration tests.
- Create `python-engine/tests/unit/trading/test_portfolio_recovery.py`
  - Loop persistence, recovery, and duplicate request-id tests.
- Modify `python-engine/tests/unit/trading/test_public_imports.py`
  - Smoke-test new public exports.
- Modify `task_plan.md`, `progress.md`, and `findings.md`
  - Record Phase 3 scope and verification.

## Task 1: JSONL Event Store

**Files:**

- Create: `python-engine/tests/unit/trading/test_jsonl_event_store.py`
- Create: `python-engine/src/alphapulse/app/trading/event_store.py`

- [x] **Step 1: Write failing tests**

Cover:

- appending an `EventType.TRADE` event creates exactly one JSONL line;
- reading events restores the event type, timestamp, context, and `Trade` payload as a typed model;
- malformed JSONL raises a line-numbered `ValueError`.

- [x] **Step 2: Run and verify red**

Run:

```powershell
python -m pytest tests/unit/trading/test_jsonl_event_store.py -q --no-cov
```

Expected: fail because `alphapulse.app.trading.event_store` does not exist.

- [x] **Step 3: Implement minimal store**

Implement `JsonlEventStore.append(event)` with `event.model_dump(mode="json")`, one line per event, UTF-8, `flush()`, and `os.fsync()`. Implement `read_events()` as a generator that validates each line into `Event` and decodes known payload keys.

- [x] **Step 4: Verify green**

Run:

```powershell
python -m pytest tests/unit/trading/test_jsonl_event_store.py -q --no-cov
```

Expected: pass.

## Task 2: Portfolio Recovery

**Files:**

- Create: `python-engine/tests/unit/trading/test_portfolio_recovery.py`
- Create: `python-engine/src/alphapulse/app/trading/recovery.py`
- Modify: `python-engine/src/alphapulse/app/trading/order_service.py`

- [x] **Step 1: Write failing tests**

Cover:

- registering `JsonlEventStore.append` as a general event handler persists the Phase 2 loop's eight allow-path events;
- `PortfolioRecovery(initial_account).recover(events)` rebuilds account cash, equity, and position quantity from the persisted trade;
- `recover_processed_request_ids(events)` returns the durable order request id;
- a `PaperTradingLoop` seeded with that request id raises a clear duplicate request error before publishing a second command.

- [x] **Step 2: Run and verify red**

Run:

```powershell
python -m pytest tests/unit/trading/test_portfolio_recovery.py -q --no-cov
```

Expected: fail because recovery and duplicate request-id handling do not exist.

- [x] **Step 3: Implement recovery and idempotency**

Implement `PortfolioRecovery` by applying unique `Trade.trade_id` values in event order. Implement `recover_processed_request_ids` from `ORDER_REQUEST` payloads and contexts. Add `DuplicateOrderRequestError` plus `processed_request_ids` support to `PaperTradingLoop`.

- [x] **Step 4: Verify green**

Run:

```powershell
python -m pytest tests/unit/trading/test_portfolio_recovery.py -q --no-cov
```

Expected: pass.

## Task 3: Public Exports And Scoped Gates

**Files:**

- Modify: `python-engine/src/alphapulse/app/trading/__init__.py`
- Modify: `python-engine/tests/unit/trading/test_public_imports.py`
- Modify: `task_plan.md`
- Modify: `progress.md`
- Modify: `findings.md`

- [x] **Step 1: Export services**

Export `JsonlEventStore`, `PortfolioRecovery`, `DuplicateOrderRequestError`, and `recover_processed_request_ids`.

- [x] **Step 2: Update docs**

Record that Phase 3 chooses local append-only JSONL for MVP persistence and that scoped gates remain the acceptance bar while unrelated full-suite failures are tracked separately.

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

- Spec coverage: the plan covers durable append, typed readback, portfolio replay, request-id idempotency, public exports, and scoped verification.
- Placeholder scan: no deferred implementation placeholders are used.
- Type consistency: all new app services consume Phase 1/2 trading domain models and stay inside `alphapulse.app.trading`.
