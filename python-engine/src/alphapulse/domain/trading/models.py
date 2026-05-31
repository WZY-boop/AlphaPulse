from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator

from alphapulse.domain.trading.context import ExecutionContext
from alphapulse.domain.trading.enums import (
    AssetClass,
    OrderSide,
    OrderStatus,
    OrderType,
    RiskDecisionStatus,
)


def _require_timezone_aware(value: datetime, field_name: str) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")
    return value


class Instrument(BaseModel):
    model_config = ConfigDict(frozen=True)

    symbol: str
    exchange: str
    asset_class: AssetClass = AssetClass.STOCK
    tick_size: Decimal = Field(default=Decimal("0.01"), gt=Decimal("0"))
    lot_size: int = Field(default=100, gt=0)
    trading_calendar: str = "CN_A_SHARE"


class Bar(BaseModel):
    model_config = ConfigDict(frozen=True)

    symbol: str
    date: date
    open: Decimal = Field(gt=Decimal("0"))
    high: Decimal = Field(gt=Decimal("0"))
    low: Decimal = Field(gt=Decimal("0"))
    close: Decimal = Field(gt=Decimal("0"))
    volume: int = Field(ge=0)

    @model_validator(mode="after")
    def _ohlc_must_be_consistent(self) -> Self:
        if self.high < max(self.open, self.close, self.low):
            raise ValueError("high must be greater than or equal to open, close, and low")
        if self.low > min(self.open, self.close, self.high):
            raise ValueError("low must be less than or equal to open, close, and high")
        return self


class Tick(BaseModel):
    model_config = ConfigDict(frozen=True)

    symbol: str
    timestamp: datetime
    last_price: Decimal = Field(gt=Decimal("0"))
    volume: int = Field(ge=0)
    bid_price: Decimal | None = None
    ask_price: Decimal | None = None

    @field_validator("timestamp")
    @classmethod
    def _timestamp_must_be_timezone_aware(cls, value: datetime) -> datetime:
        return _require_timezone_aware(value, "timestamp")


class Signal(BaseModel):
    model_config = ConfigDict(frozen=True)

    signal_id: str
    symbol: str
    side: OrderSide
    strength: Decimal = Field(ge=Decimal("0"), le=Decimal("1"))
    generated_at: datetime
    source: str
    context: ExecutionContext

    @field_validator("generated_at")
    @classmethod
    def _generated_at_must_be_timezone_aware(cls, value: datetime) -> datetime:
        return _require_timezone_aware(value, "generated_at")


class OrderRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    request_id: str
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: int = Field(gt=0)
    price: Decimal | None = None
    context: ExecutionContext

    @model_validator(mode="after")
    def _price_must_match_order_type(self) -> Self:
        if self.price is not None and self.price <= Decimal("0"):
            raise ValueError("price must be positive when provided")
        if self.order_type is OrderType.LIMIT and self.price is None:
            raise ValueError("limit orders require price")
        return self


class Order(BaseModel):
    model_config = ConfigDict(frozen=True)

    order_id: str
    request_id: str
    symbol: str
    side: OrderSide
    order_type: OrderType
    status: OrderStatus
    quantity: int = Field(gt=0)
    filled_quantity: int = Field(default=0, ge=0)
    price: Decimal | None = None
    average_fill_price: Decimal | None = Field(default=None, gt=Decimal("0"))
    context: ExecutionContext

    @model_validator(mode="after")
    def _filled_quantity_cannot_exceed_quantity(self) -> Self:
        if self.price is not None and self.price <= Decimal("0"):
            raise ValueError("price must be positive when provided")
        if self.filled_quantity > self.quantity:
            raise ValueError("filled_quantity cannot exceed quantity")
        return self


class Trade(BaseModel):
    model_config = ConfigDict(frozen=True)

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
    def _traded_at_must_be_timezone_aware(cls, value: datetime) -> datetime:
        return _require_timezone_aware(value, "traded_at")

    @computed_field
    def turnover(self) -> Decimal:
        return self.price * self.quantity


class Position(BaseModel):
    model_config = ConfigDict(frozen=True)

    account_id: str
    symbol: str
    quantity: int = Field(ge=0)
    available_quantity: int = Field(ge=0)
    average_price: Decimal = Field(ge=Decimal("0"))
    last_price: Decimal = Field(ge=Decimal("0"))
    unrealized_pnl: Decimal

    @model_validator(mode="after")
    def _available_quantity_cannot_exceed_quantity(self) -> Self:
        if self.available_quantity > self.quantity:
            raise ValueError("available_quantity cannot exceed quantity")
        return self

    @computed_field
    def market_value(self) -> Decimal:
        return self.last_price * self.quantity


class Account(BaseModel):
    model_config = ConfigDict(frozen=True)

    account_id: str
    cash: Decimal = Field(ge=Decimal("0"))
    frozen_cash: Decimal = Field(ge=Decimal("0"))
    equity: Decimal = Field(ge=Decimal("0"))
    realized_pnl: Decimal
    unrealized_pnl: Decimal

    @model_validator(mode="after")
    def _frozen_cash_cannot_exceed_cash(self) -> Self:
        if self.frozen_cash > self.cash:
            raise ValueError("frozen_cash cannot exceed cash")
        return self

    @computed_field
    def available_cash(self) -> Decimal:
        return self.cash - self.frozen_cash


class RiskDecision(BaseModel):
    model_config = ConfigDict(frozen=True)

    decision_id: str
    status: RiskDecisionStatus
    rule_id: str
    reason: str
    checked_at: datetime
    context: ExecutionContext

    @field_validator("checked_at")
    @classmethod
    def _checked_at_must_be_timezone_aware(cls, value: datetime) -> datetime:
        return _require_timezone_aware(value, "checked_at")
