from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from alphapulse.app.trading.read_model import KernelBacktestResult
from alphapulse.domain.trading.enums import OrderSide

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
        total_turnover = sum((trade.turnover for trade in trades), ZERO)
        total_fees = sum((trade.commission + trade.tax for trade in trades), ZERO)

        return KernelBacktestMetrics(
            initial_equity=initial,
            final_equity=final,
            total_return=_total_return(initial, final),
            max_drawdown=ZERO if initial is not None else None,
            max_drawdown_amount=ZERO if initial is not None else None,
            trade_count=len(trades),
            buy_trade_count=buy_trade_count,
            sell_trade_count=sell_trade_count,
            closed_trade_count=0,
            winning_trade_count=0,
            losing_trade_count=0,
            win_rate=None,
            gross_profit=ZERO,
            gross_loss=ZERO,
            net_profit=ZERO,
            profit_factor=None,
            total_turnover=total_turnover,
            total_fees=total_fees,
            closed_trades=(),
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
