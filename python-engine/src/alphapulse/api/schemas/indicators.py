"""Pydantic models for indicators API."""

from __future__ import annotations

from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


SYMBOL_PATTERN = r"^[0-9A-Za-z._-]{1,16}$"


class IndicatorRequest(BaseModel):
    """技术指标计算请求参数模型。"""

    symbol: str = Field(
        ...,
        pattern=SYMBOL_PATTERN,
        description="股票代码（如 000001），仅允许字母、数字、点、下划线和中划线",
    )
    indicator: Literal["SMA", "EMA", "RSI", "MACD"] = Field(
        ...,
        description="指标类型：SMA、EMA、RSI、MACD",
    )
    window: Optional[int] = Field(
        default=None,
        ge=1,
        le=500,
        description="窗口期，对 SMA / EMA / RSI 有效",
    )
    fast: Optional[int] = Field(
        default=12,
        ge=1,
        le=500,
        description="MACD 快线窗口",
    )
    slow: Optional[int] = Field(
        default=26,
        ge=1,
        le=500,
        description="MACD 慢线窗口",
    )
    signal: Optional[int] = Field(
        default=9,
        ge=1,
        le=500,
        description="MACD 信号线窗口",
    )
    start: Optional[date] = Field(
        default=None,
        description="开始日期 (YYYY-MM-DD)，可选；未提供时将使用所有可用数据",
    )
    end: Optional[date] = Field(
        default=None,
        description="结束日期 (YYYY-MM-DD)，可选；未提供时将使用所有可用数据",
    )

    @field_validator("symbol")
    @classmethod
    def symbol_must_be_safe(cls, v: str) -> str:
        if "<" in v or ">" in v:
            raise ValueError("symbol 不能包含 HTML 标签字符")
        return v

    @field_validator("indicator")
    @classmethod
    def indicator_uppercase(cls, v: str) -> str:
        return v.upper()

    @model_validator(mode="after")
    def validate_dates_and_params(self) -> "IndicatorRequest":
        if self.start and self.end and self.end < self.start:
            raise ValueError("结束日期必须大于或等于开始日期")

        if self.indicator in {"SMA", "EMA", "RSI"}:
            if self.window is None:
                raise ValueError("window 为必填项（SMA/EMA/RSI）")
        if self.indicator == "MACD":
            if self.fast is None or self.slow is None or self.signal is None:
                raise ValueError("fast, slow, signal 为 MACD 必填项")
            if self.fast >= self.slow:
                raise ValueError("MACD fast 必须小于 slow")
        return self


