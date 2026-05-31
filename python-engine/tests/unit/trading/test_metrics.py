from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import pandas as pd  # type: ignore[import-untyped]

from alphapulse.app.backtest.strategies.sma_cross import SMACrossStrategy
from alphapulse.app.trading import (
    EventEngine,
    InMemoryPortfolio,
    JsonlEventStore,
    PaperGateway,
    RiskPreCheck,
)
from alphapulse.app.trading.metrics import KernelBacktestMetricsBuilder
from alphapulse.app.trading.order_service import PaperTradingLoop
from alphapulse.app.trading.read_model import (
    EquityPoint,
    KernelBacktestResult,
    KernelBacktestResultBuilder,
    TradeTimelinePoint,
)
from alphapulse.app.trading.strategy_runtime import (
    LegacyStrategySignalAdapter,
    StrategyPaperRuntime,
)
from alphapulse.domain.trading import Account, ExecutionContext, OrderSide, PermissionScope, Trade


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


def account_with_equity(equity: Decimal) -> Account:
    return Account(
        account_id="paper-1",
        cash=equity,
        frozen_cash=Decimal("0"),
        equity=equity,
        realized_pnl=Decimal("0"),
        unrealized_pnl=Decimal("0"),
    )


def trade(
    *,
    trade_id: str,
    side: OrderSide,
    price: str,
    quantity: int = 10,
    day: int,
) -> Trade:
    return Trade(
        trade_id=trade_id,
        order_id=f"order-{trade_id}",
        symbol="000001",
        side=side,
        price=Decimal(price),
        quantity=quantity,
        traded_at=datetime(2026, 1, day, 9, 32, tzinfo=UTC),
        commission=Decimal("0"),
        tax=Decimal("0"),
        context=complete_context(),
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


def configured_runtime(event_log: JsonlEventStore | None = None) -> StrategyPaperRuntime:
    engine = EventEngine(clock=lambda: datetime(2026, 5, 31, 9, 31, tzinfo=UTC))
    if event_log is not None:
        engine.register_general(event_log.append)
    engine.start()
    portfolio = InMemoryPortfolio(initial_account())
    loop = PaperTradingLoop(
        event_engine=engine,
        portfolio=portfolio,
        risk=RiskPreCheck(allowed_symbols={"000001"}),
        gateway=PaperGateway(
            clock=lambda: datetime(2026, 5, 31, 9, 32, tzinfo=UTC),
            slippage_rate=Decimal("0"),
            commission_rate=Decimal("0"),
            stamp_tax_rate=Decimal("0"),
            transfer_fee_rate=Decimal("0"),
        ),
    )
    return StrategyPaperRuntime(event_engine=engine, trading_loop=loop, portfolio=portfolio)


def run_single_buy_read_model(event_log: JsonlEventStore | None = None) -> KernelBacktestResult:
    adapter = LegacyStrategySignalAdapter()
    intents = adapter.from_single_symbol(
        strategy=SMACrossStrategy(fast=2, slow=3),
        symbol="000001",
        prices=price_frame("000001", 10),
        context=complete_context(),
        quantity=100,
    )
    runtime_result = configured_runtime(event_log=event_log).run(intents)
    return KernelBacktestResultBuilder().build(runtime_result.events)


def test_kernel_metrics_summarize_one_buy_strategy_runtime_result() -> None:
    read_model = run_single_buy_read_model()

    metrics = KernelBacktestMetricsBuilder().build(read_model)

    assert metrics.initial_equity == Decimal("100000.00")
    assert metrics.final_equity == Decimal("100000.00")
    assert metrics.total_return == Decimal("0")
    assert metrics.max_drawdown == Decimal("0")
    assert metrics.max_drawdown_amount == Decimal("0")
    assert metrics.trade_count == 1
    assert metrics.buy_trade_count == 1
    assert metrics.sell_trade_count == 0
    assert metrics.total_turnover == Decimal("1100")
    assert metrics.total_fees == Decimal("0")
    assert metrics.closed_trade_count == 0
    assert metrics.closed_trades == ()
    assert metrics.win_rate is None


def test_kernel_metrics_calculate_total_return_and_max_drawdown() -> None:
    equities = [Decimal("100"), Decimal("90"), Decimal("120"), Decimal("84"), Decimal("126")]
    read_model = KernelBacktestResult(
        orders=(),
        trades=(),
        position_timeline=(),
        account_timeline=(),
        equity_curve=tuple(
            EquityPoint(
                timestamp=datetime(2026, 1, index + 1, tzinfo=UTC),
                equity=equity,
            )
            for index, equity in enumerate(equities)
        ),
        final_account=account_with_equity(Decimal("126")),
        final_positions=(),
    )

    metrics = KernelBacktestMetricsBuilder().build(
        read_model,
        initial_equity=Decimal("100"),
    )

    assert metrics.final_equity == Decimal("126")
    assert metrics.total_return == Decimal("0.26")
    assert metrics.max_drawdown == Decimal("0.30")
    assert metrics.max_drawdown_amount == Decimal("36")


def test_kernel_metrics_calculate_closed_trade_pnl_and_win_rate() -> None:
    trades = (
        trade(trade_id="buy-win", side=OrderSide.BUY, price="10", day=1),
        trade(trade_id="sell-win", side=OrderSide.SELL, price="12", day=2),
        trade(trade_id="buy-loss", side=OrderSide.BUY, price="15", day=3),
        trade(trade_id="sell-loss", side=OrderSide.SELL, price="14", day=4),
    )
    read_model = KernelBacktestResult(
        orders=(),
        trades=tuple(TradeTimelinePoint(timestamp=item.traded_at, trade=item) for item in trades),
        position_timeline=(),
        account_timeline=(),
        equity_curve=(),
        final_account=account_with_equity(Decimal("110")),
        final_positions=(),
    )

    metrics = KernelBacktestMetricsBuilder().build(
        read_model,
        initial_equity=Decimal("100"),
    )

    assert metrics.closed_trade_count == 2
    assert metrics.winning_trade_count == 1
    assert metrics.losing_trade_count == 1
    assert metrics.win_rate == Decimal("0.5")
    assert metrics.gross_profit == Decimal("20")
    assert metrics.gross_loss == Decimal("10")
    assert metrics.net_profit == Decimal("10")
    assert metrics.profit_factor == Decimal("2")
    assert [closed.realized_pnl for closed in metrics.closed_trades] == [
        Decimal("20"),
        Decimal("-10"),
    ]


def test_kernel_metrics_are_same_from_jsonl_replay(tmp_path: Path) -> None:
    event_log = JsonlEventStore(tmp_path / "strategy-runtime.jsonl")
    from_memory = run_single_buy_read_model(event_log=event_log)
    from_replay = KernelBacktestResultBuilder().build(event_log.read_events())
    builder = KernelBacktestMetricsBuilder()

    assert builder.build(from_replay) == builder.build(from_memory)
