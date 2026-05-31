"""SMA Cross strategy implementation."""

from typing import Dict, Any
import pandas as pd

from alphapulse.app.backtest.strategies.base import Strategy
from alphapulse.app.backtest.engine import BacktestResult, backtest_sma_cross


class SMACrossStrategy(Strategy):
    """双均线交叉策略."""
    
    def __init__(self, fast: int = 5, slow: int = 20):
        """初始化策略.
        
        Args:
            fast: 快速均线周期
            slow: 慢速均线周期
        """
        self.fast = fast
        self.slow = slow
    
    def generate_signals(self, prices: pd.DataFrame) -> pd.DataFrame:
        """生成交易信号.
        
        Args:
            prices: 价格数据 DataFrame
            
        Returns:
            包含 'signal' 列的 DataFrame
        """
        df = prices.copy()
        
        # 确保日期列存在并排序
        if 'date' not in df.columns:
            df = df.reset_index()
            if 'date' not in df.columns:
                df['date'] = df.index
        
        df = df.sort_values('date').reset_index(drop=True)
        df['date'] = pd.to_datetime(df['date'])
        
        # 计算均线（使用 shift(1) 避免未来函数）
        df['sma_fast'] = df['close'].rolling(window=self.fast).mean().shift(1)
        df['sma_slow'] = df['close'].rolling(window=self.slow).mean().shift(1)
        
        # 生成交易信号
        df['signal'] = 0
        df.loc[
            (df['sma_fast'] > df['sma_slow']) & 
            (df['sma_fast'].shift(1) <= df['sma_slow'].shift(1)),
            'signal'
        ] = 1  # 买入信号（金叉）
        
        df.loc[
            (df['sma_fast'] < df['sma_slow']) & 
            (df['sma_fast'].shift(1) >= df['sma_slow'].shift(1)),
            'signal'
        ] = -1  # 卖出信号（死叉）
        
        return df[['date', 'signal']]
    
    def get_parameters(self) -> Dict[str, Any]:
        """获取策略参数.
        
        Returns:
            策略参数字典
        """
        return {
            'fast': self.fast,
            'slow': self.slow
        }
    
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
        return backtest_sma_cross(
            prices=prices,
            fast=self.fast,
            slow=self.slow,
            initial_capital=initial_capital
        )
