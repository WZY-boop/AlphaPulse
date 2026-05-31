"""统一错误处理中间件."""

import traceback
from typing import Callable, Dict, Any
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from alphapulse.common.logging import get_logger, get_request_id

logger = get_logger(__name__)


class ErrorCode:
    """错误码定义，与Java后端保持一致."""

    # 通用错误码
    SUCCESS = 200
    INTERNAL_ERROR = 1000
    INVALID_PARAMETER = 1001
    MISSING_PARAMETER = 1002
    INVALID_FORMAT = 1003

    # 认证授权错误码
    UNAUTHORIZED = 2000
    TOKEN_INVALID = 2001
    TOKEN_MISSING = 2002
    TOKEN_EXPIRED = 2003

    # 业务错误码
    STOCK_NOT_FOUND = 3000
    STOCK_CODE_INVALID = 3001
    STRATEGY_NOT_FOUND = 3002
    STRATEGY_INVALID = 3003
    BACKTEST_FAILED = 3004
    BACKTEST_PARAMS_INVALID = 3005
    DATA_NOT_FOUND = 3006
    DATA_FETCH_FAILED = 3007
    INDICATOR_CALC_FAILED = 3008

    # 外部服务错误码
    EXTERNAL_SERVICE_ERROR = 5000
    QUANT_ENGINE_ERROR = 5001
    QUANT_ENGINE_TIMEOUT = 5002
    QUANT_ENGINE_UNAVAILABLE = 5003

    # 限流错误码
    RATE_LIMIT_EXCEEDED = 6000


class BusinessException(Exception):
    """业务异常类."""

    def __init__(self, error_code: int, message: str, details: Any = None):
        self.error_code = error_code
        self.message = message
        self.details = details
        super().__init__(self.message)


def create_error_response(
    error_code: int, message: str, details: Any = None, status_code: int = 200
) -> Dict[str, Any]:
    """创建统一错误响应格式.

    Args:
        error_code: 错误码
        message: 错误消息
        details: 错误详情
        status_code: HTTP状态码

    Returns:
        错误响应字典
    """
    response = {
        "code": error_code,
        "message": message,
        "data": None,
    }
    if details:
        response["details"] = details
    return response


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """处理请求验证异常."""
    errors = []
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error.get("loc", []))
        message = error.get("msg", "")
        errors.append(f"{field}: {message}")

    error_message = "; ".join(errors)
    logger.warning(
        "请求验证失败: path=%s, errors=%s, requestId=%s",
        request.url.path,
        error_message,
        get_request_id(),
    )

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=create_error_response(
            ErrorCode.INVALID_PARAMETER,
            f"参数验证失败: {error_message}",
            details=exc.errors(),
            status_code=status.HTTP_400_BAD_REQUEST,
        ),
    )


async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """处理HTTP异常."""
    error_code = ErrorCode.INTERNAL_ERROR
    if exc.status_code == 401:
        error_code = ErrorCode.UNAUTHORIZED
    elif exc.status_code == 404:
        error_code = ErrorCode.DATA_NOT_FOUND
    elif exc.status_code == 400:
        error_code = ErrorCode.INVALID_PARAMETER
    elif exc.status_code == 429:
        error_code = ErrorCode.RATE_LIMIT_EXCEEDED

    logger.warning(
        "HTTP异常: path=%s, status=%d, detail=%s, requestId=%s",
        request.url.path,
        exc.status_code,
        exc.detail,
        get_request_id(),
    )

    return JSONResponse(
        status_code=exc.status_code,
        content=create_error_response(
            error_code, str(exc.detail), status_code=exc.status_code
        ),
    )


async def business_exception_handler(request: Request, exc: BusinessException) -> JSONResponse:
    """处理业务异常."""
    logger.warning(
        "业务异常: path=%s, code=%d, message=%s, requestId=%s",
        request.url.path,
        exc.error_code,
        exc.message,
        get_request_id(),
        exc_info=True,
    )

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content=create_error_response(exc.error_code, exc.message, exc.details),
    )


async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """处理所有未捕获的异常."""
    error_traceback = traceback.format_exc()
    logger.error(
        "系统异常: path=%s, message=%s, requestId=%s, traceback=%s",
        request.url.path,
        str(exc),
        get_request_id(),
        error_traceback,
        exc_info=True,
    )

    # 生产环境不返回详细错误信息
    message = "系统内部错误，请稍后重试"
    if request.app.debug:
        message = str(exc)

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=create_error_response(
            ErrorCode.INTERNAL_ERROR,
            message,
            details=error_traceback if request.app.debug else None,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        ),
    )


def register_error_handlers(app) -> None:
    """注册错误处理器到FastAPI应用.

    Args:
        app: FastAPI应用实例
    """
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(BusinessException, business_exception_handler)
    app.add_exception_handler(Exception, general_exception_handler)
