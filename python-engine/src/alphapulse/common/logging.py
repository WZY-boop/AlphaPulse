"""统一日志配置模块."""

import json
import logging
import sys
import socket
from datetime import datetime
from typing import Any, Dict, Optional
from contextvars import ContextVar
from logging.handlers import RotatingFileHandler
import os

# 请求ID上下文变量
_request_id: ContextVar[Optional[str]] = ContextVar("request_id", default=None)


def get_request_id() -> Optional[str]:
    """获取当前请求ID."""
    return _request_id.get()


def set_request_id(request_id: str) -> None:
    """设置当前请求ID."""
    _request_id.set(request_id)


def clear_request_id() -> None:
    """清除当前请求ID."""
    _request_id.set(None)


class JsonFormatter(logging.Formatter):
    """JSON格式日志格式化器."""

    def __init__(self):
        super().__init__()
        self.service_name = os.getenv("SERVICE_NAME", "alphapulse-engine")

    def format(self, record: logging.LogRecord) -> str:
        """格式化日志记录为JSON格式."""
        log_data: Dict[str, Any] = {
            "timestamp": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "service": self.service_name,
            "thread": record.threadName,
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # 添加请求ID
        request_id = get_request_id()
        if request_id:
            log_data["requestId"] = request_id

        # 添加异常信息
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
            log_data["stackTrace"] = self.formatStack(record.stack_info)

        # 添加额外字段
        if hasattr(record, "extra"):
            log_data.update(record.extra)

        return json.dumps(log_data, ensure_ascii=False)


class LogstashHandler(logging.Handler):
    """Logstash TCP Handler，用于将日志发送到Logstash."""

    def __init__(self, host: str = "logstash", port: int = 5001):
        super().__init__()
        self.host = host
        self.port = port
        self.socket = None
        self._connect()

    def _connect(self):
        """建立TCP连接."""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(5)
            self.socket.connect((self.host, self.port))
        except (socket.error, OSError) as e:
            # 连接失败时静默处理，避免影响主程序
            self.socket = None
            if os.getenv("LOGSTASH_DEBUG", "false").lower() == "true":
                print(f"Logstash connection failed: {e}", file=sys.stderr)

    def emit(self, record: logging.LogRecord):
        """发送日志记录到Logstash."""
        if not self.socket:
            try:
                self._connect()
            except Exception:
                return

        if not self.socket:
            return

        try:
            # 使用JsonFormatter格式化日志
            formatter = JsonFormatter()
            log_message = formatter.format(record)
            # 添加换行符，Logstash使用json_lines codec
            log_message += "\n"
            self.socket.sendall(log_message.encode("utf-8"))
        except (socket.error, OSError):
            # 连接断开，尝试重连
            self.socket = None
            try:
                self._connect()
                if self.socket:
                    log_message = JsonFormatter().format(record) + "\n"
                    self.socket.sendall(log_message.encode("utf-8"))
            except Exception:
                pass
        except Exception:
            # 其他异常，静默处理
            pass

    def close(self):
        """关闭连接."""
        if self.socket:
            try:
                self.socket.close()
            except Exception:
                pass
            self.socket = None
        super().close()


class SensitiveDataFilter(logging.Filter):
    """敏感信息过滤器，用于脱敏."""

    SENSITIVE_FIELDS = [
        "password",
        "token",
        "secret",
        "api_key",
        "apikey",
        "authorization",
        "auth",
        "credential",
    ]

    def filter(self, record: logging.LogRecord) -> bool:
        """过滤敏感信息."""
        if hasattr(record, "msg") and isinstance(record.msg, str):
            msg = record.msg
            for field in self.SENSITIVE_FIELDS:
                # 简单的脱敏处理，实际应用中可以使用更复杂的正则表达式
                import re

                patterns = [
                    rf'"{field}"\s*:\s*"([^"]+)"',  # JSON格式
                    rf"{field}\s*=\s*([^\s]+)",  # 键值对格式
                    rf"{field}\s*:\s*([^\s]+)",  # 冒号格式
                ]
                for pattern in patterns:
                    msg = re.sub(pattern, rf'{field}="***"', msg, flags=re.IGNORECASE)
            record.msg = msg
        return True


def setup_logging(
    log_level: str = "INFO",
    log_file: Optional[str] = None,
    log_dir: str = "logs",
    max_bytes: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 10,
) -> None:
    """配置日志系统.

    Args:
        log_level: 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: 日志文件名，如果为None则只输出到控制台
        log_dir: 日志目录
        max_bytes: 单个日志文件最大大小
        backup_count: 保留的备份文件数量
    """
    # 创建日志目录
    if log_file and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    # 获取根日志记录器
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))

    # 清除现有的处理器
    root_logger.handlers.clear()

    # 创建JSON格式化器
    json_formatter = JsonFormatter()

    # 创建敏感信息过滤器
    sensitive_filter = SensitiveDataFilter()

    # 控制台输出
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(json_formatter)
    console_handler.addFilter(sensitive_filter)
    root_logger.addHandler(console_handler)

    # 文件输出
    if log_file:
        file_path = os.path.join(log_dir, log_file)
        file_handler = RotatingFileHandler(
            file_path, maxBytes=max_bytes, backupCount=backup_count, encoding="utf-8"
        )
        file_handler.setFormatter(json_formatter)
        file_handler.addFilter(sensitive_filter)
        root_logger.addHandler(file_handler)

        # 错误日志单独文件
        error_file_path = os.path.join(log_dir, log_file.replace(".log", "-error.log"))
        error_handler = RotatingFileHandler(
            error_file_path,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding="utf-8",
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(json_formatter)
        error_handler.addFilter(sensitive_filter)
        root_logger.addHandler(error_handler)

    # Logstash输出（如果配置了LOGSTASH_HOST环境变量）
    logstash_host = os.getenv("LOGSTASH_HOST")
    logstash_port = int(os.getenv("LOGSTASH_PORT", "5001"))
    if logstash_host:
        try:
            logstash_handler = LogstashHandler(host=logstash_host, port=logstash_port)
            logstash_handler.setFormatter(json_formatter)
            logstash_handler.addFilter(sensitive_filter)
            root_logger.addHandler(logstash_handler)
        except Exception as e:
            # Logstash连接失败时不影响其他日志输出
            if os.getenv("LOGSTASH_DEBUG", "false").lower() == "true":
                print(f"Failed to setup Logstash handler: {e}", file=sys.stderr)

    # 设置第三方库日志级别
    logging.getLogger("uvicorn").setLevel(logging.WARNING)
    logging.getLogger("fastapi").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """获取日志记录器.

    Args:
        name: 日志记录器名称，通常使用 __name__

    Returns:
        日志记录器实例
    """
    return logging.getLogger(name)


# 默认配置
if not logging.getLogger().handlers:
    setup_logging(
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        log_file=os.getenv("LOG_FILE", "alphapulse-engine.log"),
        log_dir=os.getenv("LOG_DIR", "logs"),
    )
