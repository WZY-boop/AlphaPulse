"""Order status transition rules."""

from datetime import datetime

from alphapulse.domain.trading.enums import OrderStatus
from alphapulse.domain.trading.models import Order

ALLOWED_TRANSITIONS: dict[OrderStatus, frozenset[OrderStatus]] = {
    OrderStatus.CREATED: frozenset({OrderStatus.RISK_CHECKING}),
    OrderStatus.RISK_CHECKING: frozenset({OrderStatus.SUBMITTING, OrderStatus.RISK_REJECTED}),
    OrderStatus.SUBMITTING: frozenset({OrderStatus.ACCEPTED, OrderStatus.REJECTED}),
    OrderStatus.ACCEPTED: frozenset(
        {
            OrderStatus.PARTIALLY_FILLED,
            OrderStatus.FILLED,
            OrderStatus.CANCEL_REQUESTED,
            OrderStatus.REJECTED,
        }
    ),
    OrderStatus.PARTIALLY_FILLED: frozenset(
        {
            OrderStatus.FILLED,
            OrderStatus.CANCEL_REQUESTED,
            OrderStatus.REJECTED,
        }
    ),
    OrderStatus.CANCEL_REQUESTED: frozenset({OrderStatus.CANCELLED, OrderStatus.REJECTED}),
    OrderStatus.FILLED: frozenset(),
    OrderStatus.CANCELLED: frozenset(),
    OrderStatus.REJECTED: frozenset(),
    OrderStatus.RISK_REJECTED: frozenset(),
}


class InvalidOrderTransitionError(ValueError):
    """Raised when an order status transition is not allowed."""

    def __init__(self, from_status: OrderStatus, to_status: OrderStatus) -> None:
        self.from_status = from_status
        self.to_status = to_status
        super().__init__(f"cannot transition order from {from_status.value} to {to_status.value}")


def can_transition(from_status: OrderStatus, to_status: OrderStatus) -> bool:
    return to_status in ALLOWED_TRANSITIONS[from_status]


def transition_order(order: Order, to_status: OrderStatus, changed_at: datetime) -> Order:
    if changed_at.tzinfo is None or changed_at.utcoffset() is None:
        raise ValueError("changed_at must be timezone-aware")
    if not can_transition(order.status, to_status):
        raise InvalidOrderTransitionError(order.status, to_status)
    return order.model_copy(update={"status": to_status})
