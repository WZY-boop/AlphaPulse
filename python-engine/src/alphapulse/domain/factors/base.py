"""Base factor class."""

from abc import ABC, abstractmethod
import pandas as pd


class Factor(ABC):
    """因子基类."""
    
    @abstractmethod
    def compute(self, data: pd.DataFrame) -> pd.Series:
        """计算因子值.
        
        Args:
            data: 输入数据
            
        Returns:
            因子值序列
        """
        pass
