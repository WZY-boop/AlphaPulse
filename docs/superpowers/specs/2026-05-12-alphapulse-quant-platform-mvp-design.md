# AlphaPulse Quant Platform MVP Design

## Status

Approved direction, design draft for review.

## Goal

Evolve AlphaPulse from a distributed stock analysis and backtesting system into a paper-trading-first quantitative platform with a real trading kernel: event-driven runtime, gateway abstraction, formal risk control, auditable order flow, and a web workbench. AI and MCP features are included only as controlled consumers of these audited capabilities, not as part of the trading core.

## Strategic Position

AlphaPulse should follow a gradual trading kernel upgrade. It should borrow vn.py's event engine, gateway, risk, and backtesting ideas without becoming a vn.py-style desktop/Python framework. It should borrow QuantDinger's web workbench, self-hosted Docker experience, AI analysis, Agent Gateway, and MCP ideas without becoming a product shell over an uncontrolled core.

The core product promise for MVP is:

> Research a strategy, backtest it, run it in paper mode, see orders/trades/positions/accounts update through the same event model, and audit every risk and agent action.

## Non-Negotiable Principles

1. Trading kernel before AI features.
   Event engine, order model, trade model, position model, account model, risk engine, paper gateway, and strategy runtime consistency have priority over AI analysis and agent convenience.

2. AI stays outside the trading core.
   AI can read data, summarize results, propose strategy drafts, and call backtest tools through scoped APIs. AI must not bypass risk control, order state transitions, permission checks, or audit logs.

3. Risk and audit are first-version architecture, not later hardening.
   Even paper-only MVP must emit `RISK_REJECT` events, enforce scoped Agent Tokens, classify capabilities by risk, and persist audit records.

4. Paper-only by default.
   MVP excludes real brokerage execution. Live trading can only be added later behind explicit gateway implementation, allowlists, notional caps, kill switches, approval flows, and stronger operational controls.

5. Reuse existing AlphaPulse assets.
   Keep Spring Cloud Gateway, Java business backend, Python FastAPI quant engine, Vue workbench, Docker Compose, observability, and test structure. Add focused domain modules rather than broad rewrites.

## Current System Fit

AlphaPulse already has:

- `api-gateway`: unified ingress with JWT, request logging, rate limiting, Consul/load balancing, and observability hooks.
- `java-backend`: users, accounts, strategies, JWT security, MySQL/JPA, Redis, Feign client, Resilience4j, Consul, tracing, and metrics.
- `python-engine`: FastAPI, Pandas/NumPy, AkShare, DuckDB/Parquet, Redis, Pydantic, observability, pytest, Ruff, Black, MyPy, and a Ports & Adapters structure.
- `vue-frontend`: Vue 3, Vite, Element Plus, ECharts, Pinia, router, and existing stock/backtest/strategy pages.
- `docker`: Docker Compose and operational tooling for services, monitoring, tracing, backup, and logs.

The missing center is not infrastructure. It is a trading-domain runtime that can unify backtest, paper execution, risk, audit, and later live gateways.

## Target Architecture

```mermaid
flowchart TB
    UI["Vue Web Workbench"]
    MCP["MCP Server / AI Clients"]
    GW["Spring Cloud API Gateway"]
    JAVA["Java Business Backend"]
    PY["Python Quant Engine"]
    EVENT["Event Engine"]
    RISK["Risk Engine"]
    GATEWAYS["Gateway Layer"]
    PAPER["Paper Gateway"]
    DATA["Market Data Gateway"]
    BACKTEST["Backtest Runtime"]
    STORE["DuckDB/Parquet + MySQL + Redis"]
    AUDIT["Audit Log"]

    UI --> GW
    MCP --> GW
    GW --> JAVA
    GW --> PY
    JAVA --> PY
    JAVA --> AUDIT
    PY --> EVENT
    EVENT --> BACKTEST
    EVENT --> AUDIT
    PY --> RISK
    RISK --> GATEWAYS
    GATEWAYS --> PAPER
    GATEWAYS --> DATA
    PY --> BACKTEST
    BACKTEST --> EVENT
    PAPER --> EVENT
    DATA --> EVENT
    PY --> STORE
    JAVA --> STORE
    PY --> AUDIT
```

The diagram separates command flow from event broadcast flow:

- Command flow: browser or agent request -> gateway -> Java/Python API -> strategy or user action -> `ORDER_REQUEST` -> risk engine -> gateway -> order/trade/account events.
- Event broadcast flow: market data, order updates, trades, positions, account snapshots, risk rejects, audit events, and backtest progress are published to the event engine and consumed by subscribers.
- Only `ORDER_REQUEST` enters the risk-to-gateway command path. Market data, trades, account updates, and backtest progress do not pass through risk before publication.

## Python Quant Engine Responsibilities

The Python engine owns the trading kernel.

### Event Engine

Add a small in-process event engine first, inspired by vn.py's queue and type-dispatch model. Do not introduce Kafka, RabbitMQ, or Redis Streams in MVP.

Core event types:

- `TIMER`
- `MARKET_DATA`
- `SIGNAL`
- `ORDER_REQUEST`
- `ORDER`
- `TRADE`
- `POSITION`
- `ACCOUNT`
- `RISK_REJECT`
- `BACKTEST_STARTED`
- `BACKTEST_PROGRESS`
- `BACKTEST_COMPLETED`
- `BACKTEST_FAILED`
- `AGENT_ACTION`

Each event has a type, timestamp, correlation id, source, and typed payload. Correlation id is required for tracing a strategy decision through signal, risk, order, trade, position, account, and audit.

Each event also carries an execution context envelope:

- `user_id`: human owner of the action or run.
- `account_id`: paper account or future live account boundary.
- `strategy_id`: strategy definition involved in the action, if any.
- `run_id`: paper runtime session id, if any.
- `job_id`: backtest or asynchronous job id, if any.
- `agent_token_id`: agent token id when action originates from Agent/MCP.
- `permission_scope`: resolved capability class such as `R`, `W`, or `B`.
- `idempotency_key`: required for mutating API/Agent commands.
- `request_id`: ingress request id propagated from the API gateway.

The event engine should reject or mark invalid any command event that lacks required context for its action class. This keeps risk limits, audit trails, replay, and Agent permission tracking tied to evidence rather than best-effort logs.

### Domain Models

Add explicit trading-domain models:

- Instrument: symbol, exchange, asset class, tick size, lot size, trading calendar.
- Tick and Bar: market data payloads.
- Signal: strategy intent before order creation.
- OrderRequest: desired order before risk.
- Order: lifecycle state after accepted by gateway.
- Trade: fill event.
- Position: symbol-level holding.
- Account: cash, frozen cash, equity, realized/unrealized PnL.
- RiskDecision: allow/reject with rule id and reason.

Order states for MVP:

- `CREATED`
- `RISK_CHECKING`
- `RISK_REJECTED`
- `SUBMITTING`
- `ACCEPTED`
- `PARTIALLY_FILLED`
- `FILLED`
- `CANCEL_REQUESTED`
- `CANCELLED`
- `REJECTED`

### Gateway Layer

Define gateway contracts, but implement only paper/data gateways in MVP.

Gateway methods:

- connect
- close
- subscribe
- query_history
- query_account
- query_position
- send_order
- cancel_order

Gateway callbacks publish events:

- on_market_data
- on_order
- on_trade
- on_position
- on_account
- on_log

MVP gateways:

- `AkShareDataGateway`: history and market data access through current data stack.
- `PaperGateway`: simulates order acceptance, fill, position, account, and PnL.

### Paper Matching Model

Paper Gateway must be deterministic in MVP so tests can prove consistency between backtest replay and paper runtime.

MVP matching rules:

- Input granularity: daily or intraday `Bar` data, using the same bar sequence as backtest.
- Market order fill price: next bar open price adjusted by configured slippage.
- Limit buy fill: fill on next bar if bar low is less than or equal to limit price; execution price is the lower of limit price and next bar open when open gaps below the limit.
- Limit sell fill: fill on next bar if bar high is greater than or equal to limit price; execution price is the higher of limit price and next bar open when open gaps above the limit.
- Slippage: reuse the existing cost/slippage configuration shape; default is deterministic percentage slippage, not random slippage.
- Fees and taxes: reuse current commission, transfer fee, and sell-side stamp tax model.
- Partial fills: disabled in MVP. Orders are either fully filled or left active/cancelled.
- Cancellation: a cancel request before the next matching step cancels an active unfilled order; a cancel after fill is rejected with an audit record.
- Position model: long-only for A-share MVP, no shorting, no margin, no T+0 behavior unless explicitly modeled later.
- Time ordering: for each bar, process queued cancels, then risk-accepted orders eligible for that bar, then trade/position/account events, then strategy callbacks for the next decision cycle.

These rules are intentionally simple. They are a contract for tests and can later be extended with tick replay, partial fills, order book simulation, and market-specific settlement rules.

Explicitly excluded from MVP:

- Real securities broker gateway.
- Crypto exchange gateway.
- Low-latency websocket execution gateway.

### Risk Engine

Risk engine is a required order path. No order goes to a gateway without risk evaluation, even in paper mode.

MVP rules:

- Instrument allowlist.
- Trading calendar/session check.
- Single-order max quantity.
- Single-order max notional.
- Daily order count limit.
- Daily cancel count limit.
- Active order count limit.
- Duplicate order throttling.
- Available cash check.
- Long-only constraint for A-share MVP.

Risk output:

- Allowed: forward order to gateway and emit audit record.
- Rejected: emit `RISK_REJECT`, persist audit record, and return structured reason to UI/API/Agent.

### Strategy Runtime

Backtest and paper runtime should use the same strategy interface.

MVP strategy lifecycle:

- `on_init(context)`
- `on_bar(context, bar)`
- `on_signal(context, signal)` only if needed by composed strategies
- `on_order(context, order)`
- `on_trade(context, trade)`
- `on_stop(context)`

The current SMA and portfolio backtest logic should become compatibility examples under the unified interface rather than a separate permanent path.

## Java Backend Responsibilities

Java stays as business control plane.

It owns:

- User identity and roles.
- Strategy metadata and ownership.
- Account records at business level.
- Agent Token lifecycle.
- Permission classes.
- Audit query APIs.
- Task metadata and orchestration records.
- Calls into Python engine through typed DTOs.

It should not own:

- Market event processing.
- Fill simulation.
- Strategy runtime execution.
- Quant risk rule calculations.

### Service Boundary And Python Access

Gateway-to-Python direct access is allowed only for safe read or compute endpoints where Java business authorization is not the source of truth.

Allowed direct `GW -> PY` classes in MVP:

- Market data read endpoints after gateway authentication.
- Indicator computation endpoints that do not mutate strategy, account, order, or audit state.
- Backtest job status or progress reads when the job id is already authorized through propagated context.

Java-mediated `GW -> JAVA -> PY` is required for:

- Creating, updating, or deleting strategies.
- Starting backtest jobs.
- Starting or stopping paper strategy runs.
- Creating paper orders from user actions.
- Issuing, revoking, or listing Agent Tokens.
- Reading or writing audit records.
- Any endpoint involving `account_id`, `strategy_id`, `agent_token_id`, permission scopes, or mutating state.

Python must not trust network placement alone. Mutating Python endpoints require a signed or internally verifiable context propagated by Java or the gateway, including `user_id`, `account_id`, request id, permission scope, and idempotency key. If that context is absent or invalid, Python returns a structured authorization error and emits no trading event.

## Persistence Authority

MVP needs a single canonical writer for trading state.

Canonical writer:

- Python quant engine is the canonical writer for paper runtime event facts: `ORDER`, `TRADE`, `POSITION`, `ACCOUNT`, `RISK_REJECT`, and backtest runtime events.
- Java backend is the canonical writer for users, roles, strategy metadata, Agent Tokens, permission configuration, and user-facing audit query metadata.

Read model:

- Java may read paper trading and backtest summaries for UI composition, but it should not mutate Python-owned trading facts.
- Vue reads through gateway-backed APIs and does not infer state from local UI transitions.

Audit model:

- Every canonical trading write produces an audit event with the same context envelope as the domain event.
- Audit records are append-only. Corrections are new events, not in-place rewrites.

Failure and replay:

- Python writes event facts and audit records in the same transactional unit when using the same store. If storage is split, use an outbox-style table or durable event log so audit and domain facts can be reconciled.
- Java-originated commands use idempotency keys. Retrying a command must return the original result or a clear duplicate status.
- Rebuilding read models should be possible from persisted domain events plus strategy/account metadata.

## API Gateway Responsibilities

The Spring Cloud Gateway remains the public entry point.

It owns:

- JWT validation for browser users.
- Agent Token validation route delegation or filter integration.
- Request logging and correlation id propagation.
- Rate limiting.
- Routing to Java backend and Python engine.
- Basic ingress safety.

It should not implement trading risk rules. Risk belongs in the Python quant runtime so backtest, paper, and future live execution share the same behavior.

## Agent Gateway And MCP

Agent/MCP is a controlled product surface over existing services. It must never be a second implementation of trading behavior.

### Capability Classes

- `R`: read market data, strategies, backtest results, risk/audit logs.
- `W`: create or update strategy drafts and experiment configs.
- `B`: run backtests and simulations.
- `N`: notifications and low-risk preferences.
- `C`: credentials and secrets. Denied in MVP.
- `T`: trading/capital actions. Not exposed to Agent/MCP in MVP.

MVP default token profile:

- Allowed: `R`, `B`.
- Optional with user confirmation: limited `W`.
- Denied: `C`.
- Denied: `T`.

Paper order entry in MVP is a browser user workflow only. Agent/MCP cannot place paper orders in MVP. Any future Agent paper-trading capability requires a separate design review covering scope, approvals, kill switch behavior, rate limits, notional limits, and audit evidence.

Required controls:

- Tokens are scoped, expiring, hashed at rest, and shown once.
- Every agent request writes an audit record.
- Mutating calls require idempotency keys.
- Backtests are asynchronous jobs with status and progress.
- MCP server is a thin wrapper over `/api/agent/v1`, not a separate backend.
- Sensitive actions require approval in clients that support approval flows.

## Web Workbench MVP

The UI should feel like an operational quant workbench: dense, scannable, restrained, and designed for repeated use.

MVP navigation:

- Dashboard: system health, latest jobs, paper account summary, risk rejects.
- Market Data: symbol selector, K-line chart, data freshness, refresh status.
- Strategy Lab: strategy list, parameter editor, strategy draft detail.
- Backtest Center: run backtest, progress, metrics, equity curve, trades.
- Paper Trading: orders, trades, positions, account, event timeline.
- Risk & Audit: risk rules, rejects, agent actions, user actions.
- Agent Tokens: issue/revoke tokens, scopes, rate limits, audit view.

UI rules:

- Prioritize tables, charts, filters, tabs, split panes, and status chips.
- Avoid landing-page hero treatment.
- Include loading, empty, error, disabled, and permission-denied states.
- Financial numbers use tabular figures and clear units.
- Risk rejects must be visible, not hidden in logs.

## MVP Scope

### Must Have

1. Event engine and event schema.
2. Trading domain models and order state machine.
3. Paper Gateway.
4. Market Data Gateway using current AkShare/DuckDB/Parquet path.
5. Risk Engine with MVP rules.
6. Unified strategy interface for backtest and paper runtime.
7. Backtest job events and persisted results.
8. Paper account, order, trade, position, and account views.
9. Agent Token model with scoped permissions.
10. Audit logs for user, risk, and agent actions.
11. Minimal MCP wrapper for read and backtest tools.
12. Web workbench screens for the full paper-trading loop.
13. Docker Compose continues to start the full MVP stack.
14. Deterministic Paper Gateway matching rules documented above and covered by tests.
15. Canonical persistence writer boundaries for Python-owned trading facts and Java-owned business/security metadata.

### Should Have

1. Strategy draft generation and explanation through AI.
2. Backtest result summarization through AI.
3. Configurable risk profiles per paper account.
4. CSV export for trades and backtest metrics.
5. SSE or websocket progress updates for long backtests.

### Out Of Scope

1. Live brokerage execution.
2. Real exchange keys or credential write APIs.
3. Fully autonomous trading by AI.
4. Multi-tenant billing, memberships, credits, or payments.
5. High-frequency execution.
6. Distributed event bus.
7. Mobile app.
8. Full strategy marketplace.

## Testing Strategy

Implementation should be test-driven.

Required test groups:

- Event engine: handler registration, dispatch order, timer event, general handler, shutdown.
- Order state machine: valid transitions and invalid transition rejection.
- Risk engine: every MVP rule has allowed and rejected cases.
- Paper Gateway: order acceptance, fill, cancel, position update, account update.
- Strategy runtime: same strategy produces consistent signals in backtest and paper replay.
- API contracts: Java/Python DTO validation and error envelopes.
- Agent Gateway: scope enforcement, token expiry, idempotency, audit creation, and denial of all `T` capability calls in MVP.
- Persistence authority: Python cannot lose audit evidence for accepted/rejected paper order commands, and retries with the same idempotency key do not duplicate state.
- UI: Playwright checks for backtest run, paper order flow, risk reject display, token issuance, and mobile layout.

Debugging rule:

- For any failure, reproduce and identify root cause before fixing.
- Add diagnostic logs at boundaries only when they answer a concrete hypothesis.

## Rollout Plan

### Phase 1: Kernel Skeleton

Add event engine, event schema, domain models, and order state machine. No UI dependency.

### Phase 2: Risk And Paper Gateway

Implement risk engine, Paper Gateway, account/position/order/trade simulation, and audit events.

### Phase 3: Unified Strategy Runtime

Adapt existing SMA and portfolio strategies to the shared strategy interface. Keep current APIs working through adapters where practical.

### Phase 4: API And Workbench

Expose backtest/paper/risk/audit endpoints and build the web workbench screens around the full paper loop.

### Phase 5: Agent Gateway And MCP

Add scoped Agent Tokens, `/api/agent/v1`, audit, idempotency, async jobs, and read/backtest MCP tools. Do not expose Agent/MCP trading capability in MVP.

### Phase 6: AI Analysis

Add AI summary and strategy-draft assistance on top of backtest and market data APIs. Keep it non-authoritative and outside order execution.

## Success Criteria

MVP is successful when a user can:

1. Select market data for an A-share symbol.
2. Configure a strategy.
3. Run a backtest and inspect metrics, equity, and trades.
4. Run the same strategy in paper mode.
5. See order, trade, position, account, event, and risk/audit records.
6. Trigger and understand at least one risk rejection.
7. Issue a read/backtest Agent Token.
8. Use an MCP/Agent client to read data and run a backtest.
9. Confirm that the agent cannot bypass permissions, audit, or the MVP denial of trading capability.

## Key Risks

- Scope creep into Agent/MCP trading or real live trading too early.
- AI features pulling attention away from the kernel.
- Duplicating strategy behavior between backtest and paper runtime.
- Treating risk as UI validation instead of kernel enforcement.
- Adding distributed event infrastructure before a single-process kernel is proven.
- Frontend becoming decorative instead of operational.

## Open Decisions For Implementation Planning

1. Exact file/module split inside `python-engine` for runtime, events, gateways, and risk.
2. Whether Agent Token validation lives entirely in Java or partly in the gateway filter.
3. Whether Python-owned paper trading facts are stored in MySQL tables, a Python-managed SQLite/DuckDB-backed event store, or a hybrid outbox-backed approach.
4. Whether backtest progress should use SSE first or simple polling for the first implementation slice.

Recommendation for planning: resolve storage mechanism and module split in the implementation plan, but preserve the canonical writer and replay principles from this design.

## References

- AlphaPulse local project structure and manifests: `python-engine/pyproject.toml`, `java-backend/pom.xml`, `api-gateway/pom.xml`, `vue-frontend/package.json`, and existing docs.
- vn.py / VeighNa: event engine, gateway abstraction, risk manager, and CTA backtester project docs.
- QuantDinger: product README, Docker Compose deployment, Vue frontend README, and AI/Agent integration design.
- OpenAI official docs: Remote MCP tools and Agents SDK guidance for scoped tools, approvals, tracing, and controlled agent orchestration.
