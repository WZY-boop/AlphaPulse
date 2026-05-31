"""OpenTelemetry tracing middleware for FastAPI."""

import os
import logging
from typing import Callable

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

# OpenTelemetry imports
from opentelemetry import trace
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.resources import Resource
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.trace import Status, StatusCode

# 全局变量，用于存储是否已初始化
_tracing_initialized = False
logger = logging.getLogger(__name__)


def initialize_tracing(app=None):
    """初始化OpenTelemetry追踪."""
    global _tracing_initialized
    
    if _tracing_initialized:
        return
    
    # 检查是否启用追踪
    enabled = os.getenv("JAEGER_ENABLED", "true").lower() == "true"
    if not enabled:
        return
    
    # 获取配置
    service_name = os.getenv("SERVICE_NAME", "quant-engine")
    jaeger_endpoint = os.getenv("JAEGER_ENDPOINT", "http://jaeger:14268/api/traces")
    raw_sampling_probability = os.getenv("TRACING_SAMPLING_PROBABILITY", "0.1")
    default_sampling_probability = 0.1
    try:
        sampling_probability = float(raw_sampling_probability)
    except Exception:
        sampling_probability = default_sampling_probability
        # 非法值回退到安全默认
        logger.warning(
            "Invalid TRACING_SAMPLING_PROBABILITY=%r, fallback to %s",
            raw_sampling_probability,
            sampling_probability,
        )

    # 采样率边界：0=不采样（仅保留上下文传播），1=全采样
    if sampling_probability < 0.0 or sampling_probability > 1.0:
        logger.warning(
            "Out-of-range TRACING_SAMPLING_PROBABILITY=%s, clamp to [0.0, 1.0]",
            sampling_probability,
        )
        sampling_probability = min(1.0, max(0.0, sampling_probability))
    
    # 创建资源
    resource = Resource.create({
        "service.name": service_name,
        "service.version": os.getenv("APP_VERSION", "0.1.0"),
        "deployment.environment": os.getenv("ENVIRONMENT", "production"),
    })
    
    # 配置采样（在 TracerProvider 构造时注入，避免运行时修改 provider.sampler）
    from opentelemetry.sdk.trace.sampling import ParentBased, TraceIdRatioBased
    sampler = ParentBased(TraceIdRatioBased(sampling_probability))

    # 创建TracerProvider
    provider = TracerProvider(resource=resource, sampler=sampler)
    
    # 创建Jaeger导出器
    jaeger_exporter = JaegerExporter(
        agent_host_name=os.getenv("JAEGER_AGENT_HOST", "jaeger"),
        agent_port=int(os.getenv("JAEGER_AGENT_PORT", "6831")),
        collector_endpoint=jaeger_endpoint,
    )
    
    # 添加Span处理器
    span_processor = BatchSpanProcessor(jaeger_exporter)
    provider.add_span_processor(span_processor)
    
    # 设置全局TracerProvider
    trace.set_tracer_provider(provider)
    
    # 如果提供了app，则自动注入FastAPI
    if app is not None:
        FastAPIInstrumentor.instrument_app(app)
    
    _tracing_initialized = True


class TracingMiddleware(BaseHTTPMiddleware):
    """追踪中间件，为每个请求创建Span并添加自定义属性."""

    def __init__(self, app):
        super().__init__(app)
        # 确保追踪已初始化（不传app，因为已经在main.py中初始化过了）
        initialize_tracing()
        self.tracer = trace.get_tracer(__name__)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """处理请求并创建追踪Span."""
        # 跳过健康检查和metrics端点
        if request.url.path in ["/health", "/metrics", "/"]:
            return await call_next(request)
        
        # 获取或创建Span
        span_name = f"{request.method} {request.url.path}"
        
        with self.tracer.start_as_current_span(span_name) as span:
            # 添加Span属性
            span.set_attribute("http.method", request.method)
            span.set_attribute("http.url", str(request.url))
            span.set_attribute("http.route", request.url.path)
            span.set_attribute("http.scheme", request.url.scheme)
            span.set_attribute("http.host", request.url.hostname)
            span.set_attribute("http.target", request.url.path)
            
            # 添加请求ID（如果存在）
            request_id = request.headers.get("X-Request-Id")
            if request_id:
                span.set_attribute("request.id", request_id)
            
            # 添加用户信息（如果存在）
            user_id = request.headers.get("X-User-Id")
            if user_id:
                span.set_attribute("user.id", user_id)
            
            try:
                # 处理请求
                response = await call_next(request)
                
                # 添加响应信息
                span.set_attribute("http.status_code", response.status_code)
                span.set_attribute("http.status_text", response.status_code)
                
                # 如果状态码表示错误，标记Span为错误
                if response.status_code >= 400:
                    span.set_status(Status(StatusCode.ERROR, f"HTTP {response.status_code}"))
                    span.record_exception(Exception(f"HTTP {response.status_code}"))
                else:
                    span.set_status(Status(StatusCode.OK))
                
                return response
            except Exception as e:
                # 记录异常
                span.set_status(Status(StatusCode.ERROR, str(e)))
                span.record_exception(e)
                raise
