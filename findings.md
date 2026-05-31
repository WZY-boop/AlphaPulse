# AlphaPulse Quant Platform Findings

## Current Project Snapshot
- Root modules observed: `java-backend`, `api-gateway`, `python-engine`, `vue-frontend`, `docker`, `docs`, `scripts`, `tests`.
- Current project appears to already target a distributed stock quantitative analysis system with Java services, Python quant engine, Vue frontend, Docker deployment, observability, and tests.
- Existing docs include architecture, API, deployment, Docker deployment, testing, load testing, data partitioning, backup, CI/CD, robustness, and code review notes.
- Current folder is not a Git repository, so local git history/status is unavailable from this workspace.
- Historical note: the workspace now has local git history and Phase 2 is committed on `main`; the earlier no-git finding reflects the initial planning session state.
- Python engine dependencies and structure confirm FastAPI, Pandas, NumPy, AkShare, DuckDB, Parquet, Redis, Pydantic, observability, pytest, Ruff, Black, MyPy, and Ports & Adapters modules.
- Java backend already includes Spring Boot, JPA, Redis, JWT, OpenFeign, Consul discovery, load balancer, Resilience4j, Micrometer/Prometheus, tracing, Bucket4j, SpotBugs, Checkstyle, and JaCoCo.
- API gateway already exists with Spring Cloud Gateway, JWT filter, request logging, Redis/Bucket4j rate limiting, Consul, load balancing, and Prometheus/tracing dependencies.
- Frontend is still relatively small compared with QuantDinger: Vue pages include Home, Login, StockDetail, Strategy, Backtest, and reusable KLine/Equity/StockSelector components.

## Requested Reference Direction
- Architecture inspiration: vn.py event engine, Gateway abstraction, risk control, backtesting module.
- Product inspiration: QuantDinger-style web workspace, AI analysis, Docker deployment, Agent/MCP experience.
- Current phase: architecture breakdown and MVP scope only; no code implementation.

## External Reference Findings
- vn.py/VeighNa positions itself as an open-source Python quant trading framework with event engine, gateways, strategy apps, backtesting, paper account, risk manager, web trader, data manager/recorder, RPC, and database/datafeed adapters.
- vn.py event engine pattern: `Event(type, data)`, internal queue, type-specific handlers, general handlers, and timer events. For AlphaPulse, this suggests a small internal event bus for market data, signals, orders, trades, risk decisions, and job progress.
- vn.py gateway pattern: `BaseGateway` defines non-blocking methods such as connect, close, subscribe, send_order, cancel_order, query_account, query_position, query_history, with callbacks that push tick/order/trade/position/account/contract/log events into the event engine.
- vn.py risk manager reference: pre-trade risk checks such as active order count, daily order/cancel limits, duplicate order detection, single-order size, and order validity. AlphaPulse MVP should implement these as paper-trading guardrails before live trading.
- vn.py CTA backtester reference: GUI-based workflow for data download, historical backtest, and parameter optimization. AlphaPulse should bring this idea into a web workbench instead of a desktop GUI.
- QuantDinger reference: self-hosted AI quant OS with Docker Compose, Vue web workspace, AI market research, Python indicator/strategy authoring, server-side backtests, live/paper execution, Agent Gateway, MCP wrapper, audit logs, and paper-only defaults.
- QuantDinger Agent Gateway reference: classify capabilities by risk class R/W/B/N/C/T, require scoped agent tokens, audit every call, default trading tokens to paper-only, require server opt-in and allowlists for live trading, and expose MCP as a thin wrapper over stable REST APIs.
- QuantDinger Docker reference: one deployable stack with DB, Redis, backend, frontend, health checks, env-driven secrets, and refusal to boot on insecure default secret. AlphaPulse already has richer multi-service Docker, so the useful idea is first-run safety and productized setup.
- OpenAI official docs reference: the Responses API can use remote MCP servers as tools, and remote MCP tool calls can be auto-allowed or require developer approval. Official safety guidance recommends approval for sensitive actions, trusted MCP servers, and logging/reviewing data shared with MCP servers.
- OpenAI Agents SDK reference: use the SDK path when the application owns orchestration, tool execution, approvals, and state. Built-in tracing records LLM generations, tool calls, handoffs, guardrails, and custom events.
- Context7 was requested but unavailable in this session because the tool returned an invalid API key. No Context7-derived claims are used.

## Architecture Implication For AlphaPulse
- The repo already has platform scaffolding; the next major value is a domain runtime layer inside `python-engine`, not another broad infrastructure rewrite.
- Keep Java as identity/business/orchestration and API gateway as unified ingress. Put quant runtime primitives in Python where strategy/backtest/data already live.
- Make browser workspace the product shell: research, data, strategy, backtest, paper trade, risk, agent tokens, and audit.
- Treat AI/Agent/MCP as controlled consumers of the same service surface, not as a separate trading path.
- Phase 1 implementation planning should create new focused Python packages instead of modifying existing backtest files: `alphapulse.domain.trading` for domain contracts and `alphapulse.app.trading` for the in-process event engine.
- Existing `python-engine` pytest configuration enforces whole-package coverage by default, so TDD red-green steps should use `--no-cov` for focused tests and reserve full coverage verification for the final quality gate.
- Phase 1 trading kernel contracts now live under `alphapulse.domain.trading` and `alphapulse.app.trading`; they are not wired into existing backtest, broker, API, Java, or Vue paths.
- The full Python engine test suite currently has unrelated failures outside Phase 1: FastAPI/Starlette `TestClient` is incompatible with the installed `httpx`, one storage test's monkeypatched DuckDB connection lacks `close()`, one strategy test creates arrays of different lengths, and repository-wide coverage is below the configured 80% threshold.
- For Phase 2, keep implementation in `alphapulse.app.trading` and consume the existing `alphapulse.domain.trading` models instead of modifying legacy backtest, API, Java, or Vue modules.
- Phase 2 should add a first-class `AUDIT` event for risk decisions because the current Phase 1 event enum has `RISK_REJECT` but no generic audit event.
- Existing legacy `CostConfig` defaults are commission `0.0003`, stamp tax `0.001`, transfer fee `0.00002`, and slippage `0.001`. Phase 2 mirrors these defaults in Decimal constants to avoid pulling the legacy float/Pydantic module into the scoped MyPy gate.
- Phase 2 maps transfer fee into the `Trade.commission` field and sell-side stamp tax into `Trade.tax` because the Phase 1 `Trade` model intentionally has only `commission` and `tax` fee fields.
- Existing broker/backtest abstractions remain legacy-shaped (`float`, dicts, Pandas timestamps, strategy signals as integers), so the Phase 2 closed loop is a new app-layer adapter around Phase 1 trading-domain models rather than a modification of those legacy paths.
- Paper buy risk must check estimated cash required after deterministic slippage, commission, and transfer fee, not only raw notional. Otherwise default fees can produce a negative paper cash balance after risk approval.
- Limit-order slippage must not execute through the limit price. The paper gateway clamps buy prices to at most the limit and sell prices to at least the limit after applying deterministic slippage.
- Paper gateway matching requires `order_request.symbol == next_bar.symbol`; otherwise a valid-looking trade could corrupt the wrong portfolio position.
- If `PaperTradingLoop` generates a fallback request id, it must propagate that id into the `ExecutionContext` used by the command event, not only into `OrderRequest.request_id`, because `EventEngine` validates command context before publishing.
- Phase 3 intentionally uses local append-only JSONL before SQLite/DuckDB so the trading kernel gains durable evidence and replay without migrations, query indexes, or a new transactional dependency.
- `JsonlEventStore` works as an `EventEngine` general handler, so Phase 3 persistence follows the existing event stream and does not change domain models or gateway execution rules.
- JSONL readback restores known typed payload models such as `OrderRequest`, `Trade`, `Position`, and `Account`; unknown audit metadata remains raw JSON-compatible data.
- Portfolio recovery currently rebuilds from unique `TRADE` events and a known initial account. `POSITION` and `ACCOUNT` events remain audit/read-model evidence rather than the source of replay truth.
- Recovered `ORDER_REQUEST` events define the first idempotency boundary: seed `PaperTradingLoop` with persisted request ids to reject duplicate retries before a second command event is published.
- CodeGraph is useful for the Strategy Runtime phase because it identifies the small legacy surface that matters: `SMACrossStrategy.generate_signals`, `PortfolioSMACrossStrategy.generate_signals`, and their callers. The adapter can therefore avoid rewriting legacy backtest engines.
- Unified Strategy Runtime should treat legacy strategies as signal producers only. Order creation, risk checks, audit events, paper matching, and portfolio/account mutation stay in `alphapulse.app.trading`.
- The first Strategy Runtime slice uses fixed-lot sizing. This proves the shared kernel path without prematurely migrating portfolio allocation, stop-loss/take-profit, or equity-curve parity.
- Legacy backtest functions remain compatibility paths. Future work can make them consume Strategy Runtime events or expose a separate read model, but this phase should not entangle old float/dataclass backtest trades with new Decimal/Pydantic trading facts.
- Strategy Runtime Read Model should be built from canonical events, not from `PaperTradingResult` internals. This keeps in-memory runtime and JSONL replay aligned.
- `KernelBacktestResult` currently exposes timelines and final state but does not calculate legacy metrics. Metric calculation should be a later read-side layer over `equity_curve` and `trades`.
- Final positions should be derived from the latest `POSITION` event per symbol, while final account should be the latest `ACCOUNT` event. This keeps replay deterministic without re-running risk or gateway logic.
- The safest next phase is a summary metrics/read-side analytics layer on top of `KernelBacktestResult`: total return, max drawdown, trade count, win rate, average win/loss, turnover, and an extensible hook for Sharpe-like metrics once the benchmark/frequency contract is explicit.
- Phase 4 metrics should remain read-side only. `KernelBacktestMetricsBuilder` consumes `KernelBacktestResult` and does not subscribe to events, replay logs, risk decisions, or gateway state directly.
- Closed-trade metrics are intentionally long-only FIFO by symbol because the current trading domain does not model short positions. Unmatched sell quantity is ignored for PnL because the paper kernel should not produce short sales.
- MyPy treats Pydantic `computed_field` values such as `Trade.turnover` as callable-like in this project, so metrics code computes turnover directly from `trade.price * trade.quantity`.

## Open Questions
- Whether MVP should support simulated trading only first, or also include a live brokerage gateway behind strict paper/live separation.
- Whether initial market should stay A-share focused through AkShare-style data, or define a broker-neutral gateway from day one.
- Whether the first AI experience should use only user-provided OpenAI-compatible keys, or ship a provider abstraction with OpenAI as the first configured provider.
- Whether to add a lightweight event bus in-process first or introduce a broker such as Redis Streams later. Recommendation: in-process first for MVP; evolve only when real multi-process runtime demands it.
