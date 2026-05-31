from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Protocol, cast

import pandas as pd  # type: ignore[import-untyped]

from alphapulse.app.trading.event_engine import EventEngine
from alphapulse.app.trading.order_service import PaperTradingLoop, PaperTradingResult
from alphapulse.app.trading.portfolio import InMemoryPortfolio
from alphapulse.domain.trading.context import ExecutionContext
from alphapulse.domain.trading.enums import OrderSide, OrderType
from alphapulse.domain.trading.events import Event
from alphapulse.domain.trading.models import Account, Bar, Position, Signal


class SingleSymbolSignalStrategy(Protocol):
    def generate_signals(self, prices: pd.DataFrame) -> pd.DataFrame:
        ...


class PortfolioSignalStrategy(Protocol):
    def generate_signals(
        self,
        prices_by_symbol: Mapping[str, pd.DataFrame],
    ) -> Mapping[str, pd.DataFrame]:
        ...


@dataclass(frozen=True)
class StrategyOrderIntent:
    signal: Signal
    next_bar: Bar
    quantity: int
    order_type: OrderType = OrderType.MARKET
    price: Decimal | None = None


@dataclass(frozen=True)
class StrategyRuntimeResult:
    events: tuple[Event, ...]
    trading_results: tuple[PaperTradingResult, ...]
    account: Account
    positions: tuple[Position, ...]
    processed_events: int


class LegacyStrategySignalAdapter:
    """Adapts legacy backtest strategy signals into trading-kernel order intents."""

    def from_single_symbol(
        self,
        *,
        strategy: SingleSymbolSignalStrategy,
        symbol: str,
        prices: pd.DataFrame,
        context: ExecutionContext,
        quantity: int,
        order_type: OrderType = OrderType.MARKET,
        source: str | None = None,
    ) -> tuple[StrategyOrderIntent, ...]:
        normalized_prices = _normalize_prices(prices, symbol)
        signal_frame = strategy.generate_signals(normalized_prices)
        return self._intents_for_symbol(
            signal_frame=signal_frame,
            prices=normalized_prices,
            symbol=symbol,
            context=context,
            quantity=quantity,
            order_type=order_type,
            source=source or strategy.__class__.__name__,
            start_sequence=1,
        )

    def from_portfolio(
        self,
        *,
        strategy: PortfolioSignalStrategy,
        prices_by_symbol: Mapping[str, pd.DataFrame],
        context: ExecutionContext,
        quantity: int,
        order_type: OrderType = OrderType.MARKET,
        source: str | None = None,
    ) -> tuple[StrategyOrderIntent, ...]:
        normalized_prices = {
            symbol: _normalize_prices(prices, symbol)
            for symbol, prices in sorted(prices_by_symbol.items())
        }
        signals_by_symbol = strategy.generate_signals(normalized_prices)
        intents: list[StrategyOrderIntent] = []
        sequence = 1

        for symbol in sorted(signals_by_symbol):
            symbol_intents = self._intents_for_symbol(
                signal_frame=signals_by_symbol[symbol],
                prices=normalized_prices[symbol],
                symbol=symbol,
                context=context,
                quantity=quantity,
                order_type=order_type,
                source=source or strategy.__class__.__name__,
                start_sequence=sequence,
            )
            intents.extend(symbol_intents)
            sequence += len(symbol_intents)

        return tuple(intents)

    def _intents_for_symbol(
        self,
        *,
        signal_frame: pd.DataFrame,
        prices: pd.DataFrame,
        symbol: str,
        context: ExecutionContext,
        quantity: int,
        order_type: OrderType,
        source: str,
        start_sequence: int,
    ) -> tuple[StrategyOrderIntent, ...]:
        signals = _normalize_signal_frame(signal_frame)
        price_index_by_date = {_date_key(row["date"]): index for index, row in prices.iterrows()}
        intents: list[StrategyOrderIntent] = []
        sequence = start_sequence

        for _, signal_row in signals.iterrows():
            side = _side_from_legacy_signal(signal_row["signal"])
            if side is None:
                continue

            signal_date_key = _date_key(signal_row["date"])
            price_index = price_index_by_date.get(signal_date_key)
            if price_index is None or price_index + 1 >= len(prices):
                continue

            intent_context = _context_for_intent(
                context,
                symbol=symbol,
                signal_date=signal_date_key,
                sequence=sequence,
            )
            signal = Signal(
                signal_id=_signal_id(intent_context, source, symbol, signal_date_key, sequence),
                symbol=symbol,
                side=side,
                strength=Decimal("1"),
                generated_at=_utc_datetime(signal_row["date"]),
                source=source,
                context=intent_context,
            )
            intents.append(
                StrategyOrderIntent(
                    signal=signal,
                    next_bar=_bar_from_row(symbol, prices.iloc[price_index + 1]),
                    quantity=quantity,
                    order_type=order_type,
                )
            )
            sequence += 1

        return tuple(intents)


class StrategyPaperRuntime:
    """Runs adapted strategy intents through the paper trading kernel."""

    def __init__(
        self,
        *,
        event_engine: EventEngine,
        trading_loop: PaperTradingLoop,
        portfolio: InMemoryPortfolio,
    ) -> None:
        self._event_engine = event_engine
        self._trading_loop = trading_loop
        self._portfolio = portfolio

    def run(self, intents: Iterable[StrategyOrderIntent]) -> StrategyRuntimeResult:
        if not self._event_engine.is_running:
            self._event_engine.start()

        events: list[Event] = []
        results: list[PaperTradingResult] = []
        self._event_engine.register_general(events.append)
        try:
            for intent in intents:
                results.append(
                    self._trading_loop.submit_signal(
                        signal=intent.signal,
                        quantity=intent.quantity,
                        order_type=intent.order_type,
                        next_bar=intent.next_bar,
                        price=intent.price,
                    )
                )
            processed_events = self._event_engine.drain()
        finally:
            self._event_engine.unregister_general(events.append)

        return StrategyRuntimeResult(
            events=tuple(events),
            trading_results=tuple(results),
            account=self._portfolio.account,
            positions=self._portfolio.positions(),
            processed_events=processed_events,
        )


def _normalize_prices(prices: pd.DataFrame, symbol: str) -> pd.DataFrame:
    if prices.empty or "close" not in prices.columns:
        raise ValueError("prices must contain at least one row and a close column")

    normalized = prices.copy()
    if "date" not in normalized.columns:
        normalized = normalized.reset_index()
        if "date" not in normalized.columns:
            normalized["date"] = normalized.index

    normalized["date"] = pd.to_datetime(normalized["date"])
    normalized["symbol"] = symbol
    for column in ("open", "high", "low"):
        if column not in normalized.columns:
            normalized[column] = normalized["close"]
    if "volume" not in normalized.columns:
        normalized["volume"] = 0
    return normalized.sort_values("date").reset_index(drop=True)


def _normalize_signal_frame(signal_frame: pd.DataFrame) -> pd.DataFrame:
    if signal_frame.empty:
        return pd.DataFrame(columns=["date", "signal"])
    if "signal" not in signal_frame.columns:
        raise ValueError("signal frame must contain a signal column")

    normalized = signal_frame.copy()
    if "date" not in normalized.columns:
        normalized = normalized.reset_index()
        if "date" not in normalized.columns:
            normalized["date"] = normalized.index
    normalized["date"] = pd.to_datetime(normalized["date"])
    return normalized.sort_values("date").reset_index(drop=True)


def _side_from_legacy_signal(value: object) -> OrderSide | None:
    numeric_value = Decimal(str(value))
    if numeric_value > Decimal("0"):
        return OrderSide.BUY
    if numeric_value < Decimal("0"):
        return OrderSide.SELL
    return None


def _bar_from_row(symbol: str, row: pd.Series) -> Bar:
    return Bar(
        symbol=symbol,
        date=pd.Timestamp(row["date"]).date(),
        open=_decimal(row["open"]),
        high=_decimal(row["high"]),
        low=_decimal(row["low"]),
        close=_decimal(row["close"]),
        volume=_int_or_zero(row["volume"]),
    )


def _context_for_intent(
    context: ExecutionContext,
    *,
    symbol: str,
    signal_date: pd.Timestamp,
    sequence: int,
) -> ExecutionContext:
    date_token = signal_date.strftime("%Y%m%d")
    base_request_id = context.request_id or "strategy-request"
    base_idempotency_key = context.idempotency_key or base_request_id
    suffix = f"{symbol}-{date_token}-{sequence}"
    return context.model_copy(
        update={
            "request_id": f"{base_request_id}-{suffix}",
            "idempotency_key": f"{base_idempotency_key}-{suffix}",
        }
    )


def _signal_id(
    context: ExecutionContext,
    source: str,
    symbol: str,
    signal_date: pd.Timestamp,
    sequence: int,
) -> str:
    strategy_id = context.strategy_id or source
    return f"{strategy_id}-{symbol}-{signal_date.strftime('%Y%m%d')}-{sequence}"


def _date_key(value: object) -> pd.Timestamp:
    timestamp = pd.Timestamp(value)
    if timestamp.tzinfo is not None:
        timestamp = timestamp.tz_convert("UTC").tz_localize(None)
    return timestamp


def _utc_datetime(value: object) -> datetime:
    timestamp = pd.Timestamp(value)
    if timestamp.tzinfo is None:
        return cast(datetime, timestamp.to_pydatetime().replace(tzinfo=UTC))
    return cast(datetime, timestamp.tz_convert("UTC").to_pydatetime())


def _decimal(value: object) -> Decimal:
    return Decimal(str(value))


def _int_or_zero(value: object) -> int:
    if pd.isna(value):
        return 0
    return int(Decimal(str(value)))
