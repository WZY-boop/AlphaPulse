"""Portfolio strategy - multi-stock SMA cross with dynamic rebalancing."""

from typing import Dict, Any, Optional
import pandas as pd

from alphapulse.app.backtest.engine import (
    PortfolioBacktestResult,
    backtest_portfolio_sma_cross,
)
from alphapulse.domain.models import CostConfig, StopLossTakeProfit


class PortfolioSMACrossStrategy:
    """组合双均线交叉策略.

    对多只股票分别计算SMA交叉信号，支持动态调仓。
    当多只股票同时出现买入信号时，按等权重分配可用资金。
    """

    def __init__(
        self,
        fast: int = 5,
        slow: int = 20,
        allocation_mode: str = "equal_weight",
    ):
        """初始化策略.

        Args:
            fast: 快速均线周期
            slow: 慢速均线周期
            allocation_mode: 资金分配模式，支持 "equal_weight"
        """
        self.fast = fast
        self.slow = slow
        self.allocation_mode = allocation_mode

    def backtest(
        self,
        prices_by_symbol: Dict[str, pd.DataFrame],
        initial_capital: float = 100000.0,
        cost_config: Optional[CostConfig] = None,
        stop_loss_take_profit: Optional[StopLossTakeProfit] = None,
    ) -> PortfolioBacktestResult:
        """执行组合回测.

        Args:
            prices_by_symbol: 各股票价格数据 Dict[symbol, DataFrame]
            initial_capital: 初始资金
            cost_config: 交易成本配置
            stop_loss_take_profit: 止损止盈配置

        Returns:
            组合回测结果
        """
        return backtest_portfolio_sma_cross(
            prices_by_symbol=prices_by_symbol,
            fast=self.fast,
            slow=self.slow,
            initial_capital=initial_capital,
            cost_config=cost_config,
            stop_loss_take_profit=stop_loss_take_profit,
            allocation_mode=self.allocation_mode,
        )

    def get_parameters(self) -> Dict[str, Any]:
        """获取策略参数.
        
        Returns:
            策略参数字典，包含：
            - fast: 快速均线周期
            - slow: 慢速均线周期
            - allocation_mode: 资金分配模式
        """
        return {
            "fast": self.fast,
            "slow": self.slow,
            "allocation_mode": self.allocation_mode,
        }
    
    def generate_signals(
        self, prices_by_symbol: Dict[str, pd.DataFrame]
    ) -> Dict[str, pd.DataFrame]:
        """为每只股票生成交易信号.
        
        Args:
            prices_by_symbol: 各股票价格数据 Dict[symbol, DataFrame]
            
        Returns:
            各股票信号数据 Dict[symbol, DataFrame]，每个DataFrame包含 'date', 'signal' 列
        """
        signals_by_symbol: Dict[str, pd.DataFrame] = {}
        
        for symbol, prices in prices_by_symbol.items():
            if prices.empty or "close" not in prices.columns:
                continue
            
            df = prices.copy()
            if "date" not in df.columns:
                df = df.reset_index()
                if "date" not in df.columns:
                    df["date"] = df.index
            df = df.sort_values("date").reset_index(drop=True)
            df["date"] = pd.to_datetime(df["date"])
            
            # 计算均线和信号
            df["sma_fast"] = df["close"].rolling(window=self.fast).mean().shift(1)
            df["sma_slow"] = df["close"].rolling(window=self.slow).mean().shift(1)
            df["signal"] = 0
            df.loc[
                (df["sma_fast"] > df["sma_slow"])
                & (df["sma_fast"].shift(1) <= df["sma_slow"].shift(1)),
                "signal",
            ] = 1
            df.loc[
                (df["sma_fast"] < df["sma_slow"])
                & (df["sma_fast"].shift(1) >= df["sma_slow"].shift(1)),
                "signal",
            ] = -1
            
            signals_by_symbol[symbol] = df[["date", "signal"]]
        
        return signals_by_symbol