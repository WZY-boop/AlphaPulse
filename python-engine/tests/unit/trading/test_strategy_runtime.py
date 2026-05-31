from datetime import UTC, date, datetime
from decimal import Decimal

import pandas as pd

from alphapulse.app.backtest.strategies.portfolio_strategy import PortfolioSMACrossStrategy
from alphapulse.app.backtest.strategies.sma_cross import SMACrossStrategy
from alphapulse.app.trading import EventEngine, InMemoryPortfolio, PaperGateway, RiskPreCheck
from alphapulse.app.trading.order_service import PaperTradingLoop
from alphapulse.app.trading.strategy_runtime import (
    LegacyStrategySignalAdapter,
    StrategyOrderIntent,
    StrategyPaperRuntime,
)
from alphapulse.domain.trading import (
    Account,
    EventType,
    ExecutionContext,
    OrderSide,
    PermissionScope,
)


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
) -> tuple[StrategyPaperRuntime, InMemoryPortfolio]:
    engine = EventEngine(clock=lambda: datetime(2026, 5, 31, 9, 31, tzinfo=UTC))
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
    return (
        StrategyPaperRuntime(event_engine=engine, trading_loop=loop, portfolio=portfolio),
        portfolio,
    )


def test_sma_strategy_adapter_executes_through_paper_trading_kernel() -> None:
    adapter = LegacyStrategySignalAdapter()
    intents = adapter.from_single_symbol(
        strategy=SMACrossStrategy(fast=2, slow=3),
        symbol="000001",
        prices=price_frame("000001", 10),
        context=complete_context(),
        quantity=100,
    )
    runtime, _ = configured_runtime({"000001"})

    assert len(intents) == 1
    assert isinstance(intents[0], StrategyOrderIntent)
    assert intents[0].signal.side is OrderSide.BUY
    assert intents[0].signal.context.request_id == "run-req-000001-20260107-1"
    assert intents[0].next_bar.date == date(2026, 1, 8)

    result = runtime.run(intents)

    assert [event.type for event in result.events] == [
        EventType.SIGNAL,
        EventType.ORDER_REQUEST,
        EventType.AUDIT,
        EventType.ORDER,
        EventType.ORDER,
        EventType.TRADE,
        EventType.POSITION,
        EventType.ACCOUNT,
    ]
    assert len(result.trading_results) == 1
    assert result.trading_results[0].trade is not None
    assert result.trading_results[0].trade.price == Decimal("11")
    assert result.account.cash == Decimal("98900.00")
    assert result.account.equity == Decimal("100000.00")
    assert [position.symbol for position in result.positions] == ["000001"]


def test_portfolio_strategy_adapter_executes_each_symbol_through_kernel() -> None:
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
    runtime, _ = configured_runtime({"000001", "000002"})

    assert len(intents) == 2
    assert {intent.signal.symbol for intent in intents} == {"000001", "000002"}
    assert {intent.signal.context.request_id for intent in intents} == {
        "run-req-000001-20260107-1",
        "run-req-000002-20260107-2",
    }

    result = runtime.run(intents)

    assert len(result.events) == 16
    assert [event.type for event in result.events].count(EventType.TRADE) == 2
    assert len(result.trading_results) == 2
    assert result.account.cash == Decimal("96800.00")
    assert result.account.equity == Decimal("100000.00")
    assert {position.symbol: position.quantity for position in result.positions} == {
        "000001": 100,
        "000002": 100,
    }
