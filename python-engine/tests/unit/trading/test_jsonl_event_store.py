import json
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from alphapulse.app.trading.event_store import JsonlEventStore
from alphapulse.domain.trading import (
    Event,
    EventType,
    ExecutionContext,
    OrderSide,
    PermissionScope,
    Trade,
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


def trade_event() -> Event:
    trade = Trade(
        trade_id="paper-trade-req-1",
        order_id="paper-order-req-1",
        symbol="000001",
        side=OrderSide.BUY,
        price=Decimal("10.25"),
        quantity=100,
        traded_at=datetime(2026, 5, 31, 9, 32, tzinfo=UTC),
        commission=Decimal("0.32"),
        tax=Decimal("0"),
        context=complete_context(),
    )
    return Event(
        type=EventType.TRADE,
        timestamp=datetime(2026, 5, 31, 9, 33, tzinfo=UTC),
        correlation_id="signal-1",
        source="paper-gateway",
        context=complete_context(),
        payload={"trade": trade},
    )


def test_jsonl_event_store_appends_one_line_and_restores_typed_payload(tmp_path) -> None:
    log_path = tmp_path / "audit" / "events.jsonl"
    store = JsonlEventStore(log_path)

    store.append(trade_event())

    lines = log_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    raw_event = json.loads(lines[0])
    assert raw_event["type"] == "TRADE"
    assert raw_event["payload"]["trade"]["price"] == "10.25"

    restored_events = tuple(store.read_events())

    assert len(restored_events) == 1
    restored_event = restored_events[0]
    assert restored_event.type is EventType.TRADE
    assert restored_event.timestamp == datetime(2026, 5, 31, 9, 33, tzinfo=UTC)
    assert restored_event.context == complete_context()
    assert isinstance(restored_event.payload["trade"], Trade)
    assert restored_event.payload["trade"].price == Decimal("10.25")
    assert restored_event.payload["trade"].context == complete_context()


def test_jsonl_event_store_reports_malformed_line_number(tmp_path) -> None:
    log_path = tmp_path / "events.jsonl"
    log_path.write_text('{"type": "TRADE"\n', encoding="utf-8")
    store = JsonlEventStore(log_path)

    with pytest.raises(ValueError, match="line 1"):
        tuple(store.read_events())
