from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from alphapulse.domain.trading.enums import OrderSide
from alphapulse.domain.trading.models import Account, Position, Trade


@dataclass(frozen=True)
class PortfolioSnapshot:
    position: Position
    account: Account


class InMemoryPortfolio:
    """Single-account in-memory paper portfolio state."""

    def __init__(self, account: Account, positions: list[Position] | None = None) -> None:
        self._account = account
        self._positions = {position.symbol: position for position in positions or []}

    @property
    def account(self) -> Account:
        return self._account

    def get_position(self, symbol: str) -> Position | None:
        return self._positions.get(symbol)

    def positions(self) -> tuple[Position, ...]:
        return tuple(self._positions.values())

    def apply_trade(self, trade: Trade) -> PortfolioSnapshot:
        current_position = self._positions.get(trade.symbol)
        if trade.side is OrderSide.BUY:
            position = self._apply_buy(trade, current_position)
            cash = self._account.cash - self._turnover(trade) - trade.commission - trade.tax
            realized_pnl = self._account.realized_pnl
        else:
            if current_position is None or current_position.quantity < trade.quantity:
                raise ValueError("sell trade quantity exceeds available long position")
            position = self._apply_sell(trade, current_position)
            cash = self._account.cash + self._turnover(trade) - trade.commission - trade.tax
            realized_pnl = (
                self._account.realized_pnl
                + (trade.price - current_position.average_price) * trade.quantity
                - trade.commission
                - trade.tax
            )

        self._positions[trade.symbol] = position
        self._account = Account(
            account_id=self._account.account_id,
            cash=cash,
            frozen_cash=self._account.frozen_cash,
            equity=cash + self._market_value(),
            realized_pnl=realized_pnl,
            unrealized_pnl=self._unrealized_pnl(),
        )
        return PortfolioSnapshot(position=position, account=self._account)

    def _apply_buy(self, trade: Trade, position: Position | None) -> Position:
        old_quantity = position.quantity if position is not None else 0
        old_average = position.average_price if position is not None else Decimal("0")
        new_quantity = old_quantity + trade.quantity
        new_average = ((old_average * old_quantity) + (trade.price * trade.quantity)) / new_quantity
        unrealized_pnl = (trade.price - new_average) * new_quantity
        return Position(
            account_id=trade.context.account_id or "",
            symbol=trade.symbol,
            quantity=new_quantity,
            available_quantity=new_quantity,
            average_price=new_average,
            last_price=trade.price,
            unrealized_pnl=unrealized_pnl,
        )

    def _apply_sell(self, trade: Trade, position: Position) -> Position:
        new_quantity = position.quantity - trade.quantity
        average_price = position.average_price if new_quantity > 0 else Decimal("0")
        unrealized_pnl = (trade.price - average_price) * new_quantity
        return Position(
            account_id=position.account_id,
            symbol=position.symbol,
            quantity=new_quantity,
            available_quantity=new_quantity,
            average_price=average_price,
            last_price=trade.price,
            unrealized_pnl=unrealized_pnl,
        )

    def _market_value(self) -> Decimal:
        return sum(
            (position.last_price * position.quantity for position in self._positions.values()),
            Decimal("0"),
        )

    def _unrealized_pnl(self) -> Decimal:
        return sum(
            (position.unrealized_pnl for position in self._positions.values()),
            Decimal("0"),
        )

    @staticmethod
    def _turnover(trade: Trade) -> Decimal:
        return trade.price * trade.quantity
