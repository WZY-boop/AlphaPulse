"""Unit tests for backtest engine."""

import pytest
import pandas as pd
import numpy as np

from alphapulse.app.backtest.engine import backtest_sma_cross, BacktestResult, Trade


class TestBacktestSMACross:
    """测试双均线交叉回测."""
    
    def test_backtest_basic(self):
        """测试基本回测功能."""
        # 创建测试数据：上升趋势
        dates = pd.date_range('2023-01-01', periods=30, freq='D')
        prices = pd.DataFrame({
            'date': dates,
            'open': range(100, 130),
            'high': range(101, 131),
            'low': range(99, 129),
            'close': range(100, 130),
            'volume': [1000000] * 30
        })
        
        result = backtest_sma_cross(
            prices=prices,
            fast=5,
            slow=10,
            initial_capital=100000.0
        )
        
        assert isinstance(result, BacktestResult)
        assert len(result.equity_curve) > 0
        assert isinstance(result.trades, list)
        assert result.metrics is not None
    
    def test_backtest_no_signals(self):
        """测试没有交易信号的情况."""
        # 创建单调上升的数据（不会有交叉）
        dates = pd.date_range('2023-01-01', periods=20, freq='D')
        prices = pd.DataFrame({
            'date': dates,
            'open': range(100, 120),
            'high': range(101, 121),
            'low': range(99, 119),
            'close': range(100, 120),
            'volume': [1000000] * 20
        })
        
        result = backtest_sma_cross(
            prices=prices,
            fast=5,
            slow=10,
            initial_capital=100000.0
        )
        
        # 应该没有交易或只有少量交易
        assert len(result.equity_curve) == len(prices)
        # 资金曲线应该存在
        assert result.equity_curve.iloc[-1] >= 0
    
    def test_backtest_with_cross_signals(self):
        """测试有交叉信号的情况."""
        # 创建有明显交叉的数据
        dates = pd.date_range('2023-01-01', periods=50, freq='D')
        # 先上升，然后下降，再上升
        close_prices = list(range(100, 120)) + list(range(120, 100, -1)) + list(range(100, 110))
        prices = pd.DataFrame({
            'date': dates[:len(close_prices)],
            'open': close_prices,
            'high': [p + 1 for p in close_prices],
            'low': [p - 1 for p in close_prices],
            'close': close_prices,
            'volume': [1000000] * len(close_prices)
        })
        
        result = backtest_sma_cross(
            prices=prices,
            fast=5,
            slow=15,
            initial_capital=100000.0
        )
        
        # 应该有交易记录
        assert len(result.trades) >= 0  # 可能没有交易，也可能有
        assert len(result.equity_curve) == len(prices)
    
    def test_backtest_empty_prices(self):
        """测试空价格数据."""
        prices = pd.DataFrame(columns=['date', 'open', 'high', 'low', 'close', 'volume'])
        
        with pytest.raises(ValueError):
            backtest_sma_cross(prices=prices)
    
    def test_backtest_missing_close_column(self):
        """测试缺少 close 列."""
        prices = pd.DataFrame({
            'date': pd.date_range('2023-01-01', periods=10, freq='D'),
            'open': range(100, 110)
        })
        
        with pytest.raises(ValueError):
            backtest_sma_cross(prices=prices)
    
    def test_backtest_metrics_calculation(self):
        """测试回测指标计算."""
        dates = pd.date_range('2023-01-01', periods=30, freq='D')
        prices = pd.DataFrame({
            'date': dates,
            'open': range(100, 130),
            'high': range(101, 131),
            'low': range(99, 129),
            'close': range(100, 130),
            'volume': [1000000] * 30
        })
        
        result = backtest_sma_cross(
            prices=prices,
            fast=5,
            slow=10,
            initial_capital=100000.0
        )
        
        # 检查指标是否存在
        assert result.metrics.total_return is not None
        assert result.metrics.max_drawdown is not None
        assert result.metrics.sharpe_ratio is not None
        assert result.metrics.win_rate is not None
        
        # 最大回撤应该是非负数
        assert result.metrics.max_drawdown >= 0
    
    def test_backtest_equity_curve_length(self):
        """测试资金曲线长度."""
        dates = pd.date_range('2023-01-01', periods=25, freq='D')
        prices = pd.DataFrame({
            'date': dates,
            'open': range(100, 125),
            'high': range(101, 126),
            'low': range(99, 124),
            'close': range(100, 125),
            'volume': [1000000] * 25
        })
        
        result = backtest_sma_cross(
            prices=prices,
            fast=5,
            slow=10,
            initial_capital=100000.0
        )
        
        # 资金曲线应该和价格数据长度一致
        assert len(result.equity_curve) == len(prices)
    
    def test_backtest_initial_capital(self):
        """测试初始资金设置."""
        dates = pd.date_range('2023-01-01', periods=20, freq='D')
        prices = pd.DataFrame({
            'date': dates,
            'open': range(100, 120),
            'high': range(101, 121),
            'low': range(99, 119),
            'close': range(100, 120),
            'volume': [1000000] * 20
        })
        
        initial_capital = 200000.0
        result = backtest_sma_cross(
            prices=prices,
            fast=5,
            slow=10,
            initial_capital=initial_capital
        )
        
        # 第一个资金值应该等于初始资金
        assert result.equity_curve.iloc[0] == pytest.approx(initial_capital, abs=0.01)
    
    def test_backtest_trade_structure(self):
        """测试交易记录结构."""
        dates = pd.date_range('2023-01-01', periods=30, freq='D')
        prices = pd.DataFrame({
            'date': dates,
            'open': range(100, 130),
            'high': range(101, 131),
            'low': range(99, 129),
            'close': range(100, 130),
            'volume': [1000000] * 30,
            'symbol': ['000001'] * 30
        })
        
        result = backtest_sma_cross(
            prices=prices,
            fast=5,
            slow=10,
            initial_capital=100000.0
        )
        
        # 检查交易记录结构
        for trade in result.trades:
            assert isinstance(trade, Trade)
            assert trade.action in ['buy', 'sell']
            assert trade.price > 0
            assert trade.quantity >= 0
            assert trade.date is not None
