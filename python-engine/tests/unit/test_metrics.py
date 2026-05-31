"""Unit tests for portfolio metrics."""

import pytest
import pandas as pd
import numpy as np

from alphapulse.domain.portfolio.metrics import (
    calculate_metrics,
    calculate_portfolio_metrics,
    BacktestMetrics,
    PortfolioMetrics,
)


class TestBacktestMetrics:
    """测试回测指标计算."""

    def test_calculate_metrics_basic(self):
        """测试基本指标计算."""
        # 创建上升的资金曲线
        equity_curve = pd.Series([100000, 105000, 110000, 115000, 120000])
        trades = []

        metrics = calculate_metrics(equity_curve, trades)

        assert metrics.total_return > 0
        assert metrics.max_drawdown >= 0
        assert isinstance(metrics.sharpe_ratio, float)
        assert metrics.win_rate == 0.0  # 没有交易

    def test_calculate_metrics_with_trades(self):
        """测试带交易记录的指标计算."""
        equity_curve = pd.Series([100000, 105000, 110000, 115000, 120000])
        trades = [
            {"action": "buy", "price": 100, "quantity": 100, "date": "2023-01-01"},
            {"action": "sell", "price": 110, "quantity": 100, "date": "2023-01-02", "pnl": 1000},
            {"action": "buy", "price": 105, "quantity": 100, "date": "2023-01-03"},
            {"action": "sell", "price": 120, "quantity": 100, "date": "2023-01-04", "pnl": 1500},
        ]

        metrics = calculate_metrics(equity_curve, trades, total_cost=100.0, initial_capital=100000.0)

        assert metrics.total_return > 0
        assert metrics.win_rate == 100.0  # 所有卖出都是盈利的
        assert metrics.total_cost == 100.0
        assert metrics.cost_ratio > 0

    def test_calculate_metrics_with_losses(self):
        """测试包含亏损交易的指标计算."""
        equity_curve = pd.Series([100000, 95000, 90000, 95000, 100000])
        trades = [
            {"action": "buy", "price": 100, "quantity": 100, "date": "2023-01-01"},
            {"action": "sell", "price": 90, "quantity": 100, "date": "2023-01-02", "pnl": -1000},
            {"action": "buy", "price": 90, "quantity": 100, "date": "2023-01-03"},
            {"action": "sell", "price": 100, "quantity": 100, "date": "2023-01-04", "pnl": 1000},
        ]

        metrics = calculate_metrics(equity_curve, trades)

        assert metrics.win_rate == 50.0  # 一半盈利
        assert metrics.max_drawdown > 0

    def test_calculate_metrics_with_stop_loss_take_profit(self):
        """测试包含止损止盈的指标计算."""
        equity_curve = pd.Series([100000, 105000, 110000, 115000, 120000])
        trades = [
            {"action": "sell", "price": 100, "quantity": 100, "date": "2023-01-01", "reason": "stop_loss"},
            {"action": "sell", "price": 110, "quantity": 100, "date": "2023-01-02", "reason": "take_profit"},
        ]

        metrics = calculate_metrics(equity_curve, trades)

        assert metrics.stop_loss_count == 1
        assert metrics.take_profit_count == 1

    def test_calculate_metrics_empty_equity_curve(self):
        """测试空资金曲线."""
        equity_curve = pd.Series([])
        trades = []

        with pytest.raises((IndexError, ValueError)):
            calculate_metrics(equity_curve, trades)

    def test_calculate_metrics_single_value(self):
        """测试单值资金曲线."""
        equity_curve = pd.Series([100000])
        trades = []

        metrics = calculate_metrics(equity_curve, trades)

        assert metrics.total_return == 0.0
        assert metrics.max_drawdown == 0.0


class TestPortfolioMetrics:
    """测试组合回测指标计算."""

    def test_calculate_portfolio_metrics_basic(self):
        """测试基本组合指标计算."""
        equity_curve = pd.Series([100000, 105000, 110000, 115000, 120000])
        trades = []

        metrics = calculate_portfolio_metrics(equity_curve, trades)

        assert isinstance(metrics, PortfolioMetrics)
        assert metrics.total_return > 0
        assert metrics.portfolio_volatility == 0.0  # 没有持仓历史
        assert metrics.portfolio_correlation == 0.0

    def test_calculate_portfolio_metrics_with_data(self):
        """测试带持仓历史的组合指标计算."""
        dates = pd.date_range("2023-01-01", periods=5, freq="D")
        equity_curve = pd.Series([100000, 105000, 110000, 115000, 120000], index=dates)

        # 创建持仓历史
        position_history = {
            "000001": pd.Series([100, 100, 100, 100, 100], index=dates),
            "000002": pd.Series([50, 50, 50, 50, 50], index=dates),
        }

        # 创建价格数据
        prices_by_symbol = {
            "000001": pd.DataFrame(
                {
                    "date": dates,
                    "close": [10, 11, 12, 13, 14],
                }
            ),
            "000002": pd.DataFrame(
                {
                    "date": dates,
                    "close": [20, 21, 22, 23, 24],
                }
            ),
        }

        trades = []
        metrics = calculate_portfolio_metrics(
            equity_curve, trades, position_history=position_history, prices_by_symbol=prices_by_symbol
        )

        assert isinstance(metrics, PortfolioMetrics)
        assert len(metrics.symbol_returns) == 2
        assert len(metrics.symbol_weights) == 2
        assert metrics.portfolio_volatility >= 0

    def test_calculate_portfolio_metrics_empty_data(self):
        """测试空数据的组合指标计算."""
        equity_curve = pd.Series([100000, 105000, 110000])
        trades = []

        metrics = calculate_portfolio_metrics(equity_curve, trades, position_history={}, prices_by_symbol={})

        assert isinstance(metrics, PortfolioMetrics)
        assert metrics.portfolio_volatility == 0.0
        assert len(metrics.symbol_returns) == 0
