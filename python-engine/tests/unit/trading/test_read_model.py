from datetime import UTC, datetime
from decimal import Decimal

import pandas as pd

from alphapulse.app.backtest.strategies.portfolio_strategy import PortfolioSMACrossStrategy
from alphapulse.app.backtest.strategies.sma_cross import SMACrossStrategy
from alphapulse.app.trading import (
    EventEngine,
    InMemoryPortfolio,
    JsonlEventStore,
    PaperGateway,
    RiskPreCheck,
)
from alphapulse.app.trading.order_service import PaperTradingLoop
from alphapulse.app.trading.read_model import (
    KernelBacktestResult,
    KernelBacktestResultBuilder,
)
from alphapulse.app.trading.strategy_runtime import (
    LegacyStrategySignalAdapter,
    StrategyPaperRuntime,
)
from alphapulse.domain.trading import Account, ExecutionContext, PermissionScope


def complete_context() -> ExecutionContext:
    return ExecutionContext(
        user_id="u-1",
        account_id="paper-1",
        strategy_id="strategy-runtime",
        run_id="run-1",
        permission_scope=PermissionScope.TRADING,
        idempotency_key="idem-run",
        request_id="run-req",
    )


def initial_account() -> Account:
    return Account(
        account_id="paper-1",
        cash=Decimal("100000.00"),
        frozen_cash=Decimal("0"),
        equity=Decimal("100000.00"),
        realized_pnl=Decimal("0"),
        unrealized_pnl=Decimal("0"),
    )


def price_frame(symbol: str, base_price: int) -> pd.DataFrame:
    deltas = [0, -1, -2, -3, -2, -1, 0, 1, 2, 3, 4, 5]
    close_prices = [base_price + delta for delta in deltas]
    return pd.DataFrame(
        {
            "date": pd.date_range("2026-01-01", periods=len(close_prices), freq="D"),
            "symbol": [symbol] * len(close_prices),
            "open": close_prices,
            "high": [price + 1 for price in close_prices],
            "low": [price - 1 for price in close_prices],
            "close": close_prices,
            "volume": [10000] * len(close_prices),
        }
    )


def configured_runtime(
    allowed_symbols: set[str],
    event_log: JsonlEventStore | None = None,
) -> StrategyPaperRuntime:
    engine = EventEngine(clock=lambda: datetime(2026, 5, 31, 9, 31, tzinfo=UTC))
    if event_log is not None:
        engine.register_general(event_log.append)
    engine.start()
    portfolio = InMemoryPortfolio(initial_account())
    loop = PaperTradingLoop(
        event_engine=engine,
        portfolio=portfolio,
        risk=RiskPreCheck(allowed_symbols=allowed_symbols),
        gateway=PaperGateway(
            clock=lambda: datetime(2026, 5, 31, 9, 32, tzinfo=UTC),
            slippage_rate=Decimal("0"),
            commission_rate=Decimal("0"),
            stamp_tax_rate=Decimal("0"),
            transfer_fee_rate=Decimal("0"),
        ),
    )
    return StrategyPaperRuntime(event_engine=engine, trading_loop=loop, portfolio=portfolio)


def run_sma(event_log: JsonlEventStore | None = None):
    adapter = LegacyStrategySignalAdapter()
    intents = adapter.from_single_symbol(
        strategy=SMACrossStrategy(fast=2, slow=3),
        symbol="000001",
        prices=price_frame("000001", 10),
        context=complete_context(),
        quantity=100,
    )
    runtime = configured_runtime({"000001"}, event_log=event_log)
    return runtime.run(intents)


def test_kernel_backtest_result_from_in_memory_strategy_runtime_events() -> None:
    runtime_result = run_sma()

    read_model = KernelBacktestResultBuilder().build(runtime_result.events)

    assert isinstance(read_model, KernelBacktestResult)
    assert len(read_model.orders) == 2
    assert len(read_model.trades) == 1
    assert read_model.trades[0].trade.price == Decimal("11")
    assert read_model.trades[0].trade.turnover == Decimal("1100")
    assert len(read_model.equity_curve) == 1
    assert read_model.equity_curve[0].equity == Decimal("100000.00")
    assert read_model.final_account is not None
    assert read_model.final_account.cash == Decimal("98900.00")
    assert read_model.final_account.equity == Decimal("100000.00")
    assert {position.symbol: position.quantity for position in read_model.final_positions} == {
        "000001": 100,
    }


def test_kernel_backtest_result_is_same_from_jsonl_replay(tmp_path) -> None:
    event_log = JsonlEventStore(tmp_path / "strategy-runtime.jsonl")
    runtime_result = run_sma(event_log=event_log)
    builder = KernelBacktestResultBuilder()

    from_memory = builder.build(runtime_result.events)
    from_replay = builder.build(event_log.read_events())

    assert from_replay.final_account == from_memory.final_account
    assert from_replay.final_positions == from_memory.final_positions
    assert [point.equity for point in from_replay.equity_curve] == [
        point.equity for point in from_memory.equity_curve
    ]
    assert [point.trade for point in from_replay.trades] == [
        point.trade for point in from_memory.trades
    ]


def test_kernel_backtest_result_tracks_portfolio_runtime_positions() -> None:
    adapter = LegacyStrategySignalAdapter()
    intents = adapter.from_portfolio(
        strategy=PortfolioSMACrossStrategy(fast=2, slow=3),
        prices_by_symbol={
            "000001": price_frame("000001", 10),
            "000002": price_frame("000002", 20),
        },
        context=complete_context(),
        quantity=100,
    )
    runtime = configured_runtime({"000001", "000002"})
    runtime_result = runtime.run(intents)

    read_model = KernelBacktestResultBuilder().build(runtime_result.events)

    assert len(read_model.trades) == 2
    assert [point.trade.price for point in read_model.trades] == [
        Decimal("11"),
        Decimal("21"),
    ]
    assert [point.equity for point in read_model.equity_curve] == [
        Decimal("100000.00"),
        Decimal("100000.00"),
    ]
    assert read_model.final_account is not None
    assert read_model.final_account.cash == Decimal("96800.00")
    assert {position.symbol: position.quantity for position in read_model.final_positions} == {
        "000001": 100,
        "000002": 100,
    }
