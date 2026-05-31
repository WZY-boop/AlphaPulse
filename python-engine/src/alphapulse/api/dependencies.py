"""FastAPI dependencies."""

from functools import lru_cache
from typing import Optional
from contextlib import asynccontextmanager
from alphapulse.app.settings import settings
from alphapulse.ports.storage import PriceStore
from alphapulse.adapters.storage.duckdb_parquet import DuckDBParquetStore

# 全局存储适配器实例（单例模式，在应用生命周期内复用）
_price_store: Optional[PriceStore] = None


@lru_cache()
def get_settings():
    """获取配置."""
    return settings


def get_price_store() -> PriceStore:
    """获取价格数据存储适配器（单例模式）."""
    global _price_store
    if _price_store is None:
        _price_store = DuckDBParquetStore()
    return _price_store


def close_price_store():
    """关闭价格数据存储适配器（在应用关闭时调用）."""
    global _price_store
    if _price_store is not None:
        try:
            _price_store.close()
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"关闭价格存储适配器时出错: {e}")
        finally:
            _price_store = None
