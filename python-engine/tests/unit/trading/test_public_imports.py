from alphapulse.app.trading import EventEngine
from alphapulse.domain.trading import (
    Account,
    Bar,
    Event,
    EventType,
    ExecutionContext,
    Instrument,
    Order,
    OrderRequest,
    OrderSide,
    OrderStatus,
    OrderType,
    PermissionScope,
    Position,
    RiskDecision,
    Signal,
    Tick,
    Trade,
    can_transition,
    transition_order,
)


def test_phase_1_public_imports_are_available() -> None:
    exported = [
        Account,
        Bar,
        Event,
        EventEngine,
        EventType,
        ExecutionContext,
        Instrument,
        Order,
        OrderRequest,
        OrderSide,
        OrderStatus,
        OrderType,
        PermissionScope,
        Position,
        RiskDecision,
        Signal,
        Tick,
        Trade,
        can_transition,
        transition_order,
    ]

    assert all(item is not None for item in exported)
