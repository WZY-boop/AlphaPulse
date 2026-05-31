"""Backtest API router."""

from fastapi import APIRouter, Depends
from typing import Dict, Any
import asyncio
import os
import pandas as pd
from starlette.concurrency import run_in_threadpool

from alphapulse.api.dependencies import get_price_store
from alphapulse.api.schemas.backtests import BacktestRequest, PortfolioBacktestRequest
from alphapulse.api.middleware.error_handler import BusinessException, ErrorCode
from alphapulse.ports.storage import PriceStore
from alphapulse.app.backtest.engine import backtest_sma_cross, backtest_portfolio_sma_cross
from alphapulse.domain.models import CostConfig, StopLossTakeProfit
from alphapulse.common.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/v1/backtests", tags=["backtests"])


@router.post("/run")
async def run_backtest(
    request: BacktestRequest,
    price_store: PriceStore = Depends(get_price_store)
):
    """执行回测.
    
    请求体示例:
    {
        "symbol": "000001",
        "strategy": "sma_cross",
        "fast": 5,
        "slow": 20,
        "initial_capital": 100000,
        "start": "2023-01-01",
        "end": "2023-12-31"
    }
    
    Args:
        request: 回测请求参数
        price_store: 价格数据存储适配器
        
    Returns:
        回测结果
    """
    timeout_seconds = float(os.getenv("BACKTEST_TIMEOUT_SECONDS", "60"))

    def _run() -> Dict[str, Any]:
        symbol = request.symbol
        strategy = request.strategy
        start = request.start.isoformat()
        end = request.end.isoformat()
        initial_capital = request.initial_capital

        try:
            logger.info(
                "开始回测: symbol=%s, strategy=%s, start=%s, end=%s",
                symbol,
                strategy,
                start,
                end,
            )

            # 获取价格数据（DuckDB/Pandas：阻塞）
            df = price_store.query_prices(symbol=symbol, start=start, end=end)

            if df.empty:
                raise BusinessException(
                    ErrorCode.DATA_NOT_FOUND,
                    f"未找到股票 {symbol} 在 {start} 到 {end} 之间的价格数据",
                )

            # 确保日期列存在
            if "date" not in df.columns:
                df = df.reset_index()

            df = df.sort_values("date").reset_index(drop=True)
            df["date"] = pd.to_datetime(df["date"])

            # 添加 symbol 列
            df["symbol"] = symbol

            # 构建成本配置
            cost_config = None
            if (
                request.commission_rate is not None
                or request.stamp_tax_rate is not None
                or request.transfer_fee_rate is not None
                or request.slippage_rate is not None
            ):
                cost_config = CostConfig(
                    commission_rate=request.commission_rate if request.commission_rate is not None else 0.0003,
                    stamp_tax_rate=request.stamp_tax_rate if request.stamp_tax_rate is not None else 0.001,
                    transfer_fee_rate=request.transfer_fee_rate if request.transfer_fee_rate is not None else 0.00002,
                    slippage_rate=request.slippage_rate if request.slippage_rate is not None else 0.001,
                )

            # 构建止损止盈配置
            stop_loss_take_profit = None
            if request.stop_loss_ratio is not None or request.take_profit_ratio is not None:
                stop_loss_take_profit = StopLossTakeProfit(
                    stop_loss_ratio=request.stop_loss_ratio if request.stop_loss_ratio is not None else -0.05,
                    take_profit_ratio=request.take_profit_ratio if request.take_profit_ratio is not None else 0.10,
                )

            # 根据策略类型执行回测（重计算：阻塞）
            if strategy == "sma_cross":
                result = backtest_sma_cross(
                    prices=df,
                    fast=request.fast,
                    slow=request.slow,
                    initial_capital=initial_capital,
                    cost_config=cost_config,
                    stop_loss_take_profit=stop_loss_take_profit,
                )
            else:
                raise BusinessException(
                    ErrorCode.STRATEGY_INVALID,
                    f"不支持的策略: {strategy}. 支持的策略: sma_cross",
                )

            # 转换结果为 JSON 格式
            equity_curve = result.equity_curve
            equity_dates = equity_curve.index.strftime("%Y-%m-%d").tolist()
            equity_values = equity_curve.tolist()

            trades_data = []
            for trade in result.trades:
                trades_data.append(
                    {
                        "date": trade.date.strftime("%Y-%m-%d"),
                        "symbol": trade.symbol,
                        "action": trade.action,
                        "price": trade.price,
                        "quantity": trade.quantity,
                        "pnl": trade.pnl,
                        "cost": trade.cost,
                        "reason": trade.reason,
                    }
                )

            logger.info(
                "回测完成: symbol=%s, strategy=%s, total_return=%.2f%%",
                symbol,
                strategy,
                result.metrics.total_return * 100,
            )

            return {
                "symbol": symbol,
                "strategy": strategy,
                "start": start,
                "end": end,
                "initial_capital": initial_capital,
                "equity_curve": {"dates": equity_dates, "values": equity_values},
                "trades": trades_data,
                "metrics": {
                    "total_return": result.metrics.total_return,
                    "max_drawdown": result.metrics.max_drawdown,
                    "sharpe_ratio": result.metrics.sharpe_ratio,
                    "win_rate": result.metrics.win_rate,
                    "total_cost": result.metrics.total_cost,
                    "cost_ratio": result.metrics.cost_ratio,
                    "stop_loss_count": result.metrics.stop_loss_count,
                    "take_profit_count": result.metrics.take_profit_count,
                },
            }
        except BusinessException:
            raise
        except Exception as e:
            # 记录内部错误，返回统一的业务异常，避免将详细异常信息暴露给客户端
            logger.error("回测执行失败: symbol=%s, error=%s", symbol, str(e), exc_info=True)
            raise BusinessException(
                ErrorCode.BACKTEST_FAILED,
                "回测执行失败，请稍后重试",
            )

    try:
        return await asyncio.wait_for(run_in_threadpool(_run), timeout=timeout_seconds)
    except asyncio.TimeoutError:
        raise BusinessException(
            ErrorCode.BACKTEST_FAILED,
            f"回测执行超时（>{timeout_seconds:.0f}s），请缩小时间范围或稍后重试",
        )


@router.post("/run-portfolio")
async def run_portfolio_backtest(
    request: PortfolioBacktestRequest,
    price_store: PriceStore = Depends(get_price_store)
):
    """执行组合回测.

    请求体示例:
    {
        "symbols": ["000001", "000002", "600000"],
        "strategy": "sma_cross",
        "fast": 5,
        "slow": 20,
        "initial_capital": 100000,
        "start": "2023-01-01",
        "end": "2023-12-31"
    }

    Args:
        request: 组合回测请求参数
        price_store: 价格数据存储适配器

    Returns:
        组合回测结果
    """
    timeout_seconds = float(os.getenv("BACKTEST_TIMEOUT_SECONDS", "60"))

    def _run() -> Dict[str, Any]:
        symbols = request.symbols
        strategy = request.strategy
        start = request.start.isoformat()
        end = request.end.isoformat()
        initial_capital = request.initial_capital

        try:
            logger.info(
                "开始组合回测: symbols=%s, strategy=%s, start=%s, end=%s",
                symbols,
                strategy,
                start,
                end,
            )

            # 获取各股票价格数据（DuckDB/Pandas：阻塞）
            prices_by_symbol = {}
            for symbol in symbols:
                df = price_store.query_prices(symbol=symbol, start=start, end=end)
                if df.empty:
                    raise BusinessException(
                        ErrorCode.DATA_NOT_FOUND,
                        f"未找到股票 {symbol} 在 {start} 到 {end} 之间的价格数据",
                    )
                if "date" not in df.columns:
                    df = df.reset_index()
                df = df.sort_values("date").reset_index(drop=True)
                df["date"] = pd.to_datetime(df["date"])
                prices_by_symbol[symbol] = df

            # 构建成本配置
            cost_config = None
            if (
                request.commission_rate is not None
                or request.stamp_tax_rate is not None
                or request.transfer_fee_rate is not None
                or request.slippage_rate is not None
            ):
                cost_config = CostConfig(
                    commission_rate=request.commission_rate if request.commission_rate is not None else 0.0003,
                    stamp_tax_rate=request.stamp_tax_rate if request.stamp_tax_rate is not None else 0.001,
                    transfer_fee_rate=request.transfer_fee_rate if request.transfer_fee_rate is not None else 0.00002,
                    slippage_rate=request.slippage_rate if request.slippage_rate is not None else 0.001,
                )

            # 构建止损止盈配置
            stop_loss_take_profit = None
            if request.stop_loss_ratio is not None or request.take_profit_ratio is not None:
                stop_loss_take_profit = StopLossTakeProfit(
                    stop_loss_ratio=request.stop_loss_ratio if request.stop_loss_ratio is not None else -0.05,
                    take_profit_ratio=request.take_profit_ratio if request.take_profit_ratio is not None else 0.10,
                )

            # 重计算：阻塞
            if strategy == "sma_cross":
                result = backtest_portfolio_sma_cross(
                    prices_by_symbol=prices_by_symbol,
                    fast=request.fast,
                    slow=request.slow,
                    initial_capital=initial_capital,
                    cost_config=cost_config,
                    stop_loss_take_profit=stop_loss_take_profit,
                    allocation_mode=request.allocation_mode,
                )
            else:
                raise BusinessException(
                    ErrorCode.STRATEGY_INVALID,
                    f"不支持的策略: {strategy}. 支持的策略: sma_cross",
                )

            # 转换结果为 JSON 格式
            equity_curve = result.equity_curve
            equity_dates = equity_curve.index.strftime("%Y-%m-%d").tolist()
            equity_values = equity_curve.tolist()

            trades_data = []
            for trade in result.trades:
                trades_data.append(
                    {
                        "date": trade.date.strftime("%Y-%m-%d"),
                        "symbol": trade.symbol,
                        "action": trade.action,
                        "price": trade.price,
                        "quantity": trade.quantity,
                        "pnl": trade.pnl,
                        "cost": trade.cost,
                        "reason": trade.reason,
                    }
                )

            # 持仓历史（各股票每日持仓数量）
            position_history = {}
            for sym, series in result.position_history.items():
                position_history[sym] = {
                    "dates": series.index.strftime("%Y-%m-%d").tolist(),
                    "values": series.tolist(),
                }

            logger.info(
                "组合回测完成: symbols=%s, strategy=%s, total_return=%.2f%%",
                symbols,
                strategy,
                result.metrics.total_return,
            )

            return {
                "symbols": result.symbols,
                "strategy": strategy,
                "start": start,
                "end": end,
                "initial_capital": initial_capital,
                "equity_curve": {"dates": equity_dates, "values": equity_values},
                "trades": trades_data,
                "position_history": position_history,
                "metrics": {
                    "total_return": result.metrics.total_return,
                    "max_drawdown": result.metrics.max_drawdown,
                    "sharpe_ratio": result.metrics.sharpe_ratio,
                    "win_rate": result.metrics.win_rate,
                    "total_cost": result.metrics.total_cost,
                    "cost_ratio": result.metrics.cost_ratio,
                    "stop_loss_count": result.metrics.stop_loss_count,
                    "take_profit_count": result.metrics.take_profit_count,
                    "portfolio_volatility": result.metrics.portfolio_volatility,
                    "portfolio_correlation": result.metrics.portfolio_correlation,
                    "diversification_ratio": result.metrics.diversification_ratio,
                    "symbol_returns": result.metrics.symbol_returns,
                    "symbol_weights": result.metrics.symbol_weights,
                },
            }
        except BusinessException:
            raise
        except Exception as e:
            symbols_str = ",".join(request.symbols) if request else "?"
            # 记录内部错误，返回统一的业务异常，避免将详细异常信息暴露给客户端
            logger.error(
                "组合回测执行失败: symbols=%s, error=%s",
                symbols_str,
                str(e),
                exc_info=True,
            )
            raise BusinessException(
                ErrorCode.BACKTEST_FAILED,
                "组合回测执行失败，请稍后重试",
            )

    try:
        return await asyncio.wait_for(run_in_threadpool(_run), timeout=timeout_seconds)
    except asyncio.TimeoutError:
        raise BusinessException(
            ErrorCode.BACKTEST_FAILED,
            f"组合回测执行超时（>{timeout_seconds:.0f}s），请缩小时间范围或稍后重试",
        )
