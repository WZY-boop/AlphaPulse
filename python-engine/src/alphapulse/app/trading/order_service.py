from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from alphapulse.app.trading.event_engine import EventEngine
from alphapulse.app.trading.paper_gateway import PaperExecution, PaperGateway
from alphapulse.app.trading.portfolio import InMemoryPortfolio
from alphapulse.app.trading.risk import RiskPreCheck
from alphapulse.domain.trading.context import ExecutionContext
from alphapulse.domain.trading.enums import EventType, OrderType, RiskDecisionStatus
from alphapulse.domain.trading.events import Event
from alphapulse.domain.trading.models import (
    Account,
    Bar,
    Order,
    OrderRequest,
    Position,
    RiskDecision,
    Signal,
    Trade,
)

Clock = Callable[[], datetime]


class DuplicateOrderRequestError(ValueError):
    def __init__(self, request_id: str) -> None:
        self.request_id = request_id
        super().__init__(f"duplicate order request id: {request_id}")


@dataclass(frozen=True)
class PaperTradingResult:
    order_request: OrderRequest
    risk_decision: RiskDecision
    orders: tuple[Order, ...]
    trade: Trade | None
    position: Position | None
    account: Account


class PaperTradingLoop:
    """Coordinates the MVP paper trading loop and publishes its events."""

    def __init__(
        self,
        *,
        event_engine: EventEngine,
        portfolio: InMemoryPortfolio,
        risk: RiskPreCheck,
        gateway: PaperGateway,
        clock: Clock | None = None,
        processed_request_ids: set[str] | None = None,
    ) -> None:
        self._event_engine = event_engine
        self._portfolio = portfolio
        self._risk = risk
        self._gateway = gateway
        self._clock = clock or (lambda: datetime.now(UTC))
        self._processed_request_ids = set(processed_request_ids or set())

    def submit_signal(
        self,
        *,
        signal: Signal,
        quantity: int,
        order_type: OrderType,
        next_bar: Bar,
        price: Decimal | None = None,
    ) -> PaperTradingResult:
        request_id = signal.context.request_id or f"order-request-{signal.signal_id}"
        if request_id in self._processed_request_ids:
            raise DuplicateOrderRequestError(request_id)

        context = signal.context
        if context.request_id != request_id:
            context = context.model_copy(update={"request_id": request_id})

        order_request = OrderRequest(
            request_id=request_id,
            symbol=signal.symbol,
            side=signal.side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            context=context,
        )
        correlation_id = signal.signal_id

        self._publish(
            EventType.SIGNAL,
            correlation_id=correlation_id,
            source=signal.source,
            context=context,
            payload={"signal": signal},
        )
        self._publish(
            EventType.ORDER_REQUEST,
            correlation_id=correlation_id,
            source="paper-trading-loop",
            context=context,
            payload={"order_request": order_request},
        )
        self._processed_request_ids.add(request_id)

        risk_decision = self._risk.evaluate(
            order_request,
            account=self._portfolio.account,
            position=self._portfolio.get_position(order_request.symbol),
            reference_price=next_bar.open,
            estimated_cash_required=self._gateway.estimate_cash_required(order_request, next_bar),
        )
        self._publish_risk_audit(correlation_id, order_request, risk_decision)

        if risk_decision.status is RiskDecisionStatus.REJECTED:
            self._publish(
                EventType.RISK_REJECT,
                correlation_id=correlation_id,
                source="risk-pre-check",
                context=context,
                payload={
                    "order_request": order_request,
                    "risk_decision": risk_decision,
                },
            )
            return PaperTradingResult(
                order_request=order_request,
                risk_decision=risk_decision,
                orders=(),
                trade=None,
                position=None,
                account=self._portfolio.account,
            )

        execution = self._gateway.submit_order(order_request, next_bar)
        self._publish_execution(correlation_id, execution)
        if execution.trade is None:
            return PaperTradingResult(
                order_request=order_request,
                risk_decision=risk_decision,
                orders=execution.orders,
                trade=None,
                position=self._portfolio.get_position(order_request.symbol),
                account=self._portfolio.account,
            )

        snapshot = self._portfolio.apply_trade(execution.trade)
        self._publish(
            EventType.POSITION,
            correlation_id=correlation_id,
            source="in-memory-portfolio",
            context=context,
            payload={"position": snapshot.position},
        )
        self._publish(
            EventType.ACCOUNT,
            correlation_id=correlation_id,
            source="in-memory-portfolio",
            context=context,
            payload={"account": snapshot.account},
        )
        return PaperTradingResult(
            order_request=order_request,
            risk_decision=risk_decision,
            orders=execution.orders,
            trade=execution.trade,
            position=snapshot.position,
            account=snapshot.account,
        )

    def _publish_risk_audit(
        self,
        correlation_id: str,
        order_request: OrderRequest,
        risk_decision: RiskDecision,
    ) -> None:
        self._publish(
            EventType.AUDIT,
            correlation_id=correlation_id,
            source="risk-pre-check",
            context=order_request.context,
            payload={
                "action": "risk_pre_check",
                "order_request": order_request,
                "risk_decision": risk_decision,
            },
        )

    def _publish_execution(self, correlation_id: str, execution: PaperExecution) -> None:
        for order in execution.orders:
            self._publish(
                EventType.ORDER,
                correlation_id=correlation_id,
                source="paper-gateway",
                context=order.context,
                payload={"order": order},
            )
        if execution.trade is not None:
            self._publish(
                EventType.TRADE,
                correlation_id=correlation_id,
                source="paper-gateway",
                context=execution.trade.context,
                payload={"trade": execution.trade},
            )

    def _publish(
        self,
        event_type: EventType,
        *,
        correlation_id: str,
        source: str,
        payload: dict[str, object],
        context: ExecutionContext | None,
    ) -> None:
        self._event_engine.put(
            Event(
                type=event_type,
                timestamp=self._clock(),
                correlation_id=correlation_id,
                source=source,
                context=context,
                payload=payload,
            )
        )
