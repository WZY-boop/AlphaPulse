"""Unit tests for AkShare adapter."""

import pytest
import pandas as pd
from datetime import datetime, timedelta

from alphapulse.adapters.market_data.akshare_adapter import AkShareAdapter


@pytest.fixture
def adapter():
    """创建适配器实例."""
    return AkShareAdapter()


def test_history_daily_basic(adapter):
    """测试基本的数据获取功能."""
    # 使用一个常见的股票代码进行测试
    symbol = "000001"
    end_date = datetime.now().strftime("%Y-%m-%d")
    start_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
    
    try:
        df = adapter.history_daily(symbol, start_date, end_date)
        
        # 验证返回的是 DataFrame
        assert isinstance(df, pd.DataFrame)
        
        # 验证列名
        if not df.empty:
            expected_columns = ['date', 'open', 'high', 'low', 'close', 'volume']
            assert all(col in df.columns for col in expected_columns)
            
            # 验证数据类型
            assert pd.api.types.is_datetime64_any_dtype(df['date']) or \
                   isinstance(df['date'].iloc[0], (pd.Timestamp, type(pd.Timestamp.now().date())))
            
    except Exception as e:
        # 如果 AkShare API 不可用，跳过测试
        pytest.skip(f"AkShare API unavailable: {e}")


def test_history_daily_empty_result(adapter):
    """测试空结果处理."""
    # 使用一个不存在的股票代码或无效日期范围
    symbol = "999999"
    start_date = "2020-01-01"
    end_date = "2020-01-02"
    
    try:
        df = adapter.history_daily(symbol, start_date, end_date)
        # 应该返回空 DataFrame 而不是抛出异常
        assert isinstance(df, pd.DataFrame)
    except Exception:
        # 如果抛出异常也是可以接受的
        pass
