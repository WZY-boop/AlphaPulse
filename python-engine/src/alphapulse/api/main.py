"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from alphapulse.api.routers import prices, indicators, backtests
from alphapulse.api.middleware.request_id import RequestIdMiddleware
from alphapulse.api.middleware.error_handler import register_error_handlers
from alphapulse.api.middleware.rate_limit import RateLimitMiddleware, RateLimitConfig
from alphapulse.api.middleware.metrics import MetricsMiddleware
from alphapulse.api.middleware.consul_registry import register_service_sync, deregister_service_sync
from alphapulse.api.middleware.tracing import initialize_tracing, TracingMiddleware
from alphapulse.common.logging import setup_logging
import os
import atexit

# 配置日志
setup_logging(
    log_level=os.getenv("LOG_LEVEL", "INFO"),
    log_file=os.getenv("LOG_FILE", "alphapulse-engine.log"),
    log_dir=os.getenv("LOG_DIR", "logs"),
)

app = FastAPI(
    title="AlphaPulse Quant Engine API",
    description="Python量化引擎API",
    version="0.1.0",
    debug=os.getenv("DEBUG", "false").lower() == "true",
)

# 初始化追踪（在创建中间件之前）
initialize_tracing(app)

# 追踪中间件（最先添加，用于创建根Span）
app.add_middleware(TracingMiddleware)

# 请求ID中间件（在追踪之后添加）
app.add_middleware(RequestIdMiddleware)

# Metrics中间件（在请求ID之后添加）
app.add_middleware(MetricsMiddleware)

# 限流中间件
# 配置不同路径的限流规则
path_configs = {
    "/api/v1/backtests/run": RateLimitConfig(
        capacity=10, rate=10, time_unit=3600, key_type="ip"
    ),  # 回测接口：10次/小时
    "/api/v1/prices": RateLimitConfig(
        capacity=100, rate=100, time_unit=60, key_type="ip"
    ),  # 价格查询：100次/分钟
    "/api/v1/indicators/compute": RateLimitConfig(
        capacity=50, rate=50, time_unit=60, key_type="ip"
    ),  # 指标计算：50次/分钟
}
app.add_middleware(
    RateLimitMiddleware,
    default_config=RateLimitConfig(capacity=200, rate=200, time_unit=60, key_type="ip"),
    path_configs=path_configs,
)

# CORS middleware
# 从环境变量读取允许的来源，默认只允许本地开发环境
allowed_origins = os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in allowed_origins],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With", "Accept", "Origin"],
)

# 注册错误处理器
register_error_handlers(app)

# Include routers
app.include_router(prices.router)
app.include_router(indicators.router)
app.include_router(backtests.router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "AlphaPulse Quant Engine API"}


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    from fastapi import Request
    from starlette.responses import Response
    from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
    
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


# 应用启动和关闭事件
@app.on_event("startup")
async def startup_event():
    """应用启动时注册到Consul。"""
    # 检查是否启用Consul注册
    if os.getenv("CONSUL_ENABLED", "true").lower() == "true":
        register_service_sync()
        # 注册退出时的清理函数
        atexit.register(deregister_service_sync)


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭时从Consul注销并清理资源。"""
    import logging
    logger = logging.getLogger(__name__)
    
    # 1. Consul 注销
    if os.getenv("CONSUL_ENABLED", "true").lower() == "true":
        try:
            deregister_service_sync()
            logger.info("Consul服务注销成功")
        except Exception as e:
            logger.warning(f"注销Consul服务时出错: {e}", exc_info=True)
    
    # 2. 关闭价格存储适配器
    try:
        from alphapulse.api.dependencies import close_price_store
        close_price_store()
        logger.info("价格存储适配器关闭成功")
    except Exception as e:
        logger.warning(f"关闭价格存储适配器时出错: {e}", exc_info=True)
    
    # 3. 关闭 OpenTelemetry TracerProvider（确保所有追踪数据都被发送）
    try:
        from opentelemetry import trace
        provider = trace.get_tracer_provider()
        if hasattr(provider, 'shutdown'):
            provider.shutdown()
            logger.info("OpenTelemetry TracerProvider关闭成功")
    except Exception as e:
        logger.warning(f"关闭OpenTelemetry TracerProvider时出错: {e}", exc_info=True)