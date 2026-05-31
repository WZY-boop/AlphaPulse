"""Strategy base class."""

from abc import ABC, abstractmethod
from typing import Dict, Any
import pandas as pd

from alphapulse.app.backtest.engine import BacktestResult


class Strategy(ABC):
    """策略基类."""
    
    @abstractmethod
    def generate_signals(self, prices: pd.DataFrame) -> pd.DataFrame:
        """生成交易信号.
        
        Args:
            prices: 价格数据 DataFrame，包含 'date', 'open', 'high', 'low', 'close', 'volume'
            
        Returns:
            包含 'signal' 列的 DataFrame，signal: 1=买入, -1=卖出, 0=持有
        """
        pass
    
    @abstractmethod
    def get_parameters(self) -> Dict[str, Any]:
        """获取策略参数.
        
        Returns:
            策略参数字典
        """
        pass
    
    @abstractmethod
    def backtest(
        self,
        prices: pd.DataFrame,
        initial_capital: float = 100000.0
    ) -> BacktestResult:
        """执行回测.
        
        Args:
            prices: 价格数据 DataFrame
            initial_capital: 初始资金
            
        Returns:
            回测结果
        """
        pass
