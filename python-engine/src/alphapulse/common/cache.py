"""Redis缓存工具模块."""

import json
import hashlib
from typing import Optional, Any, Callable
from functools import wraps
import redis
from alphapulse.app.settings import settings
from alphapulse.common.logging import get_logger

logger = get_logger(__name__)

# Redis客户端（延迟初始化）
_redis_client: Optional[redis.Redis] = None


def get_redis_client() -> Optional[redis.Redis]:
    """获取Redis客户端（单例模式）."""
    global _redis_client
    
    if _redis_client is not None:
        return _redis_client
    
    try:
        _redis_client = redis.Redis(
            host=settings.redis_host,
            port=settings.redis_port,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2
        )
        # 测试连接
        _redis_client.ping()
        logger.info(f"Redis连接成功: {settings.redis_host}:{settings.redis_port}")
        return _redis_client
    except Exception as e:
        logger.warning(f"Redis连接失败: {e}，将不使用缓存")
        _redis_client = None
        return None


def make_cache_key(prefix: str, **kwargs) -> str:
    """生成缓存键.
    
    Args:
        prefix: 缓存键前缀
        **kwargs: 用于生成键的参数
        
    Returns:
        缓存键字符串
    """
    # 将参数排序后序列化，确保相同参数生成相同键
    params_str = json.dumps(kwargs, sort_keys=True, default=str)
    params_hash = hashlib.md5(params_str.encode()).hexdigest()[:8]
    return f"cache:{prefix}:{params_hash}"


def cache_result(
    prefix: str,
    ttl: int = 3600,
    serialize: Optional[Callable[[Any], str]] = None,
    deserialize: Optional[Callable[[str], Any]] = None
):
    """缓存装饰器.
    
    Args:
        prefix: 缓存键前缀
        ttl: 缓存过期时间（秒），默认1小时
        serialize: 自定义序列化函数（可选）
        deserialize: 自定义反序列化函数（可选）
        
    Example:
        @cache_result("prices", ttl=1800)
        async def get_prices(symbol: str, start: str, end: str):
            # 函数实现
            return data
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            # 获取Redis客户端
            client = get_redis_client()
            if client is None:
                # Redis不可用，直接执行函数
                return await func(*args, **kwargs)
            
            # 生成缓存键（使用函数参数）
            cache_key = make_cache_key(prefix, **kwargs)
            
            try:
                # 尝试从缓存获取
                cached_value = client.get(cache_key)
                if cached_value is not None:
                    logger.debug(f"缓存命中: {cache_key}")
                    if deserialize:
                        return deserialize(cached_value)
                    return json.loads(cached_value)
                
                # 缓存未命中，执行函数
                logger.debug(f"缓存未命中: {cache_key}")
                result = await func(*args, **kwargs)
                
                # 将结果存入缓存
                if serialize:
                    value_to_cache = serialize(result)
                else:
                    value_to_cache = json.dumps(result, default=str)
                
                client.setex(cache_key, ttl, value_to_cache)
                logger.debug(f"缓存已设置: {cache_key}, TTL={ttl}s")
                
                return result
                
            except Exception as e:
                logger.warning(f"缓存操作失败: {e}，直接执行函数")
                # 缓存操作失败，直接执行函数
                return await func(*args, **kwargs)
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            # 同步函数版本
            client = get_redis_client()
            if client is None:
                return func(*args, **kwargs)
            
            cache_key = make_cache_key(prefix, **kwargs)
            
            try:
                cached_value = client.get(cache_key)
                if cached_value is not None:
                    logger.debug(f"缓存命中: {cache_key}")
                    if deserialize:
                        return deserialize(cached_value)
                    return json.loads(cached_value)
                
                logger.debug(f"缓存未命中: {cache_key}")
                result = func(*args, **kwargs)
                
                if serialize:
                    value_to_cache = serialize(result)
                else:
                    value_to_cache = json.dumps(result, default=str)
                
                client.setex(cache_key, ttl, value_to_cache)
                logger.debug(f"缓存已设置: {cache_key}, TTL={ttl}s")
                
                return result
                
            except Exception as e:
                logger.warning(f"缓存操作失败: {e}，直接执行函数")
                return func(*args, **kwargs)
        
        # 根据函数类型返回对应的包装器
        import inspect
        if inspect.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def invalidate_cache(prefix: str, pattern: Optional[str] = None):
    """使缓存失效.
    
    Args:
        prefix: 缓存键前缀
        pattern: 匹配模式（可选，支持通配符）
    """
    client = get_redis_client()
    if client is None:
        return
    
    try:
        if pattern:
            cache_key_pattern = f"cache:{prefix}:{pattern}"
        else:
            cache_key_pattern = f"cache:{prefix}:*"
        
        # 查找匹配的键
        keys = client.keys(cache_key_pattern)
        if keys:
            client.delete(*keys)
            logger.info(f"已清除缓存: {len(keys)} 个键 (pattern: {cache_key_pattern})")
    except Exception as e:
        logger.warning(f"清除缓存失败: {e}")


def get_cache_stats() -> dict:
    """获取缓存统计信息.
    
    Returns:
        缓存统计字典
    """
    client = get_redis_client()
    if client is None:
        return {"status": "unavailable", "message": "Redis未连接"}
    
    try:
        info = client.info("stats")
        keyspace = client.info("keyspace")
        
        # 统计缓存键数量
        cache_keys = client.keys("cache:*")
        
        return {
            "status": "available",
            "total_keys": len(cache_keys),
            "hits": info.get("keyspace_hits", 0),
            "misses": info.get("keyspace_misses", 0),
            "hit_rate": (
                info.get("keyspace_hits", 0) / 
                (info.get("keyspace_hits", 0) + info.get("keyspace_misses", 1))
            ) * 100,
            "keyspace": keyspace
        }
    except Exception as e:
        logger.warning(f"获取缓存统计失败: {e}")
        return {"status": "error", "message": str(e)}
