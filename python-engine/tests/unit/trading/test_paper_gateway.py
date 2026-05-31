from datetime import UTC, date, datetime
from decimal import Decimal

from alphapulse.app.trading import PaperGateway
from alphapulse.domain.trading import (
    Bar,
    ExecutionContext,
    OrderRequest,
    OrderSide,
    OrderStatus,
    OrderType,
    PermissionScope,
)


def complete_context() -> ExecutionContext:
    return ExecutionContext(
        user_id="u-1",
        account_id="paper-1",
        strategy_id="strategy-1",
        run_id="run-1",
        permission_scope=PermissionScope.TRADING,
        idempotency_key="idem-1",
        request_id="req-1",
    )


def request(
    *,
    side: OrderSide = OrderSide.BUY,
    order_type: OrderType = OrderType.MARKET,
    price: Decimal | None = None,
) -> OrderRequest:
    return OrderRequest(
        request_id="req-1",
        symbol="000001",
        side=side,
        order_type=order_type,
        quantity=100,
        price=price,
        context=complete_context(),
    )


def bar(
    *,
    symbol: str = "000001",
    open_price: str = "10.00",
    high: str = "10.50",
    low: str = "9.80",
    close: str = "10.20",
) -> Bar:
    return Bar(
        symbol=symbol,
        date=date(2026, 6, 1),
        open=Decimal(open_price),
        high=Decimal(high),
        low=Decimal(low),
        close=Decimal(close),
        volume=10000,
    )


def gateway() -> PaperGateway:
    return PaperGateway(
        clock=lambda: datetime(2026, 5, 31, 9, 32, tzinfo=UTC),
        slippage_rate=Decimal("0"),
        commission_rate=Decimal("0"),
        stamp_tax_rate=Decimal("0"),
        transfer_fee_rate=Decimal("0"),
    )


def test_market_order_fills_at_next_bar_open() -> None:
    execution = gateway().submit_order(request(), bar(open_price="10.00"))

    assert [order.status for order in execution.orders] == [
        OrderStatus.ACCEPTED,
        OrderStatus.FILLED,
    ]
    assert execution.trade is not None
    assert execution.trade.price == Decimal("10.00")
    assert execution.filled_order is not None
    assert execution.filled_order.average_fill_price == Decimal("10.00")


def test_limit_buy_fills_at_lower_of_limit_and_next_open_when_bar_crosses_limit() -> None:
    execution = gateway().submit_order(
        request(order_type=OrderType.LIMIT, price=Decimal("10.20")),
        bar(open_price="10.00", low="9.90"),
    )

    assert execution.trade is not None
    assert execution.trade.price == Decimal("10.00")


def test_limit_sell_fills_at_higher_of_limit_and_next_open_when_bar_crosses_limit() -> None:
    execution = gateway().submit_order(
        request(side=OrderSide.SELL, order_type=OrderType.LIMIT, price=Decimal("10.00")),
        bar(open_price="10.30", high="10.40"),
    )

    assert execution.trade is not None
    assert execution.trade.price == Decimal("10.30")


def test_unfilled_limit_order_stays_accepted_without_trade() -> None:
    execution = gateway().submit_order(
        request(order_type=OrderType.LIMIT, price=Decimal("9.50")),
        bar(open_price="10.00", low="9.80"),
    )

    assert [order.status for order in execution.orders] == [OrderStatus.ACCEPTED]
    assert execution.accepted_order.status == OrderStatus.ACCEPTED
    assert execution.filled_order is None
    assert execution.trade is None


def test_limit_order_slippage_does_not_execute_through_limit_price() -> None:
    slippage_gateway = PaperGateway(
        clock=lambda: datetime(2026, 5, 31, 9, 32, tzinfo=UTC),
        slippage_rate=Decimal("0.001"),
        commission_rate=Decimal("0"),
        stamp_tax_rate=Decimal("0"),
        transfer_fee_rate=Decimal("0"),
    )

    buy_execution = slippage_gateway.submit_order(
        request(order_type=OrderType.LIMIT, price=Decimal("10.00")),
        bar(open_price="10.00", low="9.90"),
    )
    sell_execution = slippage_gateway.submit_order(
        request(side=OrderSide.SELL, order_type=OrderType.LIMIT, price=Decimal("10.00")),
        bar(open_price="10.00", high="10.10", close="10.00"),
    )

    assert buy_execution.trade is not None
    assert buy_execution.trade.price == Decimal("10.00")
    assert sell_execution.trade is not None
    assert sell_execution.trade.price == Decimal("10.00")


def test_order_symbol_must_match_next_bar_symbol() -> None:
    try:
        gateway().submit_order(request(), bar(symbol="600000"))
    except ValueError as exc:
        assert str(exc) == "next_bar symbol must match order_request symbol"
    else:
        raise AssertionError("expected mismatched symbols to be rejected")
