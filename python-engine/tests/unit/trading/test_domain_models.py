from datetime import UTC, date, datetime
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
        traded_at=datetime(2026, 5, 26, tzinfo=UTC),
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
        checked_at=datetime(2026, 5, 26, tzinfo=UTC),
        context=complete_context(),
    )

    assert trade.turnover == Decimal("1012.00")
    assert position.market_value == Decimal("1030.00")
    assert account.available_cash == Decimal("98987.70")
    assert decision.status == RiskDecisionStatus.ALLOWED


def test_financial_computed_values_are_serialized() -> None:
    trade = Trade(
        trade_id="trade-1",
        order_id="order-1",
        symbol="000001",
        side=OrderSide.BUY,
        price=Decimal("10.12"),
        quantity=100,
        traded_at=datetime(2026, 5, 26, tzinfo=UTC),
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
        frozen_cash=Decimal("10.00"),
        equity=Decimal("100017.70"),
        realized_pnl=Decimal("0"),
        unrealized_pnl=Decimal("18.00"),
    )

    assert trade.model_dump()["turnover"] == Decimal("1012.00")
    assert position.model_dump()["market_value"] == Decimal("1030.00")
    assert account.model_dump()["available_cash"] == Decimal("98977.70")


def test_tick_preserves_optional_bid_and_ask_prices() -> None:
    tick = Tick(
        symbol="000001",
        timestamp=datetime(2026, 5, 26, tzinfo=UTC),
        last_price=Decimal("10.20"),
        volume=1000,
        bid_price=Decimal("10.19"),
        ask_price=Decimal("10.21"),
    )

    assert tick.bid_price == Decimal("10.19")
    assert tick.ask_price == Decimal("10.21")


def test_signal_strength_is_normalized_between_zero_and_one() -> None:
    signal = Signal(
        signal_id="signal-1",
        symbol="000001",
        side=OrderSide.BUY,
        strength=Decimal("0"),
        generated_at=datetime(2026, 5, 26, tzinfo=UTC),
        source="unit-test",
        context=complete_context(),
    )

    assert signal.strength == Decimal("0")

    with pytest.raises(ValidationError):
        Signal(
            signal_id="signal-2",
            symbol="000001",
            side=OrderSide.BUY,
            strength=Decimal("1.1"),
            generated_at=datetime(2026, 5, 26, tzinfo=UTC),
            source="unit-test",
            context=complete_context(),
        )


def test_order_preserves_average_fill_price() -> None:
    order = Order(
        order_id="order-1",
        request_id="order-req-1",
        symbol="000001",
        side=OrderSide.BUY,
        order_type=OrderType.MARKET,
        status=OrderStatus.PARTIALLY_FILLED,
        quantity=100,
        filled_quantity=50,
        average_fill_price=Decimal("10.11"),
        context=complete_context(),
    )

    assert order.average_fill_price == Decimal("10.11")


def test_order_rejects_negative_average_fill_price() -> None:
    with pytest.raises(ValidationError):
        Order(
            order_id="order-1",
            request_id="order-req-1",
            symbol="000001",
            side=OrderSide.BUY,
            order_type=OrderType.MARKET,
            status=OrderStatus.PARTIALLY_FILLED,
            quantity=100,
            filled_quantity=50,
            average_fill_price=Decimal("-1"),
            context=complete_context(),
        )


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
        generated_at=datetime(2026, 5, 26, tzinfo=UTC),
        source="unit-test",
        context=complete_context(),
    )

    assert signal.side == OrderSide.BUY
