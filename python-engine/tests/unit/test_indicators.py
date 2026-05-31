"""Unit tests for technical indicators."""

import pytest
import pandas as pd
import numpy as np

from alphapulse.domain.indicators import sma, ema, rsi, macd


class TestSMA:
    """测试简单移动平均线."""
    
    def test_sma_basic(self):
        """测试基本 SMA 计算."""
        series = pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
        result = sma(series, window=3)
        
        # 前两个值应该是 NaN
        assert pd.isna(result.iloc[0])
        assert pd.isna(result.iloc[1])
        
        # 第三个值应该是前3个的平均值
        assert result.iloc[2] == pytest.approx(2.0, abs=0.01)
        assert result.iloc[3] == pytest.approx(3.0, abs=0.01)
        assert result.iloc[9] == pytest.approx(9.0, abs=0.01)
    
    def test_sma_empty_series(self):
        """测试空序列."""
        series = pd.Series([])
        result = sma(series, window=5)
        assert len(result) == 0
    
    def test_sma_window_larger_than_series(self):
        """测试窗口大于序列长度."""
        series = pd.Series([1, 2, 3])
        result = sma(series, window=5)
        # 所有值都应该是 NaN
        assert result.isna().all()


class TestEMA:
    """测试指数移动平均线."""
    
    def test_ema_basic(self):
        """测试基本 EMA 计算."""
        series = pd.Series([1, 2, 3, 4, 5])
        result = ema(series, window=3)
        
        # EMA 的第一个值等于第一个值
        assert result.iloc[0] == pytest.approx(1.0, abs=0.01)
        
        # 后续值应该是指数加权平均
        assert result.iloc[1] > series.iloc[0]
        assert result.iloc[4] > result.iloc[3]
    
    def test_ema_empty_series(self):
        """测试空序列."""
        series = pd.Series([])
        result = ema(series, window=5)
        assert len(result) == 0


class TestRSI:
    """测试相对强弱指标."""
    
    def test_rsi_basic(self):
        """测试基本 RSI 计算."""
        # 创建上升趋势的数据
        close = pd.Series([100, 102, 104, 106, 108, 110])
        result = rsi(close, window=2)
        
        # RSI 应该在 50-100 之间（上升趋势）
        # 前几个值可能是 NaN
        non_nan_values = result.dropna()
        if len(non_nan_values) > 0:
            assert non_nan_values.iloc[-1] > 50
    
    def test_rsi_declining(self):
        """测试下降趋势的 RSI."""
        close = pd.Series([110, 108, 106, 104, 102, 100])
        result = rsi(close, window=2)
        
        non_nan_values = result.dropna()
        if len(non_nan_values) > 0:
            assert non_nan_values.iloc[-1] < 50
    
    def test_rsi_empty_series(self):
        """测试空序列."""
        close = pd.Series([])
        result = rsi(close, window=14)
        assert len(result) == 0
    
    def test_rsi_default_window(self):
        """测试默认窗口."""
        close = pd.Series(range(1, 30))
        result = rsi(close)
        # 应该使用默认窗口 14
        assert len(result) == len(close)


class TestMACD:
    """测试 MACD 指标."""
    
    def test_macd_basic(self):
        """测试基本 MACD 计算."""
        close = pd.Series(range(100, 150))
        result = macd(close)
        
        # 应该返回 DataFrame
        assert isinstance(result, pd.DataFrame)
        assert 'macd' in result.columns
        assert 'signal' in result.columns
        assert 'histogram' in result.columns
        
        # 所有列应该有相同的长度
        assert len(result['macd']) == len(close)
        assert len(result['signal']) == len(close)
        assert len(result['histogram']) == len(close)
    
    def test_macd_custom_parameters(self):
        """测试自定义参数的 MACD."""
        close = pd.Series(range(100, 150))
        result = macd(close, fast=5, slow=10, signal=3)
        
        assert isinstance(result, pd.DataFrame)
        assert len(result) == len(close)
    
    def test_macd_empty_series(self):
        """测试空序列."""
        close = pd.Series([])
        result = macd(close)
        assert len(result) == 0
    
    def test_macd_histogram_calculation(self):
        """测试 MACD 柱状图计算."""
        close = pd.Series(range(100, 150))
        result = macd(close)
        
        # histogram 应该是 macd - signal
        calculated_histogram = result['macd'] - result['signal']
        assert np.allclose(
            result['histogram'].dropna(),
            calculated_histogram.dropna(),
            equal_nan=True
        )


class TestIndicatorsEdgeCases:
    """测试指标的边界情况."""
    
    def test_indicators_with_nan_values(self):
        """测试包含 NaN 值的序列."""
        series = pd.Series([1, 2, np.nan, 4, 5])
        
        sma_result = sma(series, window=2)
        ema_result = ema(series, window=2)
        
        # 应该能处理 NaN 值
        assert len(sma_result) == len(series)
        assert len(ema_result) == len(series)
    
    def test_indicators_with_single_value(self):
        """测试单值序列."""
        series = pd.Series([100])
        
        sma_result = sma(series, window=1)
        ema_result = ema(series, window=1)
        rsi_result = rsi(series, window=1)
        
        assert len(sma_result) == 1
        assert len(ema_result) == 1
        assert len(rsi_result) == 1
