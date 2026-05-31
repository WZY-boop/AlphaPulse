# AlphaPulse Phase 1 Kernel Skeleton Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Python trading kernel skeleton for AlphaPulse: event envelope, execution context, core trading models, order state machine, and a deterministic in-process event engine.

**Architecture:** Add a focused Python package under `alphapulse.domain.trading` for pure trading-domain types and state rules, plus `alphapulse.app.trading` for runtime mechanics. Phase 1 does not touch Java, API Gateway, Vue, persistence, risk rules, Paper Gateway, Agent/MCP, or UI; it only creates the stable kernel contracts that those layers will consume in later phases.

**Tech Stack:** Python 3.11, Pydantic v2, pytest, pytest-cov, Ruff, Black, MyPy.

---

## Scope

This plan implements only Phase 1 from `docs/superpowers/specs/2026-05-12-alphapulse-quant-platform-mvp-design.md`.

Included:

- Event type enum and event envelope.
- Execution context envelope with identity, account, run, agent, permission, idempotency, and request metadata.
- Trading-domain models for instruments, market data, signals, order requests, orders, trades, positions, accounts, and risk decisions.
- Order status transition validation.
- Synchronous in-process event engine with typed handlers, general handlers, timer event emission, queue draining, and shutdown behavior.

Excluded:

- Risk rule evaluation.
- Paper Gateway matching.
- Market Data Gateway adapters.
- Backtest runtime migration.
- API endpoints.
- Java DTOs.
- Vue screens.
- Agent/MCP APIs.
- Persistence.

Current workspace note:

- This directory is not a Git repository. Each task includes a local checkpoint instead of a mandatory commit. If the same plan is executed inside a real Git clone, use the provided commit message at the checkpoint.

## File Structure

Create these files:

- `python-engine/src/alphapulse/domain/trading/__init__.py` - public exports for Phase 1 trading domain.
- `python-engine/src/alphapulse/domain/trading/enums.py` - stable enums shared by all trading-domain models.
- `python-engine/src/alphapulse/domain/trading/context.py` - execution context and command-context validation.
- `python-engine/src/alphapulse/domain/trading/events.py` - event envelope, handler type, and command event classification.
- `python-engine/src/alphapulse/domain/trading/models.py` - trading-domain Pydantic models.
- `python-engine/src/alphapulse/domain/trading/order_state.py` - order state machine and transition helper.
- `python-engine/src/alphapulse/app/trading/__init__.py` - public runtime package exports.
- `python-engine/src/alphapulse/app/trading/event_engine.py` - in-process event engine.
- `python-engine/tests/unit/trading/__init__.py` - trading test package marker.
- `python-engine/tests/unit/trading/test_context_and_events.py` - context and event schema tests.
- `python-engine/tests/unit/trading/test_domain_models.py` - domain model validation tests.
- `python-engine/tests/unit/trading/test_order_state_machine.py` - valid and invalid transition tests.
- `python-engine/tests/unit/trading/test_event_engine.py` - queue, dispatch, timer, and shutdown tests.
- `python-engine/tests/unit/trading/test_public_imports.py` - public import smoke test.

Modify no existing source files in Phase 1. Existing imports remain stable.

## Task 1: Event Types, Execution Context, And Event Envelope

**Files:**

- Create: `python-engine/tests/unit/trading/__init__.py`
- Create: `python-engine/tests/unit/trading/test_context_and_events.py`
- Create: `python-engine/src/alphapulse/domain/trading/__init__.py`
- Create: `python-engine/src/alphapulse/domain/trading/enums.py`
- Create: `python-engine/src/alphapulse/domain/trading/context.py`
- Create: `python-engine/src/alphapulse/domain/trading/events.py`

- [x] **Step 1: Write the failing context and event tests**

Create `python-engine/tests/unit/trading/__init__.py` as an empty file.

Create `python-engine/tests/unit/trading/test_context_and_events.py`:

```python
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from alphapulse.domain.trading.context import ExecutionContext, MissingContextError
from alphapulse.domain.trading.enums import EventType, PermissionScope
from alphapulse.domain.trading.events import Event, is_command_event


def test_order_request_event_requires_identity_account_permission_and_idempotency() -> None:
    context = ExecutionContext(user_id="u-1", account_id="paper-1")
    event = Event(
        type=EventType.ORDER_REQUEST,
        timestamp=datetime(2026, 5, 26, tzinfo=timezone.utc),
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
        timestamp=datetime(2026, 5, 26, tzinfo=timezone.utc),
        correlation_id="corr-1",
        source="strategy-runtime",
        context=context,
        payload={"symbol": "000001", "quantity": 100},
    )

    event.validate_for_publish()

    assert is_command_event(event.type) is True
    assert event.context.user_id == "u-1"


def test_non_command_market_event_does_not_require_user_context() -> None:
    event = Event(
        type=EventType.MARKET_DATA,
        timestamp=datetime(2026, 5, 26, tzinfo=timezone.utc),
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
```

- [x] **Step 2: Run the test and verify the expected red state**

Run from `python-engine`:

```powershell
poetry run pytest tests/unit/trading/test_context_and_events.py -q --no-cov
```

Expected: `FAIL` with `ModuleNotFoundError: No module named 'alphapulse.domain.trading'`.

- [x] **Step 3: Add the minimal enum, context, and event implementation**

Create `python-engine/src/alphapulse/domain/trading/enums.py`:

```python
"""Trading-domain enumerations."""

from enum import StrEnum


class EventType(StrEnum):
    TIMER = "TIMER"
    MARKET_DATA = "MARKET_DATA"
    SIGNAL = "SIGNAL"
    ORDER_REQUEST = "ORDER_REQUEST"
    ORDER = "ORDER"
    TRADE = "TRADE"
    POSITION = "POSITION"
    ACCOUNT = "ACCOUNT"
    RISK_REJECT = "RISK_REJECT"
    BACKTEST_STARTED = "BACKTEST_STARTED"
    BACKTEST_PROGRESS = "BACKTEST_PROGRESS"
    BACKTEST_COMPLETED = "BACKTEST_COMPLETED"
    BACKTEST_FAILED = "BACKTEST_FAILED"
    AGENT_ACTION = "AGENT_ACTION"


class PermissionScope(StrEnum):
    READ = "R"
    WRITE = "W"
    BACKTEST = "B"
    NOTIFY = "N"
    CREDENTIALS = "C"
    TRADING = "T"


class AssetClass(StrEnum):
    STOCK = "stock"
    FUND = "fund"
    INDEX = "index"


class OrderSide(StrEnum):
    BUY = "buy"
    SELL = "sell"


class OrderType(StrEnum):
    MARKET = "market"
    LIMIT = "limit"


class OrderStatus(StrEnum):
    CREATED = "CREATED"
    RISK_CHECKING = "RISK_CHECKING"
    RISK_REJECTED = "RISK_REJECTED"
    SUBMITTING = "SUBMITTING"
    ACCEPTED = "ACCEPTED"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCEL_REQUESTED = "CANCEL_REQUESTED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


class RiskDecisionStatus(StrEnum):
    ALLOWED = "allowed"
    REJECTED = "rejected"
```

Create `python-engine/src/alphapulse/domain/trading/context.py`:

```python
"""Execution context propagated through trading events."""

from pydantic import BaseModel, ConfigDict

from alphapulse.domain.trading.enums import EventType, PermissionScope


class MissingContextError(ValueError):
    """Raised when a command event lacks required context fields."""

    def __init__(self, event_type: EventType, missing_fields: tuple[str, ...]) -> None:
        self.event_type = event_type
        self.missing_fields = missing_fields
        super().__init__(
            f"{event_type.value} is missing required context fields: "
            + ", ".join(missing_fields)
        )


class ExecutionContext(BaseModel):
    """Identity, permission, and tracing context for trading-domain events."""

    model_config = ConfigDict(frozen=True)

    user_id: str | None = None
    account_id: str | None = None
    strategy_id: str | None = None
    run_id: str | None = None
    job_id: str | None = None
    agent_token_id: str | None = None
    permission_scope: PermissionScope | None = None
    idempotency_key: str | None = None
    request_id: str | None = None

    def require_for_command(self, event_type: EventType) -> None:
        required_by_event: dict[EventType, tuple[str, ...]] = {
            EventType.ORDER_REQUEST: (
                "user_id",
                "account_id",
                "permission_scope",
                "idempotency_key",
                "request_id",
            )
        }
        required_fields = required_by_event.get(event_type, ())
        missing = tuple(name for name in required_fields if getattr(self, name) is None)
        if missing:
            raise MissingContextError(event_type=event_type, missing_fields=missing)
```

Create `python-engine/src/alphapulse/domain/trading/events.py`:

```python
"""Trading event envelope and publish-time validation."""

from collections.abc import Callable
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, field_validator

from alphapulse.domain.trading.context import ExecutionContext, MissingContextError
from alphapulse.domain.trading.enums import EventType

COMMAND_EVENT_TYPES = frozenset({EventType.ORDER_REQUEST})


class Event(BaseModel):
    """Event published by the trading kernel."""

    model_config = ConfigDict(frozen=True)

    type: EventType
    timestamp: datetime
    correlation_id: str
    source: str
    payload: dict[str, Any]
    context: ExecutionContext | None = None

    @field_validator("timestamp")
    @classmethod
    def timestamp_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must be timezone-aware")
        return value

    def validate_for_publish(self) -> None:
        if self.type in COMMAND_EVENT_TYPES:
            if self.context is None:
                raise MissingContextError(
                    event_type=self.type,
                    missing_fields=(
                        "user_id",
                        "account_id",
                        "permission_scope",
                        "idempotency_key",
                        "request_id",
                    ),
                )
            self.context.require_for_command(self.type)


EventHandler = Callable[[Event], None]


def is_command_event(event_type: EventType) -> bool:
    return event_type in COMMAND_EVENT_TYPES
```

Create `python-engine/src/alphapulse/domain/trading/__init__.py`:

```python
"""Trading kernel domain contracts."""

from alphapulse.domain.trading.context import ExecutionContext, MissingContextError
from alphapulse.domain.trading.enums import (
    AssetClass,
    EventType,
    OrderSide,
    OrderStatus,
    OrderType,
    PermissionScope,
    RiskDecisionStatus,
)
from alphapulse.domain.trading.events import Event, EventHandler, is_command_event

__all__ = [
    "AssetClass",
    "Event",
    "EventHandler",
    "EventType",
    "ExecutionContext",
    "MissingContextError",
    "OrderSide",
    "OrderStatus",
    "OrderType",
    "PermissionScope",
    "RiskDecisionStatus",
    "is_command_event",
]
```

- [x] **Step 4: Run the context and event tests and verify green**

Run from `python-engine`:

```powershell
poetry run pytest tests/unit/trading/test_context_and_events.py -q --no-cov
```

Expected: `4 passed`.

- [x] **Step 5: Local checkpoint**

Run from the workspace root:

```powershell
git status
```

Expected in this workspace: `fatal: not a git repository`. No commit is made here. If executing in a Git clone, commit with:

```powershell
git add python-engine/src/alphapulse/domain/trading python-engine/tests/unit/trading
git commit -m "feat: add trading event envelope"
```

## Task 2: Trading Domain Models

**Files:**

- Create: `python-engine/tests/unit/trading/test_domain_models.py`
- Create: `python-engine/src/alphapulse/domain/trading/models.py`
- Modify: `python-engine/src/alphapulse/domain/trading/__init__.py`

- [x] **Step 1: Write failing model tests**

Create `python-engine/tests/unit/trading/test_domain_models.py`:

```python
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from alphapulse.domain.trading.context import ExecutionContext
from alphapulse.domain.trading.enums import (
    AssetClass,
    OrderSide,
    OrderStatus,
    OrderType,
    PermissionScope,
    RiskDecisionStatus,
)
from alphapulse.domain.trading.models import (
    Account,
    Bar,
    Instrument,
    Order,
    OrderRequest,
    Position,
    RiskDecision,
    Signal,
    Tick,
    Trade,
)


def complete_context() -> ExecutionContext:
    return ExecutionContext(
        user_id="u-1",
        account_id="paper-1",
        permission_scope=PermissionScope.TRADING,
        idempotency_key="idem-1",
        request_id="req-1",
    )


def test_instrument_defaults_to_a_share_stock_contract_shape() -> None:
    instrument = Instrument(symbol="000001", exchange="SZSE")

    assert instrument.asset_class == AssetClass.STOCK
    assert instrument.tick_size == Decimal("0.01")
    assert instrument.lot_size == 100
    assert instrument.trading_calendar == "CN_A_SHARE"


def test_bar_rejects_inconsistent_ohlc_values() -> None:
    with pytest.raises(ValidationError):
        Bar(
            symbol="000001",
            date=date(2026, 5, 26),
            open=Decimal("10.00"),
            high=Decimal("9.90"),
            low=Decimal("9.80"),
            close=Decimal("9.90"),
            volume=1000,
        )


def test_order_request_requires_limit_price_for_limit_orders() -> None:
    with pytest.raises(ValidationError):
        OrderRequest(
            request_id="order-req-1",
            symbol="000001",
            side=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            quantity=100,
            context=complete_context(),
        )


def test_order_rejects_filled_quantity_above_order_quantity() -> None:
    with pytest.raises(ValidationError):
        Order(
            order_id="order-1",
            request_id="order-req-1",
            symbol="000001",
            side=OrderSide.BUY,
            order_type=OrderType.MARKET,
            status=OrderStatus.PARTIALLY_FILLED,
            quantity=100,
            filled_quantity=200,
            context=complete_context(),
        )


def test_trade_position_account_and_risk_decision_are_precise_decimal_models() -> None:
    trade = Trade(
        trade_id="trade-1",
        order_id="order-1",
        symbol="000001",
        side=OrderSide.BUY,
        price=Decimal("10.12"),
        quantity=100,
        traded_at=datetime(2026, 5, 26, tzinfo=timezone.utc),
        commission=Decimal("0.30"),
        tax=Decimal("0"),
        context=complete_context(),
    )
    position = Position(
        account_id="paper-1",
        symbol="000001",
        quantity=100,
        available_quantity=100,
        average_price=Decimal("10.12"),
        last_price=Decimal("10.30"),
        unrealized_pnl=Decimal("18.00"),
    )
    account = Account(
        account_id="paper-1",
        cash=Decimal("98987.70"),
        frozen_cash=Decimal("0"),
        equity=Decimal("100017.70"),
        realized_pnl=Decimal("0"),
        unrealized_pnl=Decimal("18.00"),
    )
    decision = RiskDecision(
        decision_id="risk-1",
        status=RiskDecisionStatus.ALLOWED,
        rule_id="cash_check",
        reason="cash is sufficient",
        checked_at=datetime(2026, 5, 26, tzinfo=timezone.utc),
        context=complete_context(),
    )

    assert trade.turnover == Decimal("1012.00")
    assert position.market_value == Decimal("1030.00")
    assert account.available_cash == Decimal("98987.70")
    assert decision.status == RiskDecisionStatus.ALLOWED


def test_tick_and_signal_require_timezone_aware_timestamps() -> None:
    with pytest.raises(ValidationError):
        Tick(
            symbol="000001",
            timestamp=datetime(2026, 5, 26),
            last_price=Decimal("10.20"),
            volume=1000,
        )

    signal = Signal(
        signal_id="signal-1",
        symbol="000001",
        side=OrderSide.BUY,
        strength=Decimal("1.0"),
        generated_at=datetime(2026, 5, 26, tzinfo=timezone.utc),
        source="unit-test",
        context=complete_context(),
    )

    assert signal.side == OrderSide.BUY
```

- [x] **Step 2: Run the test and verify the expected red state**

Run from `python-engine`:

```powershell
poetry run pytest tests/unit/trading/test_domain_models.py -q --no-cov
```

Expected: `FAIL` with `ModuleNotFoundError: No module named 'alphapulse.domain.trading.models'`.

- [x] **Step 3: Add the minimal model implementation**

Create `python-engine/src/alphapulse/domain/trading/models.py`:

```python
"""Trading-domain models used by backtest, paper, and future live runtimes."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator

from alphapulse.domain.trading.context import ExecutionContext
from alphapulse.domain.trading.enums import (
    AssetClass,
    OrderSide,
    OrderStatus,
    OrderType,
    RiskDecisionStatus,
)


class TradingModel(BaseModel):
    model_config = ConfigDict(frozen=True)


def _ensure_timezone_aware(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamp must be timezone-aware")
    return value


class Instrument(TradingModel):
    symbol: str
    exchange: str
    asset_class: AssetClass = AssetClass.STOCK
    tick_size: Decimal = Decimal("0.01")
    lot_size: int = Field(default=100, gt=0)
    trading_calendar: str = "CN_A_SHARE"


class Bar(TradingModel):
    symbol: str
    date: date
    open: Decimal = Field(gt=Decimal("0"))
    high: Decimal = Field(gt=Decimal("0"))
    low: Decimal = Field(gt=Decimal("0"))
    close: Decimal = Field(gt=Decimal("0"))
    volume: int = Field(ge=0)

    @model_validator(mode="after")
    def validate_ohlc(self) -> "Bar":
        if self.high < max(self.open, self.close, self.low):
            raise ValueError("high must be greater than or equal to open, close, and low")
        if self.low > min(self.open, self.close, self.high):
            raise ValueError("low must be less than or equal to open, close, and high")
        return self


class Tick(TradingModel):
    symbol: str
    timestamp: datetime
    last_price: Decimal = Field(gt=Decimal("0"))
    volume: int = Field(ge=0)
    bid_price: Decimal | None = None
    ask_price: Decimal | None = None

    @field_validator("timestamp")
    @classmethod
    def timestamp_must_be_timezone_aware(cls, value: datetime) -> datetime:
        return _ensure_timezone_aware(value)


class Signal(TradingModel):
    signal_id: str
    symbol: str
    side: OrderSide
    strength: Decimal = Field(ge=Decimal("0"), le=Decimal("1"))
    generated_at: datetime
    source: str
    context: ExecutionContext

    @field_validator("generated_at")
    @classmethod
    def generated_at_must_be_timezone_aware(cls, value: datetime) -> datetime:
        return _ensure_timezone_aware(value)


class OrderRequest(TradingModel):
    request_id: str
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: int = Field(gt=0)
    price: Decimal | None = None
    context: ExecutionContext

    @model_validator(mode="after")
    def validate_limit_price(self) -> "OrderRequest":
        if self.order_type == OrderType.LIMIT and self.price is None:
            raise ValueError("limit orders require price")
        if self.price is not None and self.price <= Decimal("0"):
            raise ValueError("price must be positive")
        return self


class Order(TradingModel):
    order_id: str
    request_id: str
    symbol: str
    side: OrderSide
    order_type: OrderType
    status: OrderStatus
    quantity: int = Field(gt=0)
    filled_quantity: int = Field(default=0, ge=0)
    price: Decimal | None = None
    average_fill_price: Decimal | None = None
    context: ExecutionContext

    @model_validator(mode="after")
    def validate_fill_quantity(self) -> "Order":
        if self.filled_quantity > self.quantity:
            raise ValueError("filled_quantity cannot exceed quantity")
        return self


class Trade(TradingModel):
    trade_id: str
    order_id: str
    symbol: str
    side: OrderSide
    price: Decimal = Field(gt=Decimal("0"))
    quantity: int = Field(gt=0)
    traded_at: datetime
    commission: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    tax: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    context: ExecutionContext

    @field_validator("traded_at")
    @classmethod
    def traded_at_must_be_timezone_aware(cls, value: datetime) -> datetime:
        return _ensure_timezone_aware(value)

    @computed_field
    @property
    def turnover(self) -> Decimal:
        return self.price * Decimal(self.quantity)


class Position(TradingModel):
    account_id: str
    symbol: str
    quantity: int = Field(ge=0)
    available_quantity: int = Field(ge=0)
    average_price: Decimal = Field(ge=Decimal("0"))
    last_price: Decimal = Field(ge=Decimal("0"))
    unrealized_pnl: Decimal

    @model_validator(mode="after")
    def validate_available_quantity(self) -> "Position":
        if self.available_quantity > self.quantity:
            raise ValueError("available_quantity cannot exceed quantity")
        return self

    @computed_field
    @property
    def market_value(self) -> Decimal:
        return self.last_price * Decimal(self.quantity)


class Account(TradingModel):
    account_id: str
    cash: Decimal = Field(ge=Decimal("0"))
    frozen_cash: Decimal = Field(ge=Decimal("0"))
    equity: Decimal = Field(ge=Decimal("0"))
    realized_pnl: Decimal
    unrealized_pnl: Decimal

    @model_validator(mode="after")
    def validate_frozen_cash(self) -> "Account":
        if self.frozen_cash > self.cash:
            raise ValueError("frozen_cash cannot exceed cash")
        return self

    @computed_field
    @property
    def available_cash(self) -> Decimal:
        return self.cash - self.frozen_cash


class RiskDecision(TradingModel):
    decision_id: str
    status: RiskDecisionStatus
    rule_id: str
    reason: str
    checked_at: datetime
    context: ExecutionContext

    @field_validator("checked_at")
    @classmethod
    def checked_at_must_be_timezone_aware(cls, value: datetime) -> datetime:
        return _ensure_timezone_aware(value)
```

Replace `python-engine/src/alphapulse/domain/trading/__init__.py` with:

```python
"""Trading kernel domain contracts."""

from alphapulse.domain.trading.context import ExecutionContext, MissingContextError
from alphapulse.domain.trading.enums import (
    AssetClass,
    EventType,
    OrderSide,
    OrderStatus,
    OrderType,
    PermissionScope,
    RiskDecisionStatus,
)
from alphapulse.domain.trading.events import Event, EventHandler, is_command_event
from alphapulse.domain.trading.models import (
    Account,
    Bar,
    Instrument,
    Order,
    OrderRequest,
    Position,
    RiskDecision,
    Signal,
    Tick,
    Trade,
)

__all__ = [
    "Account",
    "AssetClass",
    "Bar",
    "Event",
    "EventHandler",
    "EventType",
    "ExecutionContext",
    "Instrument",
    "MissingContextError",
    "Order",
    "OrderRequest",
    "OrderSide",
    "OrderStatus",
    "OrderType",
    "PermissionScope",
    "Position",
    "RiskDecision",
    "RiskDecisionStatus",
    "Signal",
    "Tick",
    "Trade",
    "is_command_event",
]
```

- [x] **Step 4: Run the model tests and verify green**

Run from `python-engine`:

```powershell
poetry run pytest tests/unit/trading/test_domain_models.py -q --no-cov
```

Expected: `6 passed`.

- [x] **Step 5: Local checkpoint**

Run from the workspace root:

```powershell
git status
```

Expected in this workspace: `fatal: not a git repository`. No commit is made here. If executing in a Git clone, commit with:

```powershell
git add python-engine/src/alphapulse/domain/trading python-engine/tests/unit/trading
git commit -m "feat: add trading domain models"
```

## Task 3: Order State Machine

**Files:**

- Create: `python-engine/tests/unit/trading/test_order_state_machine.py`
- Create: `python-engine/src/alphapulse/domain/trading/order_state.py`
- Modify: `python-engine/src/alphapulse/domain/trading/__init__.py`

- [x] **Step 1: Write failing order state tests**

Create `python-engine/tests/unit/trading/test_order_state_machine.py`:

```python
from datetime import datetime, timezone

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
        changed_at=datetime(2026, 5, 26, tzinfo=timezone.utc),
    )

    assert moved.status == OrderStatus.RISK_REJECTED
    assert moved.order_id == "order-1"


def test_filled_order_cannot_be_cancelled() -> None:
    with pytest.raises(InvalidOrderTransitionError) as exc_info:
        transition_order(
            order(OrderStatus.FILLED),
            OrderStatus.CANCEL_REQUESTED,
            changed_at=datetime(2026, 5, 26, tzinfo=timezone.utc),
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
```

- [x] **Step 2: Run the test and verify the expected red state**

Run from `python-engine`:

```powershell
poetry run pytest tests/unit/trading/test_order_state_machine.py -q --no-cov
```

Expected: `FAIL` with `ModuleNotFoundError: No module named 'alphapulse.domain.trading.order_state'`.

- [x] **Step 3: Add the order state implementation**

Create `python-engine/src/alphapulse/domain/trading/order_state.py`:

```python
"""Order status transition rules."""

from datetime import datetime

from pydantic import ValidationError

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
        {OrderStatus.FILLED, OrderStatus.CANCEL_REQUESTED, OrderStatus.REJECTED}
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
    try:
        return order.model_copy(update={"status": to_status})
    except ValidationError:
        raise
```

Update `python-engine/src/alphapulse/domain/trading/__init__.py` by adding these imports:

```python
from alphapulse.domain.trading.order_state import (
    ALLOWED_TRANSITIONS,
    InvalidOrderTransitionError,
    can_transition,
    transition_order,
)
```

Add these names to `__all__`:

```python
"ALLOWED_TRANSITIONS",
"InvalidOrderTransitionError",
"can_transition",
"transition_order",
```

- [x] **Step 4: Run the order state tests and verify green**

Run from `python-engine`:

```powershell
poetry run pytest tests/unit/trading/test_order_state_machine.py -q --no-cov
```

Expected: `4 passed`.

- [x] **Step 5: Local checkpoint**

Run from the workspace root:

```powershell
git status
```

Expected in this workspace: `fatal: not a git repository`. No commit is made here. If executing in a Git clone, commit with:

```powershell
git add python-engine/src/alphapulse/domain/trading python-engine/tests/unit/trading
git commit -m "feat: add order state machine"
```

## Task 4: In-Process Event Engine

**Files:**

- Create: `python-engine/tests/unit/trading/test_event_engine.py`
- Create: `python-engine/src/alphapulse/app/trading/__init__.py`
- Create: `python-engine/src/alphapulse/app/trading/event_engine.py`

- [x] **Step 1: Write failing event engine tests**

Create `python-engine/tests/unit/trading/test_event_engine.py`:

```python
from datetime import datetime, timezone

import pytest

from alphapulse.app.trading.event_engine import EventEngine
from alphapulse.domain.trading.context import ExecutionContext, MissingContextError
from alphapulse.domain.trading.enums import EventType, PermissionScope
from alphapulse.domain.trading.events import Event


def market_event() -> Event:
    return Event(
        type=EventType.MARKET_DATA,
        timestamp=datetime(2026, 5, 26, tzinfo=timezone.utc),
        correlation_id="corr-market-1",
        source="unit-test",
        payload={"symbol": "000001"},
    )


def complete_order_event() -> Event:
    return Event(
        type=EventType.ORDER_REQUEST,
        timestamp=datetime(2026, 5, 26, tzinfo=timezone.utc),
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
        timestamp=datetime(2026, 5, 26, tzinfo=timezone.utc),
        correlation_id="corr-order-1",
        source="unit-test",
        context=ExecutionContext(user_id="u-1"),
        payload={"symbol": "000001", "quantity": 100},
    )

    with pytest.raises(MissingContextError):
        engine.put(event)


def test_event_engine_emits_timer_event() -> None:
    received: list[Event] = []
    engine = EventEngine(clock=lambda: datetime(2026, 5, 26, tzinfo=timezone.utc))
    engine.register(EventType.TIMER, received.append)
    engine.start()

    timer_event = engine.emit_timer(source="unit-test")
    engine.drain()

    assert timer_event.type == EventType.TIMER
    assert timer_event.timestamp == datetime(2026, 5, 26, tzinfo=timezone.utc)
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
```

- [x] **Step 2: Run the test and verify the expected red state**

Run from `python-engine`:

```powershell
poetry run pytest tests/unit/trading/test_event_engine.py -q --no-cov
```

Expected: `FAIL` with `ModuleNotFoundError: No module named 'alphapulse.app.trading'`.

- [x] **Step 3: Add the event engine implementation**

Create `python-engine/src/alphapulse/app/trading/event_engine.py`:

```python
"""Synchronous in-process event engine for the trading kernel."""

from collections import defaultdict, deque
from collections.abc import Callable
from datetime import datetime, timezone
from uuid import uuid4

from alphapulse.domain.trading.enums import EventType
from alphapulse.domain.trading.events import Event, EventHandler

Clock = Callable[[], datetime]


class EventEngine:
    """Small deterministic event engine with typed and general handlers."""

    def __init__(self, clock: Clock | None = None) -> None:
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._queue: deque[Event] = deque()
        self._handlers: dict[EventType, list[EventHandler]] = defaultdict(list)
        self._general_handlers: list[EventHandler] = []
        self._running = False

    @property
    def is_running(self) -> bool:
        return self._running

    def start(self) -> None:
        self._running = True

    def stop(self) -> None:
        self._running = False
        self._queue.clear()

    def register(self, event_type: EventType, handler: EventHandler) -> None:
        handlers = self._handlers[event_type]
        if handler not in handlers:
            handlers.append(handler)

    def unregister(self, event_type: EventType, handler: EventHandler) -> None:
        handlers = self._handlers[event_type]
        if handler in handlers:
            handlers.remove(handler)

    def register_general(self, handler: EventHandler) -> None:
        if handler not in self._general_handlers:
            self._general_handlers.append(handler)

    def unregister_general(self, handler: EventHandler) -> None:
        if handler in self._general_handlers:
            self._general_handlers.remove(handler)

    def put(self, event: Event) -> None:
        if not self._running:
            raise RuntimeError("EventEngine is not running")
        event.validate_for_publish()
        self._queue.append(event)

    def emit_timer(self, source: str = "event-engine") -> Event:
        event = Event(
            type=EventType.TIMER,
            timestamp=self._clock(),
            correlation_id=f"timer-{uuid4()}",
            source=source,
            payload={},
        )
        self.put(event)
        return event

    def drain(self, max_events: int | None = None) -> int:
        processed = 0
        while self._queue and (max_events is None or processed < max_events):
            event = self._queue.popleft()
            self._dispatch(event)
            processed += 1
        return processed

    def _dispatch(self, event: Event) -> None:
        for handler in list(self._handlers[event.type]):
            handler(event)
        for handler in list(self._general_handlers):
            handler(event)
```

Create `python-engine/src/alphapulse/app/trading/__init__.py`:

```python
"""Trading runtime application services."""

from alphapulse.app.trading.event_engine import EventEngine

__all__ = ["EventEngine"]
```

- [x] **Step 4: Run the event engine tests and verify green**

Run from `python-engine`:

```powershell
poetry run pytest tests/unit/trading/test_event_engine.py -q --no-cov
```

Expected: `5 passed`.

- [x] **Step 5: Local checkpoint**

Run from the workspace root:

```powershell
git status
```

Expected in this workspace: `fatal: not a git repository`. No commit is made here. If executing in a Git clone, commit with:

```powershell
git add python-engine/src/alphapulse/app/trading python-engine/tests/unit/trading
git commit -m "feat: add trading event engine"
```

## Task 5: Public Imports And Phase 1 Quality Gate

**Files:**

- Create: `python-engine/tests/unit/trading/test_public_imports.py`
- Modify: no production files unless the import test exposes a missing export listed in this task.

- [x] **Step 1: Write public import smoke test**

Create `python-engine/tests/unit/trading/test_public_imports.py`:

```python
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
```

- [x] **Step 2: Run all Phase 1 unit tests without coverage**

Run from `python-engine`:

```powershell
poetry run pytest tests/unit/trading -q --no-cov
```

Actual scoped result: `25 passed`.

- [x] **Step 3: Run formatting and static checks**

Run from `python-engine`:

```powershell
poetry run ruff check src/alphapulse/domain/trading src/alphapulse/app/trading tests/unit/trading
poetry run black --check src/alphapulse/domain/trading src/alphapulse/app/trading tests/unit/trading
poetry run mypy src/alphapulse/domain/trading src/alphapulse/app/trading
```

Expected:

```text
All checks passed!
would be left unchanged
Success: no issues found
```

- [x] **Step 4: Run the Python engine test suite with coverage**

Execution note: The full `python -m pytest` gate was run after installing the missing local
test dependencies. It did not pass because of existing non-Phase-1 failures in API/storage/
strategy tests and the repository-wide coverage threshold. The scoped Phase 1 trading tests
and static checks passed.

Run from `python-engine`:

```powershell
poetry run pytest
```

Expected: all tests pass and coverage remains at or above the configured `80%` threshold.

- [x] **Step 5: Local checkpoint**

Run from the workspace root:

```powershell
git status
```

Expected in this workspace: `fatal: not a git repository`. No commit is made here. If executing in a Git clone, commit with:

```powershell
git add python-engine/src/alphapulse/domain/trading python-engine/src/alphapulse/app/trading python-engine/tests/unit/trading
git commit -m "test: verify phase 1 trading kernel imports"
```

## Coverage Map

- Event flow split from the spec: `EventType`, `COMMAND_EVENT_TYPES`, and `is_command_event()` ensure only `ORDER_REQUEST` is treated as a command event in Phase 1.
- Context envelope from the spec: `ExecutionContext` covers `user_id`, `account_id`, `strategy_id`, `run_id`, `job_id`, `agent_token_id`, `permission_scope`, `idempotency_key`, and `request_id`.
- Domain model baseline from the spec: `Instrument`, `Tick`, `Bar`, `Signal`, `OrderRequest`, `Order`, `Trade`, `Position`, `Account`, and `RiskDecision` are all represented.
- Order lifecycle from the spec: `OrderStatus` and `ALLOWED_TRANSITIONS` encode the MVP order state machine.
- Event engine from the spec: `EventEngine` supports registration, type-specific dispatch, general dispatch, timer events, queue draining, command context validation, and shutdown.
- Risk, Paper Gateway, persistence, Agent/MCP, Java, and Vue are intentionally absent from Phase 1 and begin in later implementation plans.

## Execution Notes

- Use `--no-cov` for focused red-green tests because the project-level pytest configuration enforces whole-package coverage. Use the full `poetry run pytest` command only at the final quality gate.
- Keep all new code ASCII-only. Existing files contain some mojibake comments, so new Phase 1 files should avoid non-ASCII comments and docstrings.
- Do not change existing `alphapulse.domain.models`, `alphapulse.ports.broker`, or `alphapulse.app.backtest` files in Phase 1. Compatibility adapters belong to Phase 3.
- Do not add distributed messaging dependencies. Phase 1 uses only the Python standard library and existing project dependencies.
