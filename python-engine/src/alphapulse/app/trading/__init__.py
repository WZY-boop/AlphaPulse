"""Trading runtime application services."""

from alphapulse.app.trading.event_engine import EventEngine
from alphapulse.app.trading.event_store import JsonlEventStore
from alphapulse.app.trading.metrics import (
    ClosedTradeMetric,
    KernelBacktestMetrics,
    KernelBacktestMetricsBuilder,
)
from alphapulse.app.trading.order_service import (
    DuplicateOrderRequestError,
    PaperTradingLoop,
    PaperTradingResult,
)
from alphapulse.app.trading.paper_gateway import PaperExecution, PaperGateway
from alphapulse.app.trading.portfolio import InMemoryPortfolio, PortfolioSnapshot
from alphapulse.app.trading.read_model import (
    AccountTimelinePoint,
    EquityPoint,
    KernelBacktestResult,
    KernelBacktestResultBuilder,
    OrderTimelinePoint,
    PositionTimelinePoint,
    TradeTimelinePoint,
)
from alphapulse.app.trading.recovery import PortfolioRecovery, recover_processed_request_ids
from alphapulse.app.trading.risk import RiskPreCheck
from alphapulse.app.trading.strategy_runtime import (
    LegacyStrategySignalAdapter,
    StrategyOrderIntent,
    StrategyPaperRuntime,
    StrategyRuntimeResult,
)

__all__ = [
    "AccountTimelinePoint",
    "ClosedTradeMetric",
    "DuplicateOrderRequestError",
    "EquityPoint",
    "EventEngine",
    "InMemoryPortfolio",
    "JsonlEventStore",
    "KernelBacktestResult",
    "KernelBacktestMetrics",
    "KernelBacktestMetricsBuilder",
    "KernelBacktestResultBuilder",
    "LegacyStrategySignalAdapter",
    "OrderTimelinePoint",
    "PaperExecution",
    "PaperGateway",
    "PaperTradingLoop",
    "PaperTradingResult",
    "PortfolioRecovery",
    "PortfolioSnapshot",
    "PositionTimelinePoint",
    "RiskPreCheck",
    "StrategyOrderIntent",
    "StrategyPaperRuntime",
    "StrategyRuntimeResult",
    "TradeTimelinePoint",
    "recover_processed_request_ids",
]
