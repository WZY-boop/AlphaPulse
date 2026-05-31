"""Backtest engine implementation."""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np

from alphapulse.domain.portfolio.metrics import (
    BacktestMetrics,
    PortfolioMetrics,
    calculate_metrics,
    calculate_portfolio_metrics,
)
from alphapulse.domain.models import CostConfig, StopLossTakeProfit


@dataclass
class Position:
    """单只股票持仓."""

    symbol: str
    quantity: int
    buy_price: float


@dataclass
class Trade:
    """交易记录."""
    
    date: pd.Timestamp
    symbol: str
    action: str  # 'buy' or 'sell'
    price: float
    quantity: int
    pnl: float = 0.0  # 盈亏（卖出时计算）
    cost: float = 0.0  # 交易成本
    reason: str = 'signal'  # 交易原因：'signal'(信号), 'stop_loss'(止损), 'take_profit'(止盈)


@dataclass
class BacktestResult:
    """回测结果."""

    equity_curve: pd.Series  # 资金曲线
    trades: List[Trade]  # 交易记录
    metrics: BacktestMetrics  # 回测指标


@dataclass
class PortfolioBacktestResult:
    """组合回测结果."""

    equity_curve: pd.Series  # 组合资金曲线
    trades: List[Trade]  # 所有交易记录
    metrics: PortfolioMetrics  # 组合整体指标（包含组合特有指标）
    symbols: List[str]  # 回测的股票列表
    position_history: Dict[str, pd.Series] = field(default_factory=dict)  # 各股票持仓数量随时间变化


def backtest_sma_cross(
    prices: pd.DataFrame,
    fast: int = 5,
    slow: int = 20,
    initial_capital: float = 100000.0,
    cost_config: Optional[CostConfig] = None,
    stop_loss_take_profit: Optional[StopLossTakeProfit] = None
) -> BacktestResult:
    """双均线交叉策略回测.
    
    Args:
        prices: 价格数据 DataFrame，必须包含 'date', 'close' 列
        fast: 快速均线周期
        slow: 慢速均线周期
        initial_capital: 初始资金
        cost_config: 交易成本配置，如果为None则使用默认配置
        stop_loss_take_profit: 止损止盈配置，如果为None则不启用止损止盈
        
    Returns:
        回测结果
    """
    # 使用默认成本配置（如果未提供）
    if cost_config is None:
        cost_config = CostConfig()
    
    # 如果提供了止损止盈配置，则启用止损止盈检查
    enable_stop_loss_take_profit = stop_loss_take_profit is not None
    if prices.empty or 'close' not in prices.columns:
        raise ValueError("Prices DataFrame must contain 'close' column")
    
    # 确保日期列存在并排序
    if 'date' not in prices.columns:
        prices = prices.reset_index()
        if 'date' not in prices.columns:
            prices['date'] = prices.index
    
    prices = prices.sort_values('date').reset_index(drop=True)
    prices['date'] = pd.to_datetime(prices['date'])
    
    # 计算均线（使用 shift(1) 避免未来函数）
    prices['sma_fast'] = prices['close'].rolling(window=fast).mean().shift(1)
    prices['sma_slow'] = prices['close'].rolling(window=slow).mean().shift(1)
    
    # 生成交易信号
    prices['signal'] = 0
    prices.loc[
        (prices['sma_fast'] > prices['sma_slow']) & 
        (prices['sma_fast'].shift(1) <= prices['sma_slow'].shift(1)),
        'signal'
    ] = 1  # 买入信号（金叉）
    
    prices.loc[
        (prices['sma_fast'] < prices['sma_slow']) & 
        (prices['sma_fast'].shift(1) >= prices['sma_slow'].shift(1)),
        'signal'
    ] = -1  # 卖出信号（死叉）
    
    # 初始化回测状态
    cash = initial_capital
    position = 0  # 持仓数量
    buy_price = 0.0  # 买入价格（用于计算盈亏）
    trades: List[Trade] = []
    equity_curve = []
    total_cost = 0.0  # 累计交易成本
    
    # 遍历每个交易日
    for idx, row in prices.iterrows():
        current_price = row['close']
        signal = row['signal']
        
        # 验证价格有效性
        if current_price <= 0 or not pd.notna(current_price):
            # 价格无效，跳过该交易日
            current_value = cash + position * (buy_price if buy_price > 0 else 0)
            equity_curve.append(current_value)
            continue
        
        # 检查止损止盈（在检查信号之前，优先处理止损止盈）
        if enable_stop_loss_take_profit and position > 0 and buy_price > 0:
            should_sell = False
            sell_reason = 'signal'
            
            # 检查止损
            if stop_loss_take_profit.should_stop_loss(buy_price, current_price):
                should_sell = True
                sell_reason = 'stop_loss'
            # 检查止盈（如果未触发止损）
            elif stop_loss_take_profit.should_take_profit(buy_price, current_price):
                should_sell = True
                sell_reason = 'take_profit'
            
            if should_sell:
                # 强制卖出（止损或止盈）
                actual_price = cost_config.get_sell_price_with_slippage(current_price)
                
                # 验证卖出价格有效性
                if actual_price <= 0:
                    # 价格无效，跳过卖出
                    current_value = cash + position * current_price
                    equity_curve.append(current_value)
                    continue
                
                trade_cost = cost_config.calculate_sell_cost(actual_price, position)
                revenue = actual_price * position - trade_cost
                
                # 验证收入不为负数
                if revenue < 0:
                    # 收入为负，可能是计算错误，跳过卖出
                    current_value = cash + position * current_price
                    equity_curve.append(current_value)
                    continue
                
                cash += revenue
                
                # 计算盈亏
                pnl = (actual_price - buy_price) * position - trade_cost
                total_cost += trade_cost
                
                trades.append(Trade(
                    date=row['date'],
                    symbol=row.get('symbol', 'UNKNOWN'),
                    action='sell',
                    price=actual_price,
                    quantity=position,
                    pnl=pnl,
                    cost=trade_cost,
                    reason=sell_reason
                ))
                
                position = 0
                buy_price = 0.0
                # 止损止盈卖出后，不再处理信号，继续下一个交易日
                current_value = cash + position * current_price
                equity_curve.append(current_value)
                continue
        
        # 执行交易
        if signal == 1 and position == 0:  # 买入
            # 全仓买入
            # 实际买入价格（考虑滑点）
            actual_price = cost_config.get_buy_price_with_slippage(current_price)
            
            # 验证买入价格有效性
            if actual_price <= 0:
                # 价格无效，跳过买入
                current_value = cash + position * current_price
                equity_curve.append(current_value)
                continue
            
            # 估算每100股的总成本（价格 + 手续费）
            cost_per_100 = actual_price * 100 + cost_config.calculate_buy_cost(actual_price, 100)
            
            # 检查是否有足够资金买入至少1手（100股）
            if cash < cost_per_100:
                # 资金不足，无法买入
                current_value = cash + position * current_price
                equity_curve.append(current_value)
                continue
            
            # 按手买入（100股为1手），考虑成本和滑点
            quantity = int(cash / cost_per_100) * 100
            if quantity > 0:
                # 计算买入成本（佣金和过户费）
                trade_cost = cost_config.calculate_buy_cost(actual_price, quantity)
                total_amount = actual_price * quantity + trade_cost
                
                # 检查资金是否足够
                if total_amount <= cash:
                    cash -= total_amount
                    position = quantity
                    buy_price = actual_price
                    total_cost += trade_cost
                    
                    trades.append(Trade(
                        date=row['date'],
                        symbol=row.get('symbol', 'UNKNOWN'),
                        action='buy',
                        price=actual_price,
                        quantity=quantity,
                        cost=trade_cost,
                        reason='signal'
                    ))
        
        elif signal == -1 and position > 0:  # 卖出
            # 全仓卖出
            # 实际卖出价格（考虑滑点）
            actual_price = cost_config.get_sell_price_with_slippage(current_price)
            
            # 验证卖出价格有效性
            if actual_price <= 0:
                # 价格无效，跳过卖出
                current_value = cash + position * current_price
                equity_curve.append(current_value)
                continue
            
            # 计算卖出成本（佣金、印花税和过户费）
            trade_cost = cost_config.calculate_sell_cost(actual_price, position)
            revenue = actual_price * position - trade_cost
            
            # 验证收入不为负数（防止计算错误）
            if revenue < 0:
                # 收入为负，可能是计算错误，跳过卖出
                current_value = cash + position * current_price
                equity_curve.append(current_value)
                continue
            
            cash += revenue
            
            # 计算盈亏（基于实际成交价格，买入成本已在买入时扣除）
            pnl = (actual_price - buy_price) * position - trade_cost
            total_cost += trade_cost
            
            trades.append(Trade(
                date=row['date'],
                symbol=row.get('symbol', 'UNKNOWN'),
                action='sell',
                price=actual_price,
                quantity=position,
                pnl=pnl,
                cost=trade_cost,
                reason='signal'
            ))
            
            position = 0
            buy_price = 0.0
        
        # 计算当前账户净值
        current_value = cash + position * current_price
        equity_curve.append(current_value)
    
    # 创建资金曲线 Series
    equity_series = pd.Series(equity_curve, index=prices['date'])
    
    # 计算回测指标
    # 转换 trades 为字典列表以便计算指标
    trades_dict = [
        {
            'date': t.date,
            'symbol': t.symbol,
            'action': t.action,
            'price': t.price,
            'quantity': t.quantity,
            'pnl': t.pnl,
            'cost': t.cost,
            'reason': t.reason
        }
        for t in trades
    ]
    
    # 只计算卖出交易的盈亏（用于胜率计算）
    sell_trades = [t for t in trades_dict if t['action'] == 'sell']
    metrics = calculate_metrics(equity_series, sell_trades, total_cost, initial_capital)
    
    return BacktestResult(
        equity_curve=equity_series,
        trades=trades,
        metrics=metrics
    )


def backtest_portfolio_sma_cross(
    prices_by_symbol: Dict[str, pd.DataFrame],
    fast: int = 5,
    slow: int = 20,
    initial_capital: float = 100000.0,
    cost_config: Optional[CostConfig] = None,
    stop_loss_take_profit: Optional[StopLossTakeProfit] = None,
    allocation_mode: str = "equal_weight"
) -> PortfolioBacktestResult:
    """组合双均线交叉策略回测.

    支持多股票组合回测，每只股票独立计算SMA信号，支持动态调仓。
    当多只股票同时出现买入信号时，按等权重分配可用资金。

    Args:
        prices_by_symbol: 各股票价格数据 Dict[symbol, DataFrame]，每个DataFrame需包含 'date', 'close'
        fast: 快速均线周期
        slow: 慢速均线周期
        initial_capital: 初始资金
        cost_config: 交易成本配置
        stop_loss_take_profit: 止损止盈配置
        allocation_mode: 资金分配模式，目前支持 "equal_weight"（等权重）

    Returns:
        组合回测结果
    """
    if cost_config is None:
        cost_config = CostConfig()
    enable_stop_loss_take_profit = stop_loss_take_profit is not None
    if stop_loss_take_profit is None:
        stop_loss_take_profit = StopLossTakeProfit()

    if not prices_by_symbol:
        raise ValueError("prices_by_symbol 不能为空")

    # 预处理：为每只股票计算信号并统一日期
    signals_by_symbol: Dict[str, pd.DataFrame] = {}
    close_by_symbol: Dict[str, pd.Series] = {}

    for symbol, prices in prices_by_symbol.items():
        if prices.empty or "close" not in prices.columns:
            raise ValueError(f"股票 {symbol} 的价格数据必须包含 'close' 列且不能为空")

        df = prices.copy()
        if "date" not in df.columns:
            df = df.reset_index()
            if "date" not in df.columns:
                df["date"] = df.index
        df = df.sort_values("date").reset_index(drop=True)
        df["date"] = pd.to_datetime(df["date"])
        df["symbol"] = symbol

        # 计算均线和信号
        df["sma_fast"] = df["close"].rolling(window=fast).mean().shift(1)
        df["sma_slow"] = df["close"].rolling(window=slow).mean().shift(1)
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

        signals_by_symbol[symbol] = df[["date", "symbol", "close", "signal"]]
        close_by_symbol[symbol] = df.set_index("date")["close"]

    # 合并所有日期（并集）
    all_dates = pd.concat(
        [s["date"] for s in signals_by_symbol.values()], ignore_index=True
    ).drop_duplicates().sort_values().reset_index(drop=True)

    # 构建每日价格面板（前向填充缺失）
    close_panel = pd.DataFrame(
        {sym: close_by_symbol[sym].reindex(all_dates).ffill().bfill() for sym in close_by_symbol}
    )
    close_panel.index = pd.to_datetime(all_dates)

    # 构建每日信号面板
    signal_panel = pd.DataFrame(index=close_panel.index)
    for symbol, sig_df in signals_by_symbol.items():
        sig_series = sig_df.set_index("date")["signal"].reindex(close_panel.index).ffill().fillna(0)
        signal_panel[symbol] = sig_series.astype(int)

    # 初始化组合状态
    cash = initial_capital
    positions: Dict[str, Position] = {}  # symbol -> Position
    trades: List[Trade] = []
    equity_curve = []
    total_cost = 0.0
    position_history: Dict[str, List] = {sym: [] for sym in prices_by_symbol}

    for date_idx, row_date in enumerate(close_panel.index):
        row_close = close_panel.loc[row_date]
        row_signal = signal_panel.loc[row_date]

        # 1. 先处理卖出（止损止盈优先，再处理信号卖出）
        for symbol in list(positions.keys()):
            pos = positions[symbol]
            current_price = row_close.get(symbol)
            if current_price is None or pd.isna(current_price) or current_price <= 0:
                current_price = pos.buy_price  # 无价格时用成本价估算

            should_sell = False
            sell_reason = "signal"

            if enable_stop_loss_take_profit and pos.quantity > 0 and pos.buy_price > 0:
                if stop_loss_take_profit.should_stop_loss(pos.buy_price, current_price):
                    should_sell = True
                    sell_reason = "stop_loss"
                elif stop_loss_take_profit.should_take_profit(pos.buy_price, current_price):
                    should_sell = True
                    sell_reason = "take_profit"

            if not should_sell and row_signal.get(symbol, 0) == -1:
                should_sell = True

            if should_sell and pos.quantity > 0:
                actual_price = cost_config.get_sell_price_with_slippage(current_price)
                if actual_price <= 0:
                    continue
                trade_cost = cost_config.calculate_sell_cost(actual_price, pos.quantity)
                revenue = actual_price * pos.quantity - trade_cost
                if revenue < 0:
                    continue
                cash += revenue
                pnl = (actual_price - pos.buy_price) * pos.quantity - trade_cost
                total_cost += trade_cost
                trades.append(
                    Trade(
                        date=row_date,
                        symbol=symbol,
                        action="sell",
                        price=actual_price,
                        quantity=pos.quantity,
                        pnl=pnl,
                        cost=trade_cost,
                        reason=sell_reason,
                    )
                )
                del positions[symbol]

        # 2. 处理买入：收集有买入信号的股票
        buy_candidates = [
            sym
            for sym in prices_by_symbol
            if row_signal.get(sym, 0) == 1 and sym not in positions
        ]

        if buy_candidates and cash > 0:
            # 根据分配模式分配资金
            n_buy = len(buy_candidates)
            if allocation_mode == "equal_weight":
                # 等权重分配：每只股票分配相同资金
                alloc_cash = cash / n_buy
            elif allocation_mode == "fixed_weight":
                # 固定权重分配：每只股票分配固定比例（默认等权重）
                alloc_cash = cash / n_buy
            else:
                # 默认等权重
                alloc_cash = cash / n_buy

            for symbol in buy_candidates:
                current_price = row_close.get(symbol)
                if current_price is None or pd.isna(current_price) or current_price <= 0:
                    continue
                actual_price = cost_config.get_buy_price_with_slippage(current_price)
                if actual_price <= 0:
                    continue
                cost_per_100 = actual_price * 100 + cost_config.calculate_buy_cost(
                    actual_price, 100
                )
                if alloc_cash < cost_per_100:
                    continue
                quantity = int(alloc_cash / cost_per_100) * 100
                if quantity <= 0:
                    continue
                trade_cost = cost_config.calculate_buy_cost(actual_price, quantity)
                total_amount = actual_price * quantity + trade_cost
                if total_amount > cash:
                    quantity = int(cash / cost_per_100) * 100
                    if quantity <= 0:
                        continue
                    trade_cost = cost_config.calculate_buy_cost(actual_price, quantity)
                    total_amount = actual_price * quantity + trade_cost
                if total_amount <= cash:
                    cash -= total_amount
                    total_cost += trade_cost
                    positions[symbol] = Position(
                        symbol=symbol, quantity=quantity, buy_price=actual_price
                    )
                    trades.append(
                        Trade(
                            date=row_date,
                            symbol=symbol,
                            action="buy",
                            price=actual_price,
                            quantity=quantity,
                            cost=trade_cost,
                            reason="signal",
                        )
                    )

        # 3. 计算当日组合净值
        position_value = 0.0
        for pos in positions.values():
            p = row_close.get(pos.symbol)
            position_value += pos.quantity * (
                p if p is not None and not pd.isna(p) and p > 0 else pos.buy_price
            )

        total_value = cash + position_value
        equity_curve.append(total_value)

        for sym in prices_by_symbol:
            pos = positions.get(sym)
            position_history[sym].append(pos.quantity if pos else 0)

    equity_series = pd.Series(equity_curve, index=close_panel.index)
    position_history_series = {
        sym: pd.Series(hist, index=close_panel.index)
        for sym, hist in position_history.items()
    }

    trades_dict = [
        {
            "date": t.date,
            "symbol": t.symbol,
            "action": t.action,
            "price": t.price,
            "quantity": t.quantity,
            "pnl": t.pnl,
            "cost": t.cost,
            "reason": t.reason,
        }
        for t in trades
    ]
    sell_trades = [t for t in trades_dict if t["action"] == "sell"]
    
    # 使用组合指标计算函数
    metrics = calculate_portfolio_metrics(
        equity_series,
        sell_trades,
        total_cost,
        initial_capital,
        position_history=position_history_series,
        prices_by_symbol=prices_by_symbol,
    )

    return PortfolioBacktestResult(
        equity_curve=equity_series,
        trades=trades,
        metrics=metrics,
        symbols=list(prices_by_symbol.keys()),
        position_history=position_history_series,
    )
