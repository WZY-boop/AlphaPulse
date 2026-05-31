from datetime import UTC, date, datetime
from decimal import Decimal

from alphapulse.app.trading import (
    EventEngine,
    InMemoryPortfolio,
    PaperGateway,
    PaperTradingLoop,
    RiskPreCheck,
)
from alphapulse.domain.trading import (
    Account,
    Bar,
    Event,
    EventType,
    ExecutionContext,
    OrderSide,
    OrderStatus,
    OrderType,
    PermissionScope,
    RiskDecisionStatus,
    Signal,
)


def complete_context() -> ExecutionContext:
    return ExecutionContext(
        user_id="u-1",
        account_id="paper-1",
        strategy_id="strategy-1",
        run_id="run-1",
        permission_scope=PermissionScope.TRADING,
        idempotency_key="idem-1",
        request_id="req-1",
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


def buy_signal(symbol: str = "000001") -> Signal:
    return Signal(
        signal_id="signal-1",
        symbol=symbol,
        side=OrderSide.BUY,
        strength=Decimal("1"),
        generated_at=datetime(2026, 5, 31, 9, 30, tzinfo=UTC),
        source="unit-strategy",
        context=complete_context(),
    )


def buy_signal_without_request_id() -> Signal:
    return Signal(
        signal_id="signal-1",
        symbol="000001",
        side=OrderSide.BUY,
        strength=Decimal("1"),
        generated_at=datetime(2026, 5, 31, 9, 30, tzinfo=UTC),
        source="unit-strategy",
        context=complete_context().model_copy(update={"request_id": None}),
    )


def next_bar(symbol: str = "000001") -> Bar:
    return Bar(
        symbol=symbol,
        date=date(2026, 6, 1),
        open=Decimal("10.00"),
        high=Decimal("10.50"),
        low=Decimal("9.80"),
        close=Decimal("10.20"),
        volume=10000,
    )


def configured_loop(
    *,
    account: Account | None = None,
    allowed_symbols: set[str] | None = None,
) -> tuple[EventEngine, list[Event], PaperTradingLoop]:
    received: list[Event] = []
    engine = EventEngine(clock=lambda: datetime(2026, 5, 31, 9, 31, tzinfo=UTC))
    engine.register_general(received.append)
    engine.start()
    portfolio = InMemoryPortfolio(account or initial_account())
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
    return engine, received, loop


def test_signal_to_paper_fill_updates_position_account_and_publishes_events() -> None:
    engine, received, loop = configured_loop(allowed_symbols={"000001"})

    result = loop.submit_signal(
        signal=buy_signal(),
        quantity=100,
        order_type=OrderType.MARKET,
        next_bar=next_bar(),
    )
    processed = engine.drain()

    assert processed == 8
    assert [event.type for event in received] == [
        EventType.SIGNAL,
        EventType.ORDER_REQUEST,
        EventType.AUDIT,
        EventType.ORDER,
        EventType.ORDER,
        EventType.TRADE,
        EventType.POSITION,
        EventType.ACCOUNT,
    ]
    assert result.risk_decision.status == RiskDecisionStatus.ALLOWED
    assert result.order_request.request_id == "req-1"
    assert [order.status for order in result.orders] == [
        OrderStatus.ACCEPTED,
        OrderStatus.FILLED,
    ]
    assert result.trade is not None
    assert result.trade.price == Decimal("10.00")
    assert result.trade.turnover == Decimal("1000.00")
    assert result.position is not None
    assert result.position.quantity == 100
    assert result.position.average_price == Decimal("10.00")
    assert result.account.cash == Decimal("99000.00")
    assert result.account.equity == Decimal("100000.00")


def test_risk_reject_emits_audit_and_risk_reject_without_gateway_events() -> None:
    engine, received, loop = configured_loop(allowed_symbols={"600000"})

    result = loop.submit_signal(
        signal=buy_signal(symbol="000001"),
        quantity=100,
        order_type=OrderType.MARKET,
        next_bar=next_bar(symbol="000001"),
    )
    processed = engine.drain()

    assert processed == 4
    assert [event.type for event in received] == [
        EventType.SIGNAL,
        EventType.ORDER_REQUEST,
        EventType.AUDIT,
        EventType.RISK_REJECT,
    ]
    assert result.risk_decision.status == RiskDecisionStatus.REJECTED
    assert result.trade is None
    assert result.orders == ()
    assert result.position is None
    assert result.account == initial_account()


def test_risk_rejects_buy_when_cash_cannot_cover_execution_fees() -> None:
    received: list[Event] = []
    engine = EventEngine(clock=lambda: datetime(2026, 5, 31, 9, 31, tzinfo=UTC))
    engine.register_general(received.append)
    engine.start()
    low_cash_account = Account(
        account_id="paper-1",
        cash=Decimal("1000.10"),
        frozen_cash=Decimal("0"),
        equity=Decimal("1000.10"),
        realized_pnl=Decimal("0"),
        unrealized_pnl=Decimal("0"),
    )
    loop = PaperTradingLoop(
        event_engine=engine,
        portfolio=InMemoryPortfolio(low_cash_account),
        risk=RiskPreCheck(allowed_symbols={"000001"}),
        gateway=PaperGateway(
            clock=lambda: datetime(2026, 5, 31, 9, 32, tzinfo=UTC),
            slippage_rate=Decimal("0"),
            commission_rate=Decimal("0.0003"),
            stamp_tax_rate=Decimal("0"),
            transfer_fee_rate=Decimal("0.00002"),
        ),
    )

    result = loop.submit_signal(
        signal=buy_signal(),
        quantity=100,
        order_type=OrderType.MARKET,
        next_bar=next_bar(),
    )
    engine.drain()

    assert [event.type for event in received] == [
        EventType.SIGNAL,
        EventType.ORDER_REQUEST,
        EventType.AUDIT,
        EventType.RISK_REJECT,
    ]
    assert result.risk_decision.status == RiskDecisionStatus.REJECTED
    assert result.risk_decision.rule_id == "available_cash"
    assert result.account == low_cash_account


def test_generated_request_id_is_propagated_to_order_request_event_context() -> None:
    engine, received, loop = configured_loop(allowed_symbols={"000001"})

    result = loop.submit_signal(
        signal=buy_signal_without_request_id(),
        quantity=100,
        order_type=OrderType.MARKET,
        next_bar=next_bar(),
    )
    engine.drain()

    order_request_event = received[1]
    assert result.order_request.request_id == "order-request-signal-1"
    assert result.order_request.context.request_id == "order-request-signal-1"
    assert order_request_event.context is not None
    assert order_request_event.context.request_id == "order-request-signal-1"
