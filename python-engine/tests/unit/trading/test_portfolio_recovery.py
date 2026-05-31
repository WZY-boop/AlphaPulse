from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from alphapulse.app.trading import EventEngine, InMemoryPortfolio, PaperGateway, RiskPreCheck
from alphapulse.app.trading.event_store import JsonlEventStore
from alphapulse.app.trading.order_service import (
    DuplicateOrderRequestError,
    PaperTradingLoop,
)
from alphapulse.app.trading.recovery import (
    PortfolioRecovery,
    recover_processed_request_ids,
)
from alphapulse.domain.trading import (
    Account,
    Bar,
    Event,
    EventType,
    ExecutionContext,
    OrderSide,
    OrderType,
    PermissionScope,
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


def buy_signal() -> Signal:
    return Signal(
        signal_id="signal-1",
        symbol="000001",
        side=OrderSide.BUY,
        strength=Decimal("1"),
        generated_at=datetime(2026, 5, 31, 9, 30, tzinfo=UTC),
        source="unit-strategy",
        context=complete_context(),
    )


def next_bar() -> Bar:
    return Bar(
        symbol="000001",
        date=date(2026, 6, 1),
        open=Decimal("10.00"),
        high=Decimal("10.50"),
        low=Decimal("9.80"),
        close=Decimal("10.20"),
        volume=10000,
    )


def configured_loop(
    *,
    event_log: JsonlEventStore | None = None,
    processed_request_ids: set[str] | None = None,
) -> tuple[EventEngine, list[Event], PaperTradingLoop]:
    received: list[Event] = []
    engine = EventEngine(clock=lambda: datetime(2026, 5, 31, 9, 31, tzinfo=UTC))
    if event_log is not None:
        engine.register_general(event_log.append)
    engine.register_general(received.append)
    engine.start()
    loop = PaperTradingLoop(
        event_engine=engine,
        portfolio=InMemoryPortfolio(initial_account()),
        risk=RiskPreCheck(allowed_symbols={"000001"}),
        gateway=PaperGateway(
            clock=lambda: datetime(2026, 5, 31, 9, 32, tzinfo=UTC),
            slippage_rate=Decimal("0"),
            commission_rate=Decimal("0"),
            stamp_tax_rate=Decimal("0"),
            transfer_fee_rate=Decimal("0"),
        ),
        processed_request_ids=processed_request_ids,
    )
    return engine, received, loop


def test_event_log_replays_filled_loop_into_portfolio(tmp_path) -> None:
    event_log = JsonlEventStore(tmp_path / "paper-run.jsonl")
    engine, received, loop = configured_loop(event_log=event_log)

    result = loop.submit_signal(
        signal=buy_signal(),
        quantity=100,
        order_type=OrderType.MARKET,
        next_bar=next_bar(),
    )
    processed = engine.drain()

    persisted_events = tuple(event_log.read_events())
    recovered = PortfolioRecovery(initial_account()).recover(persisted_events)
    recovered_position = recovered.get_position("000001")

    assert processed == 8
    assert len(received) == 8
    assert [event.type for event in persisted_events] == [
        EventType.SIGNAL,
        EventType.ORDER_REQUEST,
        EventType.AUDIT,
        EventType.ORDER,
        EventType.ORDER,
        EventType.TRADE,
        EventType.POSITION,
        EventType.ACCOUNT,
    ]
    assert result.account.cash == Decimal("99000.00")
    assert recovered.account.cash == Decimal("99000.00")
    assert recovered.account.equity == Decimal("100000.00")
    assert recovered_position is not None
    assert recovered_position.quantity == 100
    assert recovered_position.average_price == Decimal("10.00")


def test_portfolio_recovery_ignores_duplicate_trade_events(tmp_path) -> None:
    event_log = JsonlEventStore(tmp_path / "paper-run.jsonl")
    engine, _, loop = configured_loop(event_log=event_log)
    loop.submit_signal(
        signal=buy_signal(),
        quantity=100,
        order_type=OrderType.MARKET,
        next_bar=next_bar(),
    )
    engine.drain()
    persisted_events = tuple(event_log.read_events())
    trade_event = next(event for event in persisted_events if event.type is EventType.TRADE)

    recovered = PortfolioRecovery(initial_account()).recover((*persisted_events, trade_event))

    recovered_position = recovered.get_position("000001")
    assert recovered.account.cash == Decimal("99000.00")
    assert recovered_position is not None
    assert recovered_position.quantity == 100


def test_recovered_request_ids_seed_duplicate_order_guard(tmp_path) -> None:
    event_log = JsonlEventStore(tmp_path / "paper-run.jsonl")
    engine, _, loop = configured_loop(event_log=event_log)
    loop.submit_signal(
        signal=buy_signal(),
        quantity=100,
        order_type=OrderType.MARKET,
        next_bar=next_bar(),
    )
    engine.drain()
    processed_request_ids = recover_processed_request_ids(event_log.read_events())
    duplicate_engine, duplicate_received, duplicate_loop = configured_loop(
        processed_request_ids=processed_request_ids,
    )

    with pytest.raises(DuplicateOrderRequestError, match="req-1"):
        duplicate_loop.submit_signal(
            signal=buy_signal(),
            quantity=100,
            order_type=OrderType.MARKET,
            next_bar=next_bar(),
        )

    assert duplicate_engine.drain() == 0
    assert duplicate_received == []
