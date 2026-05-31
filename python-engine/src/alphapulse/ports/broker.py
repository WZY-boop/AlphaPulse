"""Broker interface (optional, for paper trading)."""

from abc import ABC, abstractmethod


class Broker(ABC):
    """交易接口（可选，用于模拟交易）."""
    
    @abstractmethod
    def buy(self, symbol: str, quantity: int, price: float) -> dict:
        """买入股票."""
        pass
    
    @abstractmethod
    def sell(self, symbol: str, quantity: int, price: float) -> dict:
        """卖出股票."""
        pass
