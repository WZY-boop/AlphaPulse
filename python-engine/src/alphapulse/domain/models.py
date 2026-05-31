"""Domain models for market data."""

from datetime import date
from typing import Optional
from pydantic import BaseModel, ConfigDict, field_serializer
from dataclasses import dataclass


class Candle(BaseModel):
    """K线数据模型."""
    
    model_config = ConfigDict()
    
    symbol: str
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: float
    
    @field_serializer('date')
    def serialize_date(self, value: date, _info) -> str:
        """序列化日期为 ISO 格式字符串."""
        return value.isoformat()


@dataclass
class CostConfig:
    """交易成本配置.
    
    用于回测时计算交易成本，包括：
    - 佣金费率：买入和卖出时都收取
    - 印花税：仅卖出时收取（A股为0.001，即千一）
    - 过户费：买入和卖出时都收取（A股为0.00002，即万0.2）
    - 滑点：买入和卖出时都收取，模拟实际交易中的价格滑点
    """
    
    commission_rate: float = 0.0003  # 佣金费率，默认万三
    stamp_tax_rate: float = 0.001  # 印花税，默认千一（仅卖出）
    transfer_fee_rate: float = 0.00002  # 过户费，默认万0.2
    slippage_rate: float = 0.001  # 滑点，默认千一
    
    def calculate_buy_cost(self, price: float, quantity: int) -> float:
        """计算买入成本（不包括滑点，滑点通过价格调整体现）.
        
        Args:
            price: 买入价格（已考虑滑点）
            quantity: 买入数量
            
        Returns:
            总成本（包括佣金和过户费）
        """
        amount = price * quantity
        commission = amount * self.commission_rate
        transfer_fee = amount * self.transfer_fee_rate
        return commission + transfer_fee
    
    def calculate_sell_cost(self, price: float, quantity: int) -> float:
        """计算卖出成本（不包括滑点，滑点通过价格调整体现）.
        
        Args:
            price: 卖出价格（已考虑滑点）
            quantity: 卖出数量
            
        Returns:
            总成本（包括佣金、印花税和过户费）
        """
        amount = price * quantity
        commission = amount * self.commission_rate
        stamp_tax = amount * self.stamp_tax_rate
        transfer_fee = amount * self.transfer_fee_rate
        return commission + stamp_tax + transfer_fee
    
    def get_buy_price_with_slippage(self, price: float) -> float:
        """获取考虑滑点后的买入价格.
        
        Args:
            price: 原始价格
            
        Returns:
            考虑滑点后的买入价格
        """
        return price * (1 + self.slippage_rate)
    
    def get_sell_price_with_slippage(self, price: float) -> float:
        """获取考虑滑点后的卖出价格.
        
        Args:
            price: 原始价格
            
        Returns:
            考虑滑点后的卖出价格
        """
        return price * (1 - self.slippage_rate)


@dataclass
class StopLossTakeProfit:
    """止损止盈配置.
    
    用于回测时设置止损和止盈条件：
    - 止损比例：当持仓亏损达到此比例时自动卖出（如-0.05表示-5%）
    - 止盈比例：当持仓盈利达到此比例时自动卖出（如0.10表示+10%）
    
    注意：止损和止盈比例都是相对于买入价格的百分比。
    例如，买入价格为100，止损比例为-0.05，则止损价格为95。
    """
    
    stop_loss_ratio: float = -0.05  # 止损比例，默认-5%
    take_profit_ratio: float = 0.10  # 止盈比例，默认+10%
    
    def should_stop_loss(self, buy_price: float, current_price: float) -> bool:
        """判断是否应该止损.
        
        Args:
            buy_price: 买入价格
            current_price: 当前价格
            
        Returns:
            如果应该止损返回True，否则返回False
        """
        if buy_price <= 0:
            return False
        # 计算当前盈亏比例
        profit_ratio = (current_price - buy_price) / buy_price
        return profit_ratio <= self.stop_loss_ratio
    
    def should_take_profit(self, buy_price: float, current_price: float) -> bool:
        """判断是否应该止盈.
        
        Args:
            buy_price: 买入价格
            current_price: 当前价格
            
        Returns:
            如果应该止盈返回True，否则返回False
        """
        if buy_price <= 0:
            return False
        # 计算当前盈亏比例
        profit_ratio = (current_price - buy_price) / buy_price
        return profit_ratio >= self.take_profit_ratio
