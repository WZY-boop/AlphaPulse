from datetime import UTC, datetime

import pytest

from alphapulse.domain.trading.context import ExecutionContext
from alphapulse.domain.trading.enums import OrderSide, OrderStatus, OrderType, PermissionScope
from alphapulse.domain.trading.models import Order
from alphapulse.domain.trading.order_state import (
    InvalidOrderTransitionError,
    can_transition,
    transition_order,
)


def context() -> ExecutionContext:
    return ExecutionContext(
        user_id="u-1",
        account_id="paper-1",
        permission_scope=PermissionScope.TRADING,
        idempotency_key="idem-1",
        request_id="req-1",
    )


def order(status: OrderStatus) -> Order:
    return Order(
        order_id="order-1",
        request_id="order-req-1",
        symbol="000001",
        side=OrderSide.BUY,
        order_type=OrderType.MARKET,
        status=status,
        quantity=100,
        context=context(),
    )


def test_created_order_can_move_through_risk_to_gateway_acceptance() -> None:
    assert can_transition(OrderStatus.CREATED, OrderStatus.RISK_CHECKING) is True
    assert can_transition(OrderStatus.RISK_CHECKING, OrderStatus.SUBMITTING) is True
    assert can_transition(OrderStatus.SUBMITTING, OrderStatus.ACCEPTED) is True


def test_risk_checking_can_reject_before_gateway_submission() -> None:
    moved = transition_order(
        order(OrderStatus.RISK_CHECKING),
        OrderStatus.RISK_REJECTED,
        changed_at=datetime(2026, 5, 26, tzinfo=UTC),
    )

    assert moved.status == OrderStatus.RISK_REJECTED
    assert moved.order_id == "order-1"


def test_filled_order_cannot_be_cancelled() -> None:
    with pytest.raises(InvalidOrderTransitionError) as exc_info:
        transition_order(
            order(OrderStatus.FILLED),
            OrderStatus.CANCEL_REQUESTED,
            changed_at=datetime(2026, 5, 26, tzinfo=UTC),
        )

    assert exc_info.value.from_status == OrderStatus.FILLED
    assert exc_info.value.to_status == OrderStatus.CANCEL_REQUESTED


def test_terminal_states_have_no_outgoing_transitions() -> None:
    for status in (
        OrderStatus.FILLED,
        OrderStatus.CANCELLED,
        OrderStatus.REJECTED,
        OrderStatus.RISK_REJECTED,
    ):
        assert can_transition(status, OrderStatus.ACCEPTED) is False
