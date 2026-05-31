"""Backtest metrics calculation."""

from dataclasses import dataclass, field
from typing import List, Dict, Optional
import pandas as pd
import numpy as np


@dataclass
class BacktestMetrics:
    """回测指标."""
    
    total_return: float  # 总收益率
    max_drawdown: float  # 最大回撤
    sharpe_ratio: float  # 夏普比率
    win_rate: float  # 胜率
    total_cost: float = 0.0  # 总交易成本
    cost_ratio: float = 0.0  # 成本占比（总成本/初始资金）
    stop_loss_count: int = 0  # 止损次数
    take_profit_count: int = 0  # 止盈次数


@dataclass
class PortfolioMetrics(BacktestMetrics):
    """组合回测指标，继承单股票指标并添加组合特有指标."""
    
    portfolio_volatility: float = 0.0  # 组合波动率（年化）
    portfolio_correlation: float = 0.0  # 组合平均相关性
    diversification_ratio: float = 0.0  # 分散化比率（组合波动率/加权平均波动率）
    symbol_returns: Dict[str, float] = field(default_factory=dict)  # 各股票收益率
    symbol_weights: Dict[str, float] = field(default_factory=dict)  # 各股票平均权重


def calculate_metrics(
    equity_curve: pd.Series, 
    trades: List, 
    total_cost: float = 0.0,
    initial_capital: float = 100000.0
) -> BacktestMetrics:
    """计算回测指标.
    
    Args:
        equity_curve: 资金曲线
        trades: 交易记录列表
        total_cost: 总交易成本
        initial_capital: 初始资金（用于计算成本占比）
        
    Returns:
        回测指标
    """
    # 总收益率
    total_return = (equity_curve.iloc[-1] / equity_curve.iloc[0] - 1) * 100
    
    # 最大回撤
    cumulative = equity_curve / equity_curve.cummax()
    max_drawdown = (1 - cumulative.min()) * 100
    
    # 夏普比率（简化版，假设无风险利率为0）
    returns = equity_curve.pct_change().dropna()
    if returns.std() > 0:
        sharpe_ratio = (returns.mean() / returns.std()) * np.sqrt(252)
    else:
        sharpe_ratio = 0.0
    
    # 胜率（只计算卖出交易）
    sell_trades = [t for t in trades if isinstance(t, dict) and t.get('action') == 'sell']
    if sell_trades:
        winning_trades = [t for t in sell_trades if t.get('pnl', 0) > 0]
        win_rate = len(winning_trades) / len(sell_trades) * 100 if sell_trades else 0.0
    else:
        win_rate = 0.0
    
    # 成本占比
    cost_ratio = (total_cost / initial_capital * 100) if initial_capital > 0 else 0.0
    
    # 统计止损止盈次数
    stop_loss_count = sum(1 for t in sell_trades if t.get('reason') == 'stop_loss')
    take_profit_count = sum(1 for t in sell_trades if t.get('reason') == 'take_profit')
    
    return BacktestMetrics(
        total_return=total_return,
        max_drawdown=max_drawdown,
        sharpe_ratio=sharpe_ratio,
        win_rate=win_rate,
        total_cost=total_cost,
        cost_ratio=cost_ratio,
        stop_loss_count=stop_loss_count,
        take_profit_count=take_profit_count
    )


def calculate_portfolio_metrics(
    equity_curve: pd.Series,
    trades: List,
    total_cost: float = 0.0,
    initial_capital: float = 100000.0,
    position_history: Optional[Dict[str, pd.Series]] = None,
    prices_by_symbol: Optional[Dict[str, pd.DataFrame]] = None,
) -> PortfolioMetrics:
    """计算组合回测指标.
    
    Args:
        equity_curve: 组合资金曲线
        trades: 交易记录列表
        total_cost: 总交易成本
        initial_capital: 初始资金
        position_history: 各股票持仓历史 Dict[symbol, Series]
        prices_by_symbol: 各股票价格数据 Dict[symbol, DataFrame]
        
    Returns:
        组合回测指标
    """
    # 先计算基础指标
    base_metrics = calculate_metrics(equity_curve, trades, total_cost, initial_capital)
    
    # 初始化组合特有指标
    portfolio_volatility = 0.0
    portfolio_correlation = 0.0
    diversification_ratio = 0.0
    symbol_returns: Dict[str, float] = {}
    symbol_weights: Dict[str, float] = {}
    
    # 如果有持仓历史和价格数据，计算组合特有指标
    if position_history and prices_by_symbol:
        # 计算各股票的收益率序列
        returns_by_symbol: Dict[str, pd.Series] = {}
        for symbol, prices_df in prices_by_symbol.items():
            if symbol in position_history and not prices_df.empty:
                # 获取价格序列（按日期对齐）
                if 'date' in prices_df.columns:
                    prices_df = prices_df.set_index('date')
                if 'close' in prices_df.columns:
                    close_prices = prices_df['close']
                    # 计算收益率
                    returns = close_prices.pct_change().dropna()
                    returns_by_symbol[symbol] = returns
        
        if returns_by_symbol:
            # 对齐所有收益率序列的日期
            all_dates = set()
            for returns in returns_by_symbol.values():
                all_dates.update(returns.index)
            all_dates = sorted(all_dates)
            
            # 构建收益率矩阵
            returns_matrix = pd.DataFrame(index=all_dates)
            for symbol, returns in returns_by_symbol.items():
                returns_matrix[symbol] = returns.reindex(all_dates).fillna(0)
            
            # 计算组合收益率（基于持仓权重）
            if not returns_matrix.empty:
                # 计算每日持仓权重
                portfolio_returns = []
                for date in all_dates:
                    total_value = 0.0
                    weights: Dict[str, float] = {}
                    
                    # 计算当日各股票持仓价值
                    for symbol in returns_by_symbol.keys():
                        if symbol in position_history:
                            pos_series = position_history[symbol]
                            if date in pos_series.index:
                                pos_qty = pos_series.loc[date]
                                if symbol in prices_by_symbol:
                                    prices_df = prices_by_symbol[symbol]
                                    if 'date' in prices_df.columns:
                                        prices_df = prices_df.set_index('date')
                                    if 'close' in prices_df.columns and date in prices_df.index:
                                        price = prices_df.loc[date, 'close']
                                        value = pos_qty * price
                                        weights[symbol] = value
                                        total_value += value
                    
                    # 计算加权收益率
                    if total_value > 0:
                        daily_return = 0.0
                        for symbol, value in weights.items():
                            weight = value / total_value
                            if symbol in returns_matrix.columns and date in returns_matrix.index:
                                symbol_return = returns_matrix.loc[date, symbol]
                                daily_return += weight * symbol_return
                        portfolio_returns.append(daily_return)
                    else:
                        portfolio_returns.append(0.0)
                
                # 计算组合波动率（年化）
                if len(portfolio_returns) > 1:
                    portfolio_returns_series = pd.Series(portfolio_returns)
                    portfolio_volatility = portfolio_returns_series.std() * np.sqrt(252) * 100
                    
                    # 计算平均相关性
                    if len(returns_by_symbol) > 1:
                        correlation_matrix = returns_matrix.corr()
                        # 获取上三角矩阵（排除对角线）
                        upper_triangle = correlation_matrix.where(
                            np.triu(np.ones(correlation_matrix.shape), k=1).astype(bool)
                        )
                        correlations = upper_triangle.values.flatten()
                        correlations = correlations[~np.isnan(correlations)]
                        if len(correlations) > 0:
                            portfolio_correlation = float(np.mean(correlations))
                    
                    # 计算分散化比率
                    individual_volatilities = []
                    for symbol, returns in returns_by_symbol.items():
                        vol = returns.std() * np.sqrt(252) * 100
                        individual_volatilities.append(vol)
                    
                    if individual_volatilities and portfolio_volatility > 0:
                        avg_individual_vol = np.mean(individual_volatilities)
                        diversification_ratio = avg_individual_vol / portfolio_volatility if portfolio_volatility > 0 else 0.0
                
                # 计算各股票收益率和平均权重
                for symbol in returns_by_symbol.keys():
                    if symbol in position_history:
                        returns = returns_by_symbol[symbol]
                        # 计算总收益率
                        if len(returns) > 0:
                            total_ret = (1 + returns).prod() - 1
                            symbol_returns[symbol] = float(total_ret * 100)
                        
                        # 计算平均权重
                        if symbol in position_history:
                            pos_series = position_history[symbol]
                            # 简化计算：使用持仓天数的平均值
                            avg_weight = float(pos_series.mean() / pos_series.max() * 100) if pos_series.max() > 0 else 0.0
                            symbol_weights[symbol] = avg_weight
    
    return PortfolioMetrics(
        total_return=base_metrics.total_return,
        max_drawdown=base_metrics.max_drawdown,
        sharpe_ratio=base_metrics.sharpe_ratio,
        win_rate=base_metrics.win_rate,
        total_cost=base_metrics.total_cost,
        cost_ratio=base_metrics.cost_ratio,
        stop_loss_count=base_metrics.stop_loss_count,
        take_profit_count=base_metrics.take_profit_count,
        portfolio_volatility=portfolio_volatility,
        portfolio_correlation=portfolio_correlation,
        diversification_ratio=diversification_ratio,
        symbol_returns=symbol_returns,
        symbol_weights=symbol_weights,
    )
