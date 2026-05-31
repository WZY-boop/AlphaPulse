"""Market data provider interface."""

from abc import ABC, abstractmethod
import pandas as pd


class MarketDataProvider(ABC):
    """市场数据提供者接口."""
    
    @abstractmethod
    def history_daily(
        self,
        symbol: str,
        start_date: str,
        end_date: str
    ) -> pd.DataFrame:
        """获取历史日线数据.
        
        Args:
            symbol: 股票代码
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            
        Returns:
            DataFrame with columns: date, open, high, low, close, volume
        """
        pass
