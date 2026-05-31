# AlphaPulse Quant Platform Architecture Planning

## Goal
Design an optimized quantitative trading platform direction for the current AlphaPulse project, borrowing architecture ideas from vn.py and product ideas from QuantDinger, without writing implementation code in this phase.

## Status
- [x] Confirm requested skills and planning constraints
- [x] Inspect current project root and high-level module layout
- [x] Review existing docs and service boundaries
- [x] Gather external reference facts from GitHub, Context7, and official OpenAI docs
- [x] Define target architecture decomposition
- [x] Define MVP scope and non-goals
- [x] Produce concise user-facing architecture/MVP recommendation
- [x] Write formal design spec for user review
- [x] Write Phase 1 implementation plan for the Python trading kernel skeleton
- [x] Implement Phase 1 Task 1: event context and event envelope
- [x] Implement Phase 1 Task 2: trading domain models
- [x] Implement Phase 1 Task 3: order state machine
- [x] Implement Phase 1 Task 4: in-memory event engine
- [x] Implement Phase 1 Task 5: public imports and scoped quality gates
- [x] Implement Phase 2 Task 1: minimal paper-trading loop tests
- [x] Implement Phase 2 Task 2: deterministic Paper Gateway
- [x] Implement Phase 2 Task 3: risk pre-check, audit event, coordinator, and portfolio state
- [x] Implement Phase 2 Task 4: public exports, planning docs, and scoped quality gates
- [x] Implement Phase 3 Task 1: append-only JSONL event store
- [x] Implement Phase 3 Task 2: portfolio replay and request-id recovery
- [x] Implement Phase 3 Task 3: duplicate request-id guard, public exports, docs, and scoped quality gates
- [x] Implement Strategy Runtime Task 1: single-symbol SMA adapter to trading kernel
- [x] Implement Strategy Runtime Task 2: portfolio strategy adapter to trading kernel
- [x] Implement Strategy Runtime Task 3: public exports, planning docs, and scoped quality gates
- [x] Implement Strategy Runtime Read Model Task 1: in-memory runtime result builder
- [x] Implement Strategy Runtime Read Model Task 2: JSONL replay and portfolio result coverage
- [x] Implement Strategy Runtime Read Model Task 3: public exports, planning docs, and scoped quality gates
- [x] Choose next phase after Strategy Runtime Read Model
- [x] Implement Phase 4 Task 1: kernel metrics summary
- [x] Implement Phase 4 Task 2: equity return and drawdown metrics
- [x] Implement Phase 4 Task 3: FIFO closed-trade PnL metrics
- [x] Implement Phase 4 Task 4: JSONL replay parity and public exports
- [x] Implement Phase 4 Task 5: scoped quality gates
- [ ] Resolve unrelated existing full-suite failures and repository-wide coverage gate

## Decisions
- This phase is architecture and MVP scoping only. No production code changes.
- Planning files are allowed because `planning-with-files` was explicitly requested.
- Current folder is not a Git repository, so no local commits or PR actions will be attempted.
- Context7 is unavailable in this session due to invalid API key, so it is recorded as attempted but not used as a source.
- MVP should be paper/simulation-first. Live trading should be explicitly out of MVP unless later approved behind strict gateway, risk, allowlist, audit, and kill-switch controls.
- The first runtime architecture should add a Python in-process event engine and gateway/risk abstractions rather than introducing distributed event infrastructure immediately.
- Product MVP should prioritize a Web workbench over desktop-style tools: market data, strategy authoring, backtesting, paper trading, risk/audit, AI explanation, and agent token management.
- User approved the "gradual trading kernel upgrade" direction on 2026-05-12.
- User explicitly reinforced that MVP priority is the trading kernel closed loop, not AI features.
- User explicitly reinforced that risk control, Agent Token permission classes, and audit logs must be formal first-version architecture paths, even when all trading is paper-only.
- User reviewed the formal design spec and requested P1/P2 corrections around event flow, event context, Gateway/Python permission boundaries, persistence authority, Paper Gateway matching, and Agent T scope.
- Design spec revised to separate command/event paths, add execution context envelope, define direct Python access rules, define canonical writers, specify deterministic paper matching, and deny Agent/MCP T capability in MVP.
- Phase 1 implementation plan is scoped to Python kernel contracts only: event schema, execution context, trading-domain models, order state machine, and in-process event engine.
- Phase 1 scoped trading kernel quality gate is green as of 2026-05-31. Full repository pytest still fails on existing API/storage/strategy tests and global coverage.
- Phase 2 starts on 2026-05-31 on branch `phase-2-minimal-trading-loop`. Scope is the minimal in-process paper-trading loop only: risk pre-check, audit event, deterministic Paper Gateway, coordinator, portfolio/account update, and end-to-end tests.
- Phase 2 scoped trading-kernel quality gate is green as of 2026-05-31. The implemented closed loop is `Signal -> OrderRequest -> RiskDecision/AUDIT -> PaperGateway -> ORDER/TRADE -> POSITION/ACCOUNT`.
- Phase 3 starts on 2026-05-31 on branch `codex/phase-3-jsonl-audit-recovery`. Scope is local append-only JSONL event persistence plus replay/recovery only; no database, API, Java, Vue, or distributed event bus is introduced.
- Phase 3 persists the existing event stream through an `EventEngine` general handler and recovers portfolio state by replaying unique `TRADE` events from a known initial account.
- Phase 3 treats `request_id` as the first idempotency boundary: persisted `ORDER_REQUEST` events can seed a recovered `PaperTradingLoop`, and duplicates fail before publishing a second command.
- Phase 3 scoped trading-kernel quality gate is green as of 2026-05-31. The durable path is `Event -> JsonlEventStore -> read_events -> PortfolioRecovery`.
- Unified Strategy Runtime starts on 2026-05-31 on branch `codex/unified-strategy-runtime`. Scope is adapter-first strategy execution only: existing SMA/portfolio `generate_signals` output is converted into typed trading `Signal` intents and submitted through `PaperTradingLoop`.
- Unified Strategy Runtime intentionally keeps legacy `backtest_sma_cross` and `backtest_portfolio_sma_cross` intact. The new path proves `SMA/portfolio signals -> Signal -> OrderRequest -> Risk/AUDIT -> PaperGateway -> Position/Account`.
- Unified Strategy Runtime scoped trading-kernel quality gate is green as of 2026-05-31 with `42 passed` trading tests.
- Strategy Runtime Read Model starts on 2026-05-31 on branch `codex/strategy-runtime-read-model`. Scope is read-side only: convert kernel `ORDER/TRADE/POSITION/ACCOUNT` events into `KernelBacktestResult` timelines, equity curve, final account, and final positions.
- Strategy Runtime Read Model supports both in-memory runtime events and `JsonlEventStore.read_events()` replay. It intentionally does not calculate legacy metrics or rewrite legacy backtest result classes yet.
- Strategy Runtime Read Model scoped trading-kernel quality gate is green as of 2026-05-31 with `45 passed` trading tests.
- As of the latest sync on 2026-05-31, the repository is on `main` with a clean working tree and latest commit `f84f33e feat: add strategy runtime read model`.
- Recommended next product slice is a read-side summary metrics layer over `KernelBacktestResult` before adding API/UI exposure. This keeps the trading kernel closed and turns canonical events into useful decision outputs.
- Phase 4 starts on 2026-05-31 on branch `codex/phase-4-kernel-metrics`. Scope is read-side metrics only: `KernelBacktestResult -> KernelBacktestMetrics`.
- Phase 4 metrics include initial/final equity, total return, max drawdown, trade counts, turnover, fees, long-only FIFO closed-trade PnL, win rate, gross profit/loss, net profit, and profit factor. Sharpe, annualized return, API/UI exposure, and legacy result conversion remain excluded.
- Phase 4 scoped trading-kernel quality gate is green as of 2026-05-31 with `49 passed` trading tests.

## Errors Encountered
| Error | Attempt | Resolution |
|---|---|---|
| `git status` failed because the current directory is not a Git repository | Checked repository status | Treat workspace as plain project directory; avoid git-dependent workflow locally |
| Context7 returned invalid API key | Tried resolving FastAPI, Spring Cloud Gateway, and Vue docs | Record as unavailable; use local manifests and repository/official references instead |
| Brainstorming skill asks for committing the design doc, but current folder is not a Git repository | Tried git status earlier | Save the design doc and disclose that no commit can be made here |
