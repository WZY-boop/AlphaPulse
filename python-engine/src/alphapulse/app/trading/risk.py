from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal

from alphapulse.domain.trading.enums import OrderSide, PermissionScope, RiskDecisionStatus
from alphapulse.domain.trading.models import Account, OrderRequest, Position, RiskDecision

Clock = Callable[[], datetime]


class RiskPreCheck:
    """Deterministic MVP pre-trade risk checks for paper execution."""

    def __init__(
        self,
        *,
        allowed_symbols: set[str] | None = None,
        max_order_quantity: int | None = None,
        max_order_notional: Decimal | None = None,
        clock: Clock | None = None,
    ) -> None:
        self._allowed_symbols = allowed_symbols
        self._max_order_quantity = max_order_quantity
        self._max_order_notional = max_order_notional
        self._clock = clock or (lambda: datetime.now(UTC))

    def evaluate(
        self,
        order_request: OrderRequest,
        *,
        account: Account,
        position: Position | None,
        reference_price: Decimal,
        estimated_cash_required: Decimal | None = None,
    ) -> RiskDecision:
        if order_request.context.permission_scope is not PermissionScope.TRADING:
            return self._reject(order_request, "permission_scope", "trading permission is required")

        if self._allowed_symbols is not None and order_request.symbol not in self._allowed_symbols:
            return self._reject(order_request, "instrument_allowlist", "symbol is not allowed")

        if (
            self._max_order_quantity is not None
            and order_request.quantity > self._max_order_quantity
        ):
            return self._reject(order_request, "max_order_quantity", "order quantity is too large")

        estimated_notional = reference_price * order_request.quantity
        if self._max_order_notional is not None and estimated_notional > self._max_order_notional:
            return self._reject(order_request, "max_order_notional", "order notional is too large")

        available_cash = account.cash - account.frozen_cash
        required_cash = estimated_cash_required or estimated_notional
        if order_request.side is OrderSide.BUY and available_cash < required_cash:
            return self._reject(order_request, "available_cash", "available cash is insufficient")

        if order_request.side is OrderSide.SELL and (
            position is None or position.available_quantity < order_request.quantity
        ):
            return self._reject(order_request, "long_only", "sell quantity exceeds long position")

        return RiskDecision(
            decision_id=f"risk-{order_request.request_id}",
            status=RiskDecisionStatus.ALLOWED,
            rule_id="paper_precheck",
            reason="paper pre-check passed",
            checked_at=self._clock(),
            context=order_request.context,
        )

    def _reject(self, order_request: OrderRequest, rule_id: str, reason: str) -> RiskDecision:
        return RiskDecision(
            decision_id=f"risk-{order_request.request_id}",
            status=RiskDecisionStatus.REJECTED,
            rule_id=rule_id,
            reason=reason,
            checked_at=self._clock(),
            context=order_request.context,
        )
