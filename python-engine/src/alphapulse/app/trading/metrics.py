from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from alphapulse.app.trading.read_model import KernelBacktestResult
from alphapulse.domain.trading.enums import OrderSide
from alphapulse.domain.trading.models import Trade

ZERO = Decimal("0")


@dataclass(frozen=True)
class ClosedTradeMetric:
    symbol: str
    closed_at: datetime
    quantity: int
    entry_cost: Decimal
    exit_proceeds: Decimal
    realized_pnl: Decimal


@dataclass(frozen=True)
class KernelBacktestMetrics:
    initial_equity: Decimal | None
    final_equity: Decimal | None
    total_return: Decimal | None
    max_drawdown: Decimal | None
    max_drawdown_amount: Decimal | None
    trade_count: int
    buy_trade_count: int
    sell_trade_count: int
    closed_trade_count: int
    winning_trade_count: int
    losing_trade_count: int
    win_rate: Decimal | None
    gross_profit: Decimal
    gross_loss: Decimal
    net_profit: Decimal
    profit_factor: Decimal | None
    total_turnover: Decimal
    total_fees: Decimal
    closed_trades: tuple[ClosedTradeMetric, ...]


@dataclass
class _OpenLot:
    quantity: int
    unit_cost: Decimal


class KernelBacktestMetricsBuilder:
    """Builds deterministic read-side metrics from a kernel backtest result."""

    def build(
        self,
        result: KernelBacktestResult,
        *,
        initial_equity: Decimal | None = None,
    ) -> KernelBacktestMetrics:
        initial = _initial_equity(result, initial_equity)
        final = _final_equity(result, initial)
        trades = tuple(point.trade for point in result.trades)

        buy_trade_count = sum(1 for trade in trades if trade.side is OrderSide.BUY)
        sell_trade_count = sum(1 for trade in trades if trade.side is OrderSide.SELL)
        total_turnover = sum((_trade_turnover(trade) for trade in trades), ZERO)
        total_fees = sum((trade.commission + trade.tax for trade in trades), ZERO)
        closed_trades = _closed_trades(trades)
        winning_trade_count = sum(1 for trade in closed_trades if trade.realized_pnl > ZERO)
        losing_trade_count = sum(1 for trade in closed_trades if trade.realized_pnl < ZERO)
        gross_profit = sum(
            (trade.realized_pnl for trade in closed_trades if trade.realized_pnl > ZERO),
            ZERO,
        )
        gross_loss = sum(
            (-trade.realized_pnl for trade in closed_trades if trade.realized_pnl < ZERO),
            ZERO,
        )

        max_drawdown, max_drawdown_amount = _max_drawdown(result, initial)

        return KernelBacktestMetrics(
            initial_equity=initial,
            final_equity=final,
            total_return=_total_return(initial, final),
            max_drawdown=max_drawdown,
            max_drawdown_amount=max_drawdown_amount,
            trade_count=len(trades),
            buy_trade_count=buy_trade_count,
            sell_trade_count=sell_trade_count,
            closed_trade_count=len(closed_trades),
            winning_trade_count=winning_trade_count,
            losing_trade_count=losing_trade_count,
            win_rate=_win_rate(winning_trade_count, len(closed_trades)),
            gross_profit=gross_profit,
            gross_loss=gross_loss,
            net_profit=gross_profit - gross_loss,
            profit_factor=_profit_factor(gross_profit, gross_loss),
            total_turnover=total_turnover,
            total_fees=total_fees,
            closed_trades=closed_trades,
        )


def _initial_equity(
    result: KernelBacktestResult,
    explicit_initial_equity: Decimal | None,
) -> Decimal | None:
    if explicit_initial_equity is not None:
        return explicit_initial_equity
    if result.equity_curve:
        return result.equity_curve[0].equity
    if result.final_account is not None:
        return result.final_account.equity
    return None


def _final_equity(
    result: KernelBacktestResult,
    initial_equity: Decimal | None,
) -> Decimal | None:
    if result.final_account is not None:
        return result.final_account.equity
    if result.equity_curve:
        return result.equity_curve[-1].equity
    return initial_equity


def _total_return(initial_equity: Decimal | None, final_equity: Decimal | None) -> Decimal | None:
    if initial_equity is None or final_equity is None or initial_equity == ZERO:
        return None
    return (final_equity - initial_equity) / initial_equity


def _max_drawdown(
    result: KernelBacktestResult,
    initial_equity: Decimal | None,
) -> tuple[Decimal | None, Decimal | None]:
    values = [point.equity for point in result.equity_curve]
    if initial_equity is not None:
        values.insert(0, initial_equity)
    if not values:
        return None, None

    peak = values[0]
    max_amount = ZERO
    max_ratio = ZERO

    for equity in values:
        if equity > peak:
            peak = equity
            continue
        amount = peak - equity
        if amount > max_amount:
            max_amount = amount
            max_ratio = amount / peak if peak != ZERO else ZERO

    return max_ratio, max_amount


def _closed_trades(trades: tuple[Trade, ...]) -> tuple[ClosedTradeMetric, ...]:
    open_lots: defaultdict[str, deque[_OpenLot]] = defaultdict(deque)
    closed: list[ClosedTradeMetric] = []

    for trade in trades:
        if trade.side is OrderSide.BUY:
            open_lots[trade.symbol].append(
                _OpenLot(
                    quantity=trade.quantity,
                    unit_cost=(_trade_turnover(trade) + trade.commission + trade.tax)
                    / trade.quantity,
                )
            )
            continue

        if trade.side is not OrderSide.SELL:
            continue

        remaining_quantity = trade.quantity
        matched_quantity = 0
        entry_cost = ZERO
        exit_proceeds = ZERO
        unit_proceeds = (_trade_turnover(trade) - trade.commission - trade.tax) / trade.quantity
        lots = open_lots[trade.symbol]

        while remaining_quantity > 0 and lots:
            lot = lots[0]
            matched = min(remaining_quantity, lot.quantity)
            entry_cost += lot.unit_cost * matched
            exit_proceeds += unit_proceeds * matched
            lot.quantity -= matched
            remaining_quantity -= matched
            matched_quantity += matched
            if lot.quantity == 0:
                lots.popleft()

        if matched_quantity > 0:
            closed.append(
                ClosedTradeMetric(
                    symbol=trade.symbol,
                    closed_at=trade.traded_at,
                    quantity=matched_quantity,
                    entry_cost=entry_cost,
                    exit_proceeds=exit_proceeds,
                    realized_pnl=exit_proceeds - entry_cost,
                )
            )

    return tuple(closed)


def _win_rate(winning_trade_count: int, closed_trade_count: int) -> Decimal | None:
    if closed_trade_count == 0:
        return None
    return Decimal(winning_trade_count) / Decimal(closed_trade_count)


def _profit_factor(gross_profit: Decimal, gross_loss: Decimal) -> Decimal | None:
    if gross_loss == ZERO:
        return None
    return gross_profit / gross_loss


def _trade_turnover(trade: Trade) -> Decimal:
    return trade.price * trade.quantity
