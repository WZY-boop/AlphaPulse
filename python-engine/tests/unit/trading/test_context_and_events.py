from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from alphapulse.domain.trading.context import ExecutionContext, MissingContextError
from alphapulse.domain.trading.enums import EventType, PermissionScope
from alphapulse.domain.trading.events import Event, is_command_event


def test_order_request_event_requires_identity_account_permission_and_idempotency() -> None:
    context = ExecutionContext(user_id="u-1", account_id="paper-1")
    event = Event(
        type=EventType.ORDER_REQUEST,
        timestamp=datetime(2026, 5, 26, tzinfo=UTC),
        correlation_id="corr-1",
        source="unit-test",
        context=context,
        payload={"symbol": "000001", "quantity": 100},
    )

    with pytest.raises(MissingContextError) as exc_info:
        event.validate_for_publish()

    assert exc_info.value.missing_fields == ("permission_scope", "idempotency_key", "request_id")


def test_order_request_event_accepts_complete_execution_context() -> None:
    context = ExecutionContext(
        user_id="u-1",
        account_id="paper-1",
        strategy_id="strategy-1",
        run_id="run-1",
        permission_scope=PermissionScope.TRADING,
        idempotency_key="idem-1",
        request_id="req-1",
    )
    event = Event(
        type=EventType.ORDER_REQUEST,
        timestamp=datetime(2026, 5, 26, tzinfo=UTC),
        correlation_id="corr-1",
        source="strategy-runtime",
        context=context,
        payload={"symbol": "000001", "quantity": 100},
    )

    event.validate_for_publish()

    assert is_command_event(event.type) is True
    assert event.context is not None
    assert event.context.user_id == "u-1"


def test_non_command_market_event_does_not_require_user_context() -> None:
    event = Event(
        type=EventType.MARKET_DATA,
        timestamp=datetime(2026, 5, 26, tzinfo=UTC),
        correlation_id="corr-market-1",
        source="akshare-data-gateway",
        payload={"symbol": "000001", "close": "10.50"},
    )

    event.validate_for_publish()

    assert is_command_event(event.type) is False
    assert event.context is None


def test_event_requires_timezone_aware_timestamp() -> None:
    with pytest.raises(ValidationError):
        Event(
            type=EventType.ACCOUNT,
            timestamp=datetime(2026, 5, 26),
            correlation_id="corr-1",
            source="unit-test",
            payload={"cash": "100000.00"},
        )
