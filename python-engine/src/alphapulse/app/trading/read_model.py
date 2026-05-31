from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import TypeVar

from pydantic import BaseModel

from alphapulse.domain.trading.enums import EventType
from alphapulse.domain.trading.events import Event
from alphapulse.domain.trading.models import Account, Order, Position, Trade

PayloadModel = TypeVar("PayloadModel", bound=BaseModel)


@dataclass(frozen=True)
class OrderTimelinePoint:
    timestamp: datetime
    order: Order


@dataclass(frozen=True)
class TradeTimelinePoint:
    timestamp: datetime
    trade: Trade


@dataclass(frozen=True)
class PositionTimelinePoint:
    timestamp: datetime
    position: Position


@dataclass(frozen=True)
class AccountTimelinePoint:
    timestamp: datetime
    account: Account


@dataclass(frozen=True)
class EquityPoint:
    timestamp: datetime
    equity: Decimal


@dataclass(frozen=True)
class KernelBacktestResult:
    orders: tuple[OrderTimelinePoint, ...]
    trades: tuple[TradeTimelinePoint, ...]
    position_timeline: tuple[PositionTimelinePoint, ...]
    account_timeline: tuple[AccountTimelinePoint, ...]
    equity_curve: tuple[EquityPoint, ...]
    final_account: Account | None
    final_positions: tuple[Position, ...]


class KernelBacktestResultBuilder:
    """Builds a stable read model from trading-kernel events."""

    def build(self, events: Iterable[Event]) -> KernelBacktestResult:
        orders: list[OrderTimelinePoint] = []
        trades: list[TradeTimelinePoint] = []
        position_timeline: list[PositionTimelinePoint] = []
        account_timeline: list[AccountTimelinePoint] = []
        equity_curve: list[EquityPoint] = []
        latest_positions: dict[str, Position] = {}

        for event in events:
            if event.type is EventType.ORDER:
                orders.append(
                    OrderTimelinePoint(
                        timestamp=event.timestamp,
                        order=_payload_as(event, "order", Order),
                    )
                )
            elif event.type is EventType.TRADE:
                trades.append(
                    TradeTimelinePoint(
                        timestamp=event.timestamp,
                        trade=_payload_as(event, "trade", Trade),
                    )
                )
            elif event.type is EventType.POSITION:
                position = _payload_as(event, "position", Position)
                latest_positions[position.symbol] = position
                position_timeline.append(
                    PositionTimelinePoint(timestamp=event.timestamp, position=position)
                )
            elif event.type is EventType.ACCOUNT:
                account = _payload_as(event, "account", Account)
                account_timeline.append(
                    AccountTimelinePoint(timestamp=event.timestamp, account=account)
                )
                equity_curve.append(EquityPoint(timestamp=event.timestamp, equity=account.equity))

        return KernelBacktestResult(
            orders=tuple(orders),
            trades=tuple(trades),
            position_timeline=tuple(position_timeline),
            account_timeline=tuple(account_timeline),
            equity_curve=tuple(equity_curve),
            final_account=account_timeline[-1].account if account_timeline else None,
            final_positions=tuple(latest_positions[symbol] for symbol in sorted(latest_positions)),
        )


def _payload_as(event: Event, key: str, model: type[PayloadModel]) -> PayloadModel:
    value = event.payload.get(key)
    if isinstance(value, model):
        return value
    return model.model_validate(value)
