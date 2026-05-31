from __future__ import annotations

from collections.abc import Iterable

from alphapulse.app.trading.portfolio import InMemoryPortfolio
from alphapulse.domain.trading.enums import EventType
from alphapulse.domain.trading.events import Event
from alphapulse.domain.trading.models import Account, OrderRequest, Trade


class PortfolioRecovery:
    """Rebuilds paper portfolio state from durable trading events."""

    def __init__(self, initial_account: Account) -> None:
        self._initial_account = initial_account

    def recover(self, events: Iterable[Event]) -> InMemoryPortfolio:
        portfolio = InMemoryPortfolio(self._initial_account)
        applied_trade_ids: set[str] = set()

        for event in events:
            if event.type is not EventType.TRADE:
                continue
            trade = _payload_trade(event)
            if trade.trade_id in applied_trade_ids:
                continue
            portfolio.apply_trade(trade)
            applied_trade_ids.add(trade.trade_id)

        return portfolio


def recover_processed_request_ids(events: Iterable[Event]) -> set[str]:
    request_ids: set[str] = set()
    for event in events:
        if event.type is not EventType.ORDER_REQUEST:
            continue
        if event.context is not None and event.context.request_id is not None:
            request_ids.add(event.context.request_id)

        order_request_value = event.payload.get("order_request")
        if order_request_value is None:
            continue
        order_request = (
            order_request_value
            if isinstance(order_request_value, OrderRequest)
            else OrderRequest.model_validate(order_request_value)
        )
        request_ids.add(order_request.request_id)
    return request_ids


def _payload_trade(event: Event) -> Trade:
    trade_value = event.payload.get("trade")
    if isinstance(trade_value, Trade):
        return trade_value
    return Trade.model_validate(trade_value)
