"""Price data API router."""

from datetime import date
from fastapi import APIRouter, Query, Depends, HTTPException, Path
from typing import Optional
import pandas as pd
from starlette.concurrency import run_in_threadpool

from alphapulse.api.dependencies import get_price_store
from alphapulse.api.middleware.error_handler import BusinessException, ErrorCode
from alphapulse.common.logging import get_logger
from alphapulse.ports.storage import PriceStore

logger = get_logger(__name__)

router = APIRouter(prefix="/api/v1/prices", tags=["prices"])


SYMBOL_PATTERN = r"^[0-9A-Za-z._-]{1,16}$"


@router.get("/{symbol}")
async def get_prices(
    symbol: str = Path(
        ...,
        pattern=SYMBOL_PATTERN,
        description="股票代码（如 000001），仅允许字母、数字、点、下划线和中划线",
    ),
    start: date = Query(..., description="开始日期 (YYYY-MM-DD)"),
    end: date = Query(..., description="结束日期 (YYYY-MM-DD)"),
    price_store: PriceStore = Depends(get_price_store)
):
    """查询股票历史价格数据.
    
    该接口使用Redis缓存，缓存时间为30分钟。
    相同参数的请求在缓存有效期内将直接返回缓存结果。
    
    Args:
        symbol: 股票代码（如 000001）
        start: 开始日期
        end: 结束日期
        price_store: 价格数据存储适配器
        
    Returns:
        价格数据 JSON
    """
    if end < start:
        raise HTTPException(
            status_code=400,
            detail="end 日期必须大于或等于 start 日期",
        )

    start_s = start.isoformat()
    end_s = end.isoformat()

    def _query_and_format() -> dict:
        # 使用缓存键查询
        from alphapulse.common.cache import get_redis_client, make_cache_key

        client = get_redis_client()
        cache_key = make_cache_key("prices", symbol=symbol, start=start_s, end=end_s)

        # 尝试从缓存获取
        if client:
            try:
                cached_value = client.get(cache_key)
                if cached_value:
                    import json
                    return json.loads(cached_value)
            except Exception:
                pass  # 缓存失败，继续查询数据库

        # 查询数据库（DuckDB/Pandas：阻塞）
        df = price_store.query_prices(symbol=symbol, start=start_s, end=end_s)

        if df.empty:
            raise HTTPException(
                status_code=404,
                detail=f"No price data found for symbol {symbol} between {start} and {end}",
            )

        # 转换为字典列表
        records = df.to_dict(orient="records")

        # 转换日期为字符串
        for record in records:
            if "date" in record and hasattr(record["date"], "isoformat"):
                record["date"] = record["date"].isoformat()

        result = {
            "symbol": symbol,
            "start": start_s,
            "end": end_s,
            "count": len(records),
            "data": records,
        }

        # 存入缓存
        if client:
            try:
                import json
                client.setex(cache_key, 1800, json.dumps(result, default=str))  # 30分钟
            except Exception:
                pass  # 缓存失败，不影响返回结果

        return result

    try:
        return await run_in_threadpool(_query_and_format)
    except HTTPException:
        # 业务上明确抛出的 HTTP 错误（如 400/404），交由全局 HTTP 异常处理器转换为统一响应
        raise
    except Exception as e:
        # 避免将内部错误信息透出给客户端，仅记录日志并抛出业务异常
        logger.error(
            "价格查询失败: symbol=%s, start=%s, end=%s, error=%s",
            symbol,
            start_s,
            end_s,
            str(e),
            exc_info=True,
        )
        raise BusinessException(
            ErrorCode.DATA_FETCH_FAILED,
            "价格查询失败，请稍后重试",
        )
