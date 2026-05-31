"""Technical indicators API router."""

from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any, Optional
import pandas as pd
from starlette.concurrency import run_in_threadpool

from alphapulse.api.dependencies import get_price_store
from alphapulse.api.middleware.error_handler import BusinessException, ErrorCode
from alphapulse.api.schemas.indicators import IndicatorRequest
from alphapulse.ports.storage import PriceStore
from alphapulse.domain.indicators import sma, ema, rsi, macd
from alphapulse.common.cache import cache_result
from alphapulse.common.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/v1/indicators", tags=["indicators"])


@router.post("/compute")
async def compute_indicator(
    request: IndicatorRequest,
    price_store: PriceStore = Depends(get_price_store)
):
    """计算技术指标.
    
    该接口使用Redis缓存，缓存时间为1小时。
    相同参数的请求在缓存有效期内将直接返回缓存结果。
    
    请求体示例:
    {
        "symbol": "000001",
        "indicator": "RSI",
        "window": 14,
        "start": "2023-01-01",
        "end": "2023-12-31"
    }
    
    支持的指标:
    - SMA: 简单移动平均线 (需要 window 参数)
    - EMA: 指数移动平均线 (需要 window 参数)
    - RSI: 相对强弱指标 (需要 window 参数，默认 14)
    - MACD: MACD 指标 (可选 fast=12, slow=26, signal=9)
    
    Args:
        request: 请求体，包含 symbol, indicator, 参数等
        price_store: 价格数据存储适配器
        
    Returns:
        指标计算结果
    """
    symbol = request.symbol
    indicator = request.indicator
    start = request.start.isoformat() if request.start else None
    end = request.end.isoformat() if request.end else None

    def _compute() -> dict:
        # 使用缓存键查询
        from alphapulse.common.cache import get_redis_client, make_cache_key

        client = get_redis_client()

        # 构建缓存键参数
        cache_params = {
            "symbol": symbol,
            "indicator": indicator,
            "start": start,
            "end": end,
            "window": request.window,
            "fast": request.fast,
            "slow": request.slow,
            "signal": request.signal,
        }
        cache_key = make_cache_key("indicators", **cache_params)

        # 尝试从缓存获取
        if client:
            try:
                cached_value = client.get(cache_key)
                if cached_value:
                    import json
                    return json.loads(cached_value)
            except Exception:
                pass  # 缓存失败，继续计算

        # 获取价格数据（DuckDB/Pandas：阻塞）
        if start and end:
            df = price_store.query_prices(symbol=symbol, start=start, end=end)
        else:
            # 如果没有指定日期范围，获取所有数据
            if hasattr(price_store, "get_all_prices"):
                df = price_store.get_all_prices(symbol=symbol)
            else:
                raise HTTPException(
                    status_code=400,
                    detail="start and end dates are required",
                )

        if df.empty:
            raise HTTPException(
                status_code=404,
                detail=f"No price data found for symbol {symbol}",
            )

        # 确保日期列存在
        if "date" not in df.columns:
            df = df.reset_index()

        df = df.sort_values("date").reset_index(drop=True)

        # 根据指标类型计算
        result: Dict[str, Any] = {}

        if indicator == "SMA":
            window = request.window or 20
            result["values"] = sma(df["close"], window).tolist()
            result["window"] = window

        elif indicator == "EMA":
            window = request.window or 20
            result["values"] = ema(df["close"], window).tolist()
            result["window"] = window

        elif indicator == "RSI":
            window = request.window or 14
            result["values"] = rsi(df["close"], window).tolist()
            result["window"] = window

        elif indicator == "MACD":
            fast = request.fast or 12
            slow = request.slow or 26
            signal = request.signal or 9

            macd_df = macd(df["close"], fast=fast, slow=slow, signal=signal)
            result["macd"] = macd_df["macd"].tolist()
            result["signal"] = macd_df["signal"].tolist()
            result["histogram"] = macd_df["histogram"].tolist()
            result["fast"] = fast
            result["slow"] = slow
            result["signal_period"] = signal

        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported indicator: {indicator}. Supported: SMA, EMA, RSI, MACD",
            )

        # 添加日期列
        dates = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d").tolist()
        result["dates"] = dates
        result["symbol"] = symbol
        result["indicator"] = indicator

        # 存入缓存
        if client:
            try:
                import json
                client.setex(cache_key, 3600, json.dumps(result, default=str))  # 1小时
            except Exception:
                pass  # 缓存失败，不影响返回结果

        return result

    try:
        return await run_in_threadpool(_compute)
    except HTTPException:
        # 业务上明确抛出的 HTTP 错误（如 400/404），交由全局 HTTP 异常处理器转换为统一响应
        raise
    except Exception as e:
        # 避免将内部错误信息透出给客户端，仅记录日志并抛出业务异常
        logger.error(
            "指标计算失败: symbol=%s, indicator=%s, error=%s",
            symbol,
            indicator,
            str(e),
            exc_info=True,
        )
        raise BusinessException(
            ErrorCode.INDICATOR_CALC_FAILED,
            "指标计算失败，请稍后重试",
        )
