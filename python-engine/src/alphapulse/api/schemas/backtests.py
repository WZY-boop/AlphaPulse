"""Pydantic models for backtest API."""

from __future__ import annotations

from datetime import date
from typing import Literal, Optional, List

from pydantic import BaseModel, Field, field_validator, model_validator


SYMBOL_PATTERN = r"^[0-9A-Za-z._-]{1,16}$"


class BacktestRequest(BaseModel):
    """回测请求参数模型，提供严格的输入验证。"""

    symbol: str = Field(
        ...,
        pattern=SYMBOL_PATTERN,
        description="股票代码（如 000001），仅允许字母、数字、点、下划线和中划线",
    )
    strategy: Literal["sma_cross"] = Field(
        "sma_cross",
        description="回测策略类型，目前仅支持 sma_cross",
    )
    fast: int = Field(5, ge=1, le=250, description="快线窗口期，必须为正整数")
    slow: int = Field(20, ge=1, le=500, description="慢线窗口期，必须为正整数且大于 fast")
    initial_capital: float = Field(
        100_000.0,
        gt=0,
        description="初始资金，必须大于0",
    )
    start: date = Field(..., description="开始日期 (YYYY-MM-DD)")
    end: date = Field(..., description="结束日期 (YYYY-MM-DD)")
    # 交易成本配置（可选）
    commission_rate: Optional[float] = Field(
        None,
        ge=0,
        le=0.01,
        description="佣金费率（如0.0003表示万三），默认0.0003",
    )
    stamp_tax_rate: Optional[float] = Field(
        None,
        ge=0,
        le=0.01,
        description="印花税（仅卖出，如0.001表示千一），默认0.001",
    )
    transfer_fee_rate: Optional[float] = Field(
        None,
        ge=0,
        le=0.001,
        description="过户费（如0.00002表示万0.2），默认0.00002",
    )
    slippage_rate: Optional[float] = Field(
        None,
        ge=0,
        le=0.01,
        description="滑点（如0.001表示千一），默认0.001",
    )
    # 止损止盈配置（可选）
    stop_loss_ratio: Optional[float] = Field(
        None,
        ge=-0.5,
        le=0,
        description="止损比例（如-0.05表示-5%），默认不启用止损",
    )
    take_profit_ratio: Optional[float] = Field(
        None,
        ge=0,
        le=2.0,
        description="止盈比例（如0.10表示+10%），默认不启用止盈",
    )

    @field_validator("symbol")
    @classmethod
    def symbol_must_be_safe(cls, v: str) -> str:
        # 基本 XSS 防护：禁止尖括号
        if "<" in v or ">" in v:
            raise ValueError("symbol 不能包含 HTML 标签字符")
        return v

    @model_validator(mode="after")
    def validate_dates_and_windows(self) -> "BacktestRequest":
        if self.end < self.start:
            raise ValueError("结束日期必须大于或等于开始日期")
        if self.fast >= self.slow:
            raise ValueError("fast 窗口必须小于 slow 窗口")
        return self


class PortfolioBacktestRequest(BaseModel):
    """组合回测请求参数模型."""

    symbols: List[str] = Field(
        ...,
        min_length=1,
        max_length=20,
        description="股票代码列表（如 ['000001', '000002']），支持 1-20 只股票",
    )
    strategy: Literal["sma_cross"] = Field(
        "sma_cross",
        description="回测策略类型，目前仅支持 sma_cross",
    )
    fast: int = Field(5, ge=1, le=250, description="快线窗口期")
    slow: int = Field(20, ge=1, le=500, description="慢线窗口期")
    initial_capital: float = Field(
        100_000.0,
        gt=0,
        description="初始资金",
    )
    start: date = Field(..., description="开始日期 (YYYY-MM-DD)")
    end: date = Field(..., description="结束日期 (YYYY-MM-DD)")
    commission_rate: Optional[float] = Field(None, ge=0, le=0.01)
    stamp_tax_rate: Optional[float] = Field(None, ge=0, le=0.01)
    transfer_fee_rate: Optional[float] = Field(None, ge=0, le=0.001)
    slippage_rate: Optional[float] = Field(None, ge=0, le=0.01)
    stop_loss_ratio: Optional[float] = Field(None, ge=-0.5, le=0)
    take_profit_ratio: Optional[float] = Field(None, ge=0, le=2.0)
    allocation_mode: Literal["equal_weight", "fixed_weight"] = Field(
        "equal_weight",
        description="资金分配模式：equal_weight(等权重) 或 fixed_weight(固定权重)",
    )

    @field_validator("symbols")
    @classmethod
    def symbols_must_be_safe(cls, v: List[str]) -> List[str]:
        for s in v:
            if "<" in s or ">" in s:
                raise ValueError("symbol 不能包含 HTML 标签字符")
            if not (1 <= len(s) <= 16):
                raise ValueError("每个 symbol 长度须在 1-16 之间")
        return v

    @model_validator(mode="after")
    def validate_dates_and_windows(self) -> "PortfolioBacktestRequest":
        if self.end < self.start:
            raise ValueError("结束日期必须大于或等于开始日期")
        if self.fast >= self.slow:
            raise ValueError("fast 窗口必须小于 slow 窗口")
        return self
