from enum import StrEnum


class EventType(StrEnum):
    TIMER = "TIMER"
    MARKET_DATA = "MARKET_DATA"
    SIGNAL = "SIGNAL"
    ORDER_REQUEST = "ORDER_REQUEST"
    ORDER = "ORDER"
    TRADE = "TRADE"
    POSITION = "POSITION"
    ACCOUNT = "ACCOUNT"
    AUDIT = "AUDIT"
    RISK_REJECT = "RISK_REJECT"
    BACKTEST_STARTED = "BACKTEST_STARTED"
    BACKTEST_PROGRESS = "BACKTEST_PROGRESS"
    BACKTEST_COMPLETED = "BACKTEST_COMPLETED"
    BACKTEST_FAILED = "BACKTEST_FAILED"
    AGENT_ACTION = "AGENT_ACTION"


class PermissionScope(StrEnum):
    READ = "R"
    WRITE = "W"
    BACKTEST = "B"
    NOTIFY = "N"
    CREDENTIALS = "C"
    TRADING = "T"


class AssetClass(StrEnum):
    STOCK = "stock"
    FUND = "fund"
    INDEX = "index"


class OrderSide(StrEnum):
    BUY = "buy"
    SELL = "sell"


class OrderType(StrEnum):
    MARKET = "market"
    LIMIT = "limit"


class OrderStatus(StrEnum):
    CREATED = "CREATED"
    RISK_CHECKING = "RISK_CHECKING"
    RISK_REJECTED = "RISK_REJECTED"
    SUBMITTING = "SUBMITTING"
    ACCEPTED = "ACCEPTED"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCEL_REQUESTED = "CANCEL_REQUESTED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


class RiskDecisionStatus(StrEnum):
    ALLOWED = "allowed"
    REJECTED = "rejected"
