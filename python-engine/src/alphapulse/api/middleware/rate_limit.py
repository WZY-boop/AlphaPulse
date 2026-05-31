"""API限流中间件."""

import time
import os
from typing import Callable, Optional
from collections import defaultdict
from threading import Lock
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from alphapulse.common.logging import get_logger, get_request_id

logger = get_logger(__name__)

# 尝试导入Redis，如果失败则使用内存存储
try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis未安装，限流将使用内存存储（不支持分布式部署）")


class TokenBucket:
    """令牌桶限流算法实现."""

    def __init__(self, capacity: int, rate: float, time_unit: int = 1):
        """初始化令牌桶.

        Args:
            capacity: 桶容量（最大令牌数）
            rate: 每秒生成的令牌数
            time_unit: 时间单位（秒）
        """
        self.capacity = capacity
        self.rate = rate / time_unit  # 转换为每秒速率
        self.tokens = float(capacity)
        self.last_refill = time.time()
        self.lock = Lock()

    def consume(self, tokens: int = 1) -> bool:
        """尝试消费令牌.

        Args:
            tokens: 需要消费的令牌数

        Returns:
            是否成功消费
        """
        with self.lock:
            # 先补充令牌
            now = time.time()
            elapsed = now - self.last_refill
            tokens_to_add = elapsed * self.rate
            self.tokens = min(self.capacity, self.tokens + tokens_to_add)
            self.last_refill = now

            # 尝试消费
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False

    def get_retry_after(self) -> int:
        """计算重试时间（秒）.

        Returns:
            需要等待的秒数
        """
        with self.lock:
            if self.tokens >= 1:
                return 0
            # 计算需要等待的时间
            tokens_needed = 1 - self.tokens
            wait_time = tokens_needed / self.rate
            return int(wait_time) + 1


class RateLimitConfig:
    """限流配置."""

    def __init__(
        self,
        capacity: int = 10,
        rate: int = 5,
        time_unit: int = 1,
        key_type: str = "ip",
    ):
        """初始化限流配置.

        Args:
            capacity: 桶容量
            rate: 速率（每time_unit秒生成rate个令牌）
            time_unit: 时间单位（秒）
            key_type: 限流键类型（ip, user, ip_and_user）
        """
        self.capacity = capacity
        self.rate = rate
        self.time_unit = time_unit
        self.key_type = key_type


# Redis客户端（全局单例）
_redis_client: Optional[redis.Redis] = None
_redis_lock = Lock()
# Redis 连接失败后的下次重试时间（避免每个请求都打一次连接/日志）
_redis_next_retry_at: float = 0.0
# Redis 重连间隔（秒）
_redis_reconnect_interval_seconds: float = float(
    os.getenv("REDIS_RECONNECT_INTERVAL_SECONDS", "5")
)

# 内存令牌桶存储（按限流键，作为Redis不可用时的fallback）
_buckets: dict[str, TokenBucket] = {}
_buckets_lock = Lock()


def get_redis_client() -> Optional[redis.Redis]:
    """获取Redis客户端（单例模式）.

    Returns:
        Redis客户端实例，如果Redis不可用则返回None
    """
    global _redis_client, _redis_next_retry_at
    
    if not REDIS_AVAILABLE:
        return None
    
    now = time.time()
    if _redis_client is None and now < _redis_next_retry_at:
        return None

    if _redis_client is None:
        with _redis_lock:
            if _redis_client is None:
                try:
                    redis_host = os.getenv("REDIS_HOST", "localhost")
                    redis_port = int(os.getenv("REDIS_PORT", "6379"))
                    _redis_client = redis.Redis(
                        host=redis_host,
                        port=redis_port,
                        decode_responses=True,
                        socket_connect_timeout=2,
                        socket_timeout=2,
                    )
                    # 测试连接
                    _redis_client.ping()
                    _redis_next_retry_at = 0.0
                    logger.info(f"Redis连接成功: {redis_host}:{redis_port}")
                except Exception as e:
                    logger.warning(f"Redis连接失败，将使用内存存储: {e}")
                    _redis_client = None
                    _redis_next_retry_at = time.time() + _redis_reconnect_interval_seconds
    
    return _redis_client


def _invalidate_redis_client(reason: Exception) -> None:
    """标记 Redis 不可用，并设置下次重试时间。"""
    global _redis_client, _redis_next_retry_at
    with _redis_lock:
        _redis_client = None
        _redis_next_retry_at = time.time() + _redis_reconnect_interval_seconds


class RateLimitBackendError(RuntimeError):
    """限流后端（如 Redis）不可用导致的错误。"""


class RedisTokenBucket:
    """基于Redis的令牌桶实现（支持分布式部署）."""

    def __init__(self, redis_client: redis.Redis, key: str, capacity: int, rate: float):
        """初始化Redis令牌桶.

        Args:
            redis_client: Redis客户端
            key: Redis键
            capacity: 桶容量
            rate: 每秒生成的令牌数
        """
        self.redis = redis_client
        self.key = key
        self.capacity = capacity
        self.rate = rate
        self.tokens_key = f"{key}:tokens"
        self.last_refill_key = f"{key}:last_refill"

    def consume(self, tokens: int = 1) -> bool:
        """尝试消费令牌（使用Redis Lua脚本保证原子性）.

        Args:
            tokens: 需要消费的令牌数

        Returns:
            是否成功消费
        """
        try:
            # Lua脚本：原子性地补充令牌并尝试消费
            lua_script = """
            local tokens_key = KEYS[1]
            local last_refill_key = KEYS[2]
            local capacity = tonumber(ARGV[1])
            local rate = tonumber(ARGV[2])
            local tokens_to_consume = tonumber(ARGV[3])
            local now = tonumber(ARGV[4])
            
            local last_refill = tonumber(redis.call('GET', last_refill_key) or now)
            local current_tokens = tonumber(redis.call('GET', tokens_key) or capacity)
            
            -- 计算需要补充的令牌数
            local elapsed = now - last_refill
            local tokens_to_add = elapsed * rate
            current_tokens = math.min(capacity, current_tokens + tokens_to_add)
            
            -- 尝试消费
            if current_tokens >= tokens_to_consume then
                current_tokens = current_tokens - tokens_to_consume
                redis.call('SET', tokens_key, current_tokens)
                redis.call('SET', last_refill_key, now)
                -- 设置过期时间（避免键永久存在）
                redis.call('EXPIRE', tokens_key, math.ceil(capacity / rate) + 60)
                redis.call('EXPIRE', last_refill_key, math.ceil(capacity / rate) + 60)
                return 1
            else
                redis.call('SET', tokens_key, current_tokens)
                redis.call('SET', last_refill_key, now)
                return 0
            end
            """
            
            script = self.redis.register_script(lua_script)
            result = script(
                keys=[self.tokens_key, self.last_refill_key],
                args=[self.capacity, self.rate, tokens, time.time()]
            )
            return bool(result)
        except Exception as e:
            logger.error(f"Redis限流操作失败: {e}")
            _invalidate_redis_client(e)
            # Redis 后端失败不等于“限流触发”，抛出给上层做降级重试
            raise RateLimitBackendError(str(e)) from e

    def get_retry_after(self) -> int:
        """计算重试时间（秒）.

        Returns:
            需要等待的秒数
        """
        try:
            current_tokens = float(self.redis.get(self.tokens_key) or 0)
            if current_tokens >= 1:
                return 0
            tokens_needed = 1 - current_tokens
            wait_time = tokens_needed / self.rate
            return int(wait_time) + 1
        except Exception:
            return 60  # 默认等待60秒


def _get_memory_bucket(bucket_key: str, config: RateLimitConfig) -> TokenBucket:
    """获取或创建内存令牌桶（作为 Redis 不可用时的 fallback）。"""
    if bucket_key not in _buckets:
        with _buckets_lock:
            if bucket_key not in _buckets:
                _buckets[bucket_key] = TokenBucket(
                    capacity=config.capacity,
                    rate=config.rate,
                    time_unit=config.time_unit,
                )
    return _buckets[bucket_key]


def get_bucket(key: str, config: RateLimitConfig, *, force_memory: bool = False) -> TokenBucket:
    """获取或创建令牌桶（优先使用Redis，失败则使用内存）.

    Args:
        key: 限流键
        config: 限流配置

    Returns:
        令牌桶实例
    """
    bucket_key = f"{key}:{config.capacity}:{config.rate}:{config.time_unit}"

    if force_memory:
        return _get_memory_bucket(bucket_key, config)

    # 尝试使用Redis
    redis_client = get_redis_client()
    if redis_client:
        rate_per_second = config.rate / config.time_unit
        return RedisTokenBucket(redis_client, bucket_key, config.capacity, rate_per_second)
    
    # 降级到内存存储
    return _get_memory_bucket(bucket_key, config)


def get_client_ip(request: Request) -> str:
    """获取客户端IP地址.

    Args:
        request: FastAPI请求对象

    Returns:
        IP地址字符串
    """
    # 优先从X-Forwarded-For获取（代理场景）
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # 取第一个IP
        return forwarded_for.split(",")[0].strip()

    # 从X-Real-IP获取
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip

    # 从客户端地址获取
    if request.client:
        return request.client.host

    return "unknown"


def get_user_id(request: Request) -> Optional[str]:
    """从请求中获取用户ID.

    Args:
        request: FastAPI请求对象

    Returns:
        用户ID字符串，如果未登录则返回None
    """
    # 这里可以从JWT token或其他认证信息中获取用户ID
    # 暂时返回None，后续可以扩展
    # 可以从 request.state 中获取（如果认证中间件设置了）
    if hasattr(request.state, "user_id"):
        return str(request.state.user_id)
    return None


def build_rate_limit_key(request: Request, config: RateLimitConfig) -> str:
    """构建限流键.

    Args:
        request: FastAPI请求对象
        config: 限流配置

    Returns:
        限流键字符串
    """
    ip = get_client_ip(request)
    user_id = get_user_id(request)

    prefix = "rate_limit:"
    path = request.url.path

    if config.key_type == "ip":
        return f"{prefix}ip:{ip}:path:{path}"
    elif config.key_type == "user":
        if user_id:
            return f"{prefix}user:{user_id}:path:{path}"
        else:
            # 未登录用户降级到IP限流
            return f"{prefix}ip:{ip}:path:{path}"
    elif config.key_type == "ip_and_user":
        if user_id:
            return f"{prefix}ip:{ip}:user:{user_id}:path:{path}"
        else:
            return f"{prefix}ip:{ip}:path:{path}"
    else:
        return f"{prefix}ip:{ip}:path:{path}"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """限流中间件."""

    def __init__(
        self,
        app,
        default_config: Optional[RateLimitConfig] = None,
        path_configs: Optional[dict[str, RateLimitConfig]] = None,
    ):
        """初始化限流中间件.

        Args:
            app: FastAPI应用
            default_config: 默认限流配置
            path_configs: 路径特定的限流配置
        """
        super().__init__(app)
        self.default_config = default_config or RateLimitConfig(
            capacity=100, rate=50, time_unit=60
        )
        self.path_configs = path_configs or {}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """处理请求，执行限流检查.

        Args:
            request: FastAPI请求对象
            call_next: 下一个中间件或路由处理器

        Returns:
            HTTP响应
        """
        # 排除健康检查等端点
        if request.url.path in ["/", "/health", "/docs", "/openapi.json", "/redoc"]:
            return await call_next(request)

        # 获取路径对应的限流配置
        # 支持精确匹配和前缀匹配
        config = self.default_config
        path = request.url.path
        
        # 先尝试精确匹配
        if path in self.path_configs:
            config = self.path_configs[path]
        else:
            # 尝试前缀匹配（用于带参数的路径，如 /api/v1/prices/000001）
            for pattern_path, pattern_config in self.path_configs.items():
                if path.startswith(pattern_path):
                    config = pattern_config
                    break

        # 构建限流键
        rate_limit_key = build_rate_limit_key(request, config)

        # 获取令牌桶（优先Redis，失败则内存）
        bucket = get_bucket(rate_limit_key, config)

        # 尝试消费令牌
        try:
            consumed = bucket.consume(1)
        except RateLimitBackendError as e:
            # Redis 后端失败：切到内存桶重试一次，避免 Redis 故障导致误杀 429
            logger.warning(
                "event=rate_limit.degraded key=%s path=%s reason=%s requestId=%s",
                rate_limit_key,
                request.url.path,
                str(e),
                get_request_id(),
            )
            memory_bucket = get_bucket(rate_limit_key, config, force_memory=True)
            consumed = memory_bucket.consume(1)
            if not consumed:
                retry_after = memory_bucket.get_retry_after()
                logger.warning(
                    "限流触发(内存降级): key=%s, path=%s, capacity=%d, rate=%d/%ds, requestId=%s",
                    rate_limit_key,
                    request.url.path,
                    config.capacity,
                    config.rate,
                    config.time_unit,
                    get_request_id(),
                )
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail={
                        "code": 6000,  # RATE_LIMIT_EXCEEDED
                        "message": "请求过于频繁，请稍后再试",
                        "data": None,
                        "retry_after": retry_after,
                    },
                    headers={"Retry-After": str(retry_after)},
                )
        except Exception as e:
            # 其他错误：记录日志但允许请求通过（避免限流模块故障导致服务不可用）
            logger.error(
                "限流检查失败，允许请求通过: key=%s, error=%s, requestId=%s",
                rate_limit_key,
                str(e),
                get_request_id(),
            )
        else:
            if not consumed:
                # 限流触发
                retry_after = bucket.get_retry_after()

                logger.warning(
                    "限流触发: key=%s, path=%s, capacity=%d, rate=%d/%ds, requestId=%s",
                    rate_limit_key,
                    request.url.path,
                    config.capacity,
                    config.rate,
                    config.time_unit,
                    get_request_id(),
                )

                # 返回429错误
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail={
                        "code": 6000,  # RATE_LIMIT_EXCEEDED
                        "message": "请求过于频繁，请稍后再试",
                        "data": None,
                        "retry_after": retry_after,
                    },
                    headers={"Retry-After": str(retry_after)},
                )

        # 继续处理请求
        return await call_next(request)


