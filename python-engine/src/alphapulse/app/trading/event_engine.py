"""Synchronous in-process event engine for the trading kernel."""

from collections import defaultdict, deque
from collections.abc import Callable
from datetime import UTC, datetime
from uuid import uuid4

from alphapulse.domain.trading.enums import EventType
from alphapulse.domain.trading.events import Event, EventHandler

Clock = Callable[[], datetime]


class EventEngine:
    """Small deterministic event engine with typed and general handlers."""

    def __init__(self, clock: Clock | None = None) -> None:
        self._clock = clock or (lambda: datetime.now(UTC))
        self._queue: deque[Event] = deque()
        self._handlers: dict[EventType, list[EventHandler]] = defaultdict(list)
        self._general_handlers: list[EventHandler] = []
        self._running = False

    @property
    def is_running(self) -> bool:
        return self._running

    def start(self) -> None:
        self._running = True

    def stop(self) -> None:
        self._running = False
        self._queue.clear()

    def register(self, event_type: EventType, handler: EventHandler) -> None:
        handlers = self._handlers[event_type]
        if handler not in handlers:
            handlers.append(handler)

    def unregister(self, event_type: EventType, handler: EventHandler) -> None:
        handlers = self._handlers[event_type]
        if handler in handlers:
            handlers.remove(handler)

    def register_general(self, handler: EventHandler) -> None:
        if handler not in self._general_handlers:
            self._general_handlers.append(handler)

    def unregister_general(self, handler: EventHandler) -> None:
        if handler in self._general_handlers:
            self._general_handlers.remove(handler)

    def put(self, event: Event) -> None:
        if not self._running:
            raise RuntimeError("EventEngine is not running")
        event.validate_for_publish()
        self._queue.append(event)

    def emit_timer(self, source: str = "event-engine") -> Event:
        event = Event(
            type=EventType.TIMER,
            timestamp=self._clock(),
            correlation_id=f"timer-{uuid4()}",
            source=source,
            payload={},
        )
        self.put(event)
        return event

    def drain(self, max_events: int | None = None) -> int:
        processed = 0
        while self._queue and (max_events is None or processed < max_events):
            event = self._queue.popleft()
            self._dispatch(event)
            processed += 1
        return processed

    def _dispatch(self, event: Event) -> None:
        for handler in list(self._handlers[event.type]):
            handler(event)
        for handler in list(self._general_handlers):
            handler(event)
