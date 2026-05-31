"""请求ID中间件."""

import uuid
from typing import Callable
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from alphapulse.common.logging import set_request_id, clear_request_id, get_request_id


class RequestIdMiddleware(BaseHTTPMiddleware):
    """请求ID中间件，为每个请求生成唯一ID."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """处理请求，生成并设置请求ID."""
        # 从请求头获取请求ID，如果没有则生成新的
        request_id_header = request.headers.get("X-Request-Id")
        if request_id_header:
            request_id = request_id_header
        else:
            request_id = str(uuid.uuid4()).replace("-", "")

        # 设置请求ID到上下文
        set_request_id(request_id)

        try:
            # 处理请求
            response = await call_next(request)
            # 将请求ID添加到响应头
            response.headers["X-Request-Id"] = request_id
            return response
        finally:
            # 清除请求ID
            clear_request_id()
