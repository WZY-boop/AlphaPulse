"""Prometheus metrics middleware for FastAPI."""

import time
from typing import Callable

from fastapi import Request, Response
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response as StarletteResponse

# 定义指标
api_requests_total = Counter(
    "alphapulse_api_requests_total",
    "Total number of API requests",
    ["method", "endpoint", "status", "application"],
)

api_errors_total = Counter(
    "alphapulse_api_errors_total",
    "Total number of API errors",
    ["method", "endpoint", "status", "error_type", "application"],
)

api_response_time = Histogram(
    "alphapulse_api_response_time_seconds",
    "API response time in seconds",
    ["method", "endpoint", "status", "application"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)

backtest_requests_total = Counter(
    "alphapulse_backtest_requests_total",
    "Total number of backtest requests",
    ["application"],
)

backtest_success_total = Counter(
    "alphapulse_backtest_success_total",
    "Total number of successful backtests",
    ["application"],
)

backtest_failures_total = Counter(
    "alphapulse_backtest_failures_total",
    "Total number of failed backtests",
    ["application"],
)

price_queries_total = Counter(
    "alphapulse_price_queries_total",
    "Total number of price queries",
    ["application"],
)

indicator_computations_total = Counter(
    "alphapulse_indicator_computations_total",
    "Total number of indicator computations",
    ["application"],
)


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware to collect Prometheus metrics."""

    APPLICATION_NAME = "alphapulse-python-engine"

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request and collect metrics."""
        # 跳过metrics端点本身
        if request.url.path == "/metrics":
            return await call_next(request)

        method = request.method
        endpoint = self._normalize_endpoint(request.url.path)
        start_time = time.time()

        try:
            response = await call_next(request)
            status_code = response.status_code
            duration = time.time() - start_time

            # 记录请求指标
            api_requests_total.labels(
                method=method,
                endpoint=endpoint,
                status=str(status_code),
                application=self.APPLICATION_NAME,
            ).inc()

            # 记录响应时间
            api_response_time.labels(
                method=method,
                endpoint=endpoint,
                status=str(status_code),
                application=self.APPLICATION_NAME,
            ).observe(duration)

            # 记录错误
            if status_code >= 400:
                api_errors_total.labels(
                    method=method,
                    endpoint=endpoint,
                    status=str(status_code),
                    error_type="HTTP_ERROR",
                    application=self.APPLICATION_NAME,
                ).inc()

            # 特殊端点指标
            if "/backtests" in endpoint:
                backtest_requests_total.labels(application=self.APPLICATION_NAME).inc()
                if status_code >= 200 and status_code < 300:
                    backtest_success_total.labels(application=self.APPLICATION_NAME).inc()
                else:
                    backtest_failures_total.labels(application=self.APPLICATION_NAME).inc()

            if "/prices" in endpoint:
                price_queries_total.labels(application=self.APPLICATION_NAME).inc()

            if "/indicators" in endpoint:
                indicator_computations_total.labels(
                    application=self.APPLICATION_NAME
                ).inc()

            return response

        except Exception as e:
            duration = time.time() - start_time
            error_type = type(e).__name__

            # 记录异常
            api_errors_total.labels(
                method=method,
                endpoint=endpoint,
                status="500",
                error_type=error_type,
                application=self.APPLICATION_NAME,
            ).inc()

            # 记录响应时间（即使出错）
            api_response_time.labels(
                method=method,
                endpoint=endpoint,
                status="500",
                application=self.APPLICATION_NAME,
            ).observe(duration)

            raise

    def _normalize_endpoint(self, path: str) -> str:
        """Normalize endpoint path (remove path parameters)."""
        # 移除路径参数，例如 /api/v1/prices/000001 -> /api/v1/prices/{symbol}
        import re

        # 替换数字ID
        path = re.sub(r"/\d+", "/{id}", path)
        # 替换股票代码（6位数字）
        path = re.sub(r"/\d{6}", "/{symbol}", path)
        # 替换UUID
        path = re.sub(
            r"/[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}",
            "/{uuid}",
            path,
            flags=re.IGNORECASE,
        )
        return path


def metrics_endpoint(request: Request) -> StarletteResponse:
    """Prometheus metrics endpoint."""
    return StarletteResponse(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )
