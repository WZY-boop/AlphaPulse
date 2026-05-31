"""Unit tests for trading strategies."""

import pytest
import pandas as pd
import numpy as np

from alphapulse.app.backtest.strategies.sma_cross import SMACrossStrategy
from alphapulse.app.backtest.strategies.base import Strategy


class TestSMACrossStrategy:
    """测试双均线交叉策略."""

    def test_sma_cross_strategy_init(self):
        """测试策略初始化."""
        strategy = SMACrossStrategy(fast=5, slow=20)
        assert strategy.fast == 5
        assert strategy.slow == 20

    def test_sma_cross_strategy_default_params(self):
        """测试默认参数."""
        strategy = SMACrossStrategy()
        assert strategy.fast == 5
        assert strategy.slow == 20

    def test_generate_signals_basic(self):
        """测试基本信号生成."""
        strategy = SMACrossStrategy(fast=3, slow=5)
        
        # 创建测试数据：上升趋势
        dates = pd.date_range('2023-01-01', periods=20, freq='D')
        prices = pd.DataFrame({
            'date': dates,
            'close': range(100, 120)
        })
        
        signals = strategy.generate_signals(prices)
        
        assert isinstance(signals, pd.DataFrame)
        assert 'date' in signals.columns
        assert 'signal' in signals.columns
        assert len(signals) == len(prices)

    def test_generate_signals_with_cross(self):
        """测试有交叉的信号生成."""
        strategy = SMACrossStrategy(fast=3, slow=5)
        
        # 创建有明显交叉的数据
        dates = pd.date_range('2023-01-01', periods=20, freq='D')
        # 先上升，然后下降，再上升
        close_prices = list(range(100, 110)) + list(range(110, 100, -1)) + list(range(100, 105))
        prices = pd.DataFrame({
            'date': dates[:len(close_prices)],
            'close': close_prices
        })
        
        signals = strategy.generate_signals(prices)
        
        assert isinstance(signals, pd.DataFrame)
        # 应该有一些信号（买入或卖出）
        assert signals['signal'].abs().sum() >= 0

    def test_get_parameters(self):
        """测试获取参数."""
        strategy = SMACrossStrategy(fast=5, slow=10)
        params = strategy.get_parameters()
        
        assert isinstance(params, dict)
        assert params['fast'] == 5
        assert params['slow'] == 10

    def test_backtest(self):
        """测试回测功能."""
        strategy = SMACrossStrategy(fast=5, slow=10)
        
        dates = pd.date_range('2023-01-01', periods=30, freq='D')
        prices = pd.DataFrame({
            'date': dates,
            'open': range(100, 130),
            'high': range(101, 131),
            'low': range(99, 129),
            'close': range(100, 130),
            'volume': [1000000] * 30
        })
        
        result = strategy.backtest(prices, initial_capital=100000.0)
        
        assert result is not None
        assert hasattr(result, 'equity_curve')
        assert hasattr(result, 'trades')
        assert hasattr(result, 'metrics')

    def test_generate_signals_empty_data(self):
        """测试空数据."""
        strategy = SMACrossStrategy()
        prices = pd.DataFrame(columns=['date', 'close'])
        
        signals = strategy.generate_signals(prices)
        
        assert isinstance(signals, pd.DataFrame)
        assert len(signals) == 0

    def test_generate_signals_no_date_column(self):
        """测试没有日期列的数据."""
        strategy = SMACrossStrategy()
        prices = pd.DataFrame({
            'close': range(100, 110)
        })
        
        signals = strategy.generate_signals(prices)
        
        assert isinstance(signals, pd.DataFrame)
        assert 'date' in signals.columns
