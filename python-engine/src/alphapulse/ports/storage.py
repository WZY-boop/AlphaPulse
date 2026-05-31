"""Storage interfaces."""

from abc import ABC, abstractmethod
from pathlib import Path
import pandas as pd


class PriceStore(ABC):
    """价格数据存储接口."""
    
    @abstractmethod
    def write_prices(self, df: pd.DataFrame, symbol: str) -> Path:
        """写入价格数据.
        
        Args:
            df: 价格数据 DataFrame
            symbol: 股票代码
            
        Returns:
            写入的文件路径
        """
        pass
    
    @abstractmethod
    def query_prices(
        self,
        symbol: str,
        start: str,
        end: str
    ) -> pd.DataFrame:
        """查询价格数据.
        
        Args:
            symbol: 股票代码
            start: 开始日期 (YYYY-MM-DD)
            end: 结束日期 (YYYY-MM-DD)
            
        Returns:
            价格数据 DataFrame
        """
        pass
