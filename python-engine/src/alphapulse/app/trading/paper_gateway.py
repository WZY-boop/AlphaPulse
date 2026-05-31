from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from alphapulse.domain.trading.enums import OrderSide, OrderStatus, OrderType
from alphapulse.domain.trading.models import Bar, Order, OrderRequest, Trade
from alphapulse.domain.trading.order_state import transition_order

Clock = Callable[[], datetime]
DEFAULT_COMMISSION_RATE = Decimal("0.0003")
DEFAULT_STAMP_TAX_RATE = Decimal("0.001")
DEFAULT_TRANSFER_FEE_RATE = Decimal("0.00002")
DEFAULT_SLIPPAGE_RATE = Decimal("0.001")


@dataclass(frozen=True)
class PaperExecution:
    accepted_order: Order
    filled_order: Order | None
    trade: Trade | None

    @property
    def orders(self) -> tuple[Order, ...]:
        if self.filled_order is None:
            return (self.accepted_order,)
        return (self.accepted_order, self.filled_order)


class PaperGateway:
    """Deterministic next-bar paper execution gateway."""

    def __init__(
        self,
        *,
        clock: Clock | None = None,
        cost_config: object | None = None,
        slippage_rate: Decimal | None = None,
        commission_rate: Decimal | None = None,
        stamp_tax_rate: Decimal | None = None,
        transfer_fee_rate: Decimal | None = None,
    ) -> None:
        self._clock = clock or (lambda: datetime.now(UTC))
        self._slippage_rate = self._decimal_or_config(
            slippage_rate,
            cost_config,
            "slippage_rate",
            DEFAULT_SLIPPAGE_RATE,
        )
        self._commission_rate = self._decimal_or_config(
            commission_rate,
            cost_config,
            "commission_rate",
            DEFAULT_COMMISSION_RATE,
        )
        self._stamp_tax_rate = self._decimal_or_config(
            stamp_tax_rate,
            cost_config,
            "stamp_tax_rate",
            DEFAULT_STAMP_TAX_RATE,
        )
        self._transfer_fee_rate = self._decimal_or_default(
            transfer_fee_rate,
            self._config_decimal(cost_config, "transfer_fee_rate", DEFAULT_TRANSFER_FEE_RATE),
        )

    def submit_order(self, order_request: OrderRequest, next_bar: Bar) -> PaperExecution:
        self._ensure_matching_symbol(order_request, next_bar)
        accepted_order = self._accepted_order(order_request)
        fill_price = self._resolve_fill_price(order_request, next_bar)
        if fill_price is None:
            return PaperExecution(accepted_order=accepted_order, filled_order=None, trade=None)

        filled_order = transition_order(
            accepted_order.model_copy(
                update={
                    "filled_quantity": order_request.quantity,
                    "average_fill_price": fill_price,
                }
            ),
            OrderStatus.FILLED,
            self._clock(),
        )
        trade = Trade(
            trade_id=f"paper-trade-{order_request.request_id}",
            order_id=filled_order.order_id,
            symbol=order_request.symbol,
            side=order_request.side,
            price=fill_price,
            quantity=order_request.quantity,
            traded_at=self._clock(),
            commission=self._commission(order_request.side, fill_price, order_request.quantity),
            tax=self._tax(order_request.side, fill_price, order_request.quantity),
            context=order_request.context,
        )
        return PaperExecution(accepted_order=accepted_order, filled_order=filled_order, trade=trade)

    def estimate_cash_required(self, order_request: OrderRequest, next_bar: Bar) -> Decimal:
        self._ensure_matching_symbol(order_request, next_bar)
        if order_request.side is OrderSide.SELL:
            return Decimal("0")

        fill_price = self._resolve_fill_price(order_request, next_bar)
        if fill_price is None:
            return Decimal("0")
        return (
            fill_price * order_request.quantity
            + self._commission(order_request.side, fill_price, order_request.quantity)
            + self._tax(order_request.side, fill_price, order_request.quantity)
        )

    @staticmethod
    def _decimal_or_default(value: Decimal | None, default: Decimal) -> Decimal:
        if value is not None:
            return value
        return default

    @classmethod
    def _decimal_or_config(
        cls,
        value: Decimal | None,
        config: object | None,
        field_name: str,
        default: Decimal,
    ) -> Decimal:
        if value is not None:
            return value
        return cls._config_decimal(config, field_name, default)

    @staticmethod
    def _config_decimal(config: object | None, field_name: str, default: Decimal) -> Decimal:
        if config is None:
            return default
        return Decimal(str(getattr(config, field_name, default)))

    @staticmethod
    def _ensure_matching_symbol(order_request: OrderRequest, next_bar: Bar) -> None:
        if order_request.symbol != next_bar.symbol:
            raise ValueError("next_bar symbol must match order_request symbol")

    def _accepted_order(self, order_request: OrderRequest) -> Order:
        created = Order(
            order_id=f"paper-order-{order_request.request_id}",
            request_id=order_request.request_id,
            symbol=order_request.symbol,
            side=order_request.side,
            order_type=order_request.order_type,
            status=OrderStatus.CREATED,
            quantity=order_request.quantity,
            price=order_request.price,
            context=order_request.context,
        )
        risk_checking = transition_order(created, OrderStatus.RISK_CHECKING, self._clock())
        submitting = transition_order(risk_checking, OrderStatus.SUBMITTING, self._clock())
        return transition_order(submitting, OrderStatus.ACCEPTED, self._clock())

    def _resolve_fill_price(self, order_request: OrderRequest, next_bar: Bar) -> Decimal | None:
        if order_request.order_type is OrderType.MARKET:
            return self._apply_slippage(next_bar.open, order_request.side)

        if order_request.price is None:
            raise ValueError("limit orders require price")

        if order_request.side is OrderSide.BUY:
            if next_bar.low > order_request.price:
                return None
            buy_price = self._apply_slippage(
                min(order_request.price, next_bar.open),
                order_request.side,
            )
            return min(buy_price, order_request.price)

        if next_bar.high < order_request.price:
            return None
        sell_price = self._apply_slippage(
            max(order_request.price, next_bar.open),
            order_request.side,
        )
        return max(sell_price, order_request.price)

    def _apply_slippage(self, price: Decimal, side: OrderSide) -> Decimal:
        if side is OrderSide.BUY:
            return price * (Decimal("1") + self._slippage_rate)
        return price * (Decimal("1") - self._slippage_rate)

    def _commission(self, side: OrderSide, price: Decimal, quantity: int) -> Decimal:
        del side
        amount = price * quantity
        return amount * (self._commission_rate + self._transfer_fee_rate)

    def _tax(self, side: OrderSide, price: Decimal, quantity: int) -> Decimal:
        if side is OrderSide.BUY:
            return Decimal("0")
        return price * quantity * self._stamp_tax_rate
