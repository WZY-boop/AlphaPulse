from datetime import UTC, datetime

import pytest

from alphapulse.app.trading.event_engine import EventEngine
from alphapulse.domain.trading.context import ExecutionContext, MissingContextError
from alphapulse.domain.trading.enums import EventType, PermissionScope
from alphapulse.domain.trading.events import Event


def market_event() -> Event:
    return Event(
        type=EventType.MARKET_DATA,
        timestamp=datetime(2026, 5, 26, tzinfo=UTC),
        correlation_id="corr-market-1",
        source="unit-test",
        payload={"symbol": "000001"},
    )


def complete_order_event() -> Event:
    return Event(
        type=EventType.ORDER_REQUEST,
        timestamp=datetime(2026, 5, 26, tzinfo=UTC),
        correlation_id="corr-order-1",
        source="unit-test",
        context=ExecutionContext(
            user_id="u-1",
            account_id="paper-1",
            permission_scope=PermissionScope.TRADING,
            idempotency_key="idem-1",
            request_id="req-1",
        ),
        payload={"symbol": "000001", "quantity": 100},
    )


def test_event_engine_dispatches_typed_handlers_before_general_handlers() -> None:
    received: list[tuple[str, EventType]] = []
    engine = EventEngine()
    engine.register(EventType.MARKET_DATA, lambda event: received.append(("typed", event.type)))
    engine.register_general(lambda event: received.append(("general", event.type)))
    engine.start()

    engine.put(market_event())
    count = engine.drain()

    assert count == 1
    assert received == [("typed", EventType.MARKET_DATA), ("general", EventType.MARKET_DATA)]


def test_event_engine_rejects_command_event_with_incomplete_context() -> None:
    engine = EventEngine()
    engine.start()
    event = Event(
        type=EventType.ORDER_REQUEST,
        timestamp=datetime(2026, 5, 26, tzinfo=UTC),
        correlation_id="corr-order-1",
        source="unit-test",
        context=ExecutionContext(user_id="u-1"),
        payload={"symbol": "000001", "quantity": 100},
    )

    with pytest.raises(MissingContextError):
        engine.put(event)


def test_event_engine_emits_timer_event() -> None:
    received: list[Event] = []
    engine = EventEngine(clock=lambda: datetime(2026, 5, 26, tzinfo=UTC))
    engine.register(EventType.TIMER, received.append)
    engine.start()

    timer_event = engine.emit_timer(source="unit-test")
    engine.drain()

    assert timer_event.type == EventType.TIMER
    assert timer_event.timestamp == datetime(2026, 5, 26, tzinfo=UTC)
    assert received == [timer_event]


def test_event_engine_stop_clears_queue_and_rejects_new_events() -> None:
    engine = EventEngine()
    engine.start()
    engine.put(market_event())

    engine.stop()

    assert engine.drain() == 0
    with pytest.raises(RuntimeError, match="EventEngine is not running"):
        engine.put(market_event())


def test_event_engine_unregisters_handlers() -> None:
    received: list[Event] = []
    engine = EventEngine()
    engine.register(EventType.ORDER_REQUEST, received.append)
    engine.unregister(EventType.ORDER_REQUEST, received.append)
    engine.start()

    engine.put(complete_order_event())
    engine.drain()

    assert received == []
