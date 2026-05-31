from __future__ import annotations

import json
import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

from alphapulse.domain.trading.events import Event
from alphapulse.domain.trading.models import (
    Account,
    Bar,
    Instrument,
    Order,
    OrderRequest,
    Position,
    RiskDecision,
    Signal,
    Tick,
    Trade,
)

PayloadModel = type[BaseModel]

_PAYLOAD_MODELS: dict[str, PayloadModel] = {
    "account": Account,
    "bar": Bar,
    "instrument": Instrument,
    "order": Order,
    "order_request": OrderRequest,
    "position": Position,
    "risk_decision": RiskDecision,
    "signal": Signal,
    "tick": Tick,
    "trade": Trade,
}


class JsonlEventStore:
    """Append-only local JSONL event log for trading-kernel audit evidence."""

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)

    @property
    def path(self) -> Path:
        return self._path

    def append(self, event: Event) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        serialized = json.dumps(
            event.model_dump(mode="json"),
            ensure_ascii=False,
            separators=(",", ":"),
        )
        with self._path.open("a", encoding="utf-8") as event_file:
            event_file.write(serialized)
            event_file.write("\n")
            event_file.flush()
            os.fsync(event_file.fileno())

    def read_events(self) -> Iterator[Event]:
        if not self._path.exists():
            return

        with self._path.open(encoding="utf-8") as event_file:
            for line_number, line in enumerate(event_file, start=1):
                stripped = line.strip()
                if not stripped:
                    continue
                yield self._event_from_line(stripped, line_number)

    @staticmethod
    def _event_from_line(line: str, line_number: int) -> Event:
        try:
            raw_event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSONL event at line {line_number}: {exc.msg}") from exc

        try:
            event = Event.model_validate(raw_event)
        except ValidationError as exc:
            raise ValueError(f"Invalid trading event at line {line_number}: {exc}") from exc
        return decode_event_payload(event)


def decode_event_payload(event: Event) -> Event:
    payload: dict[str, Any] = {
        key: _decode_payload_value(key, value) for key, value in event.payload.items()
    }
    return event.model_copy(update={"payload": payload})


def _decode_payload_value(key: str, value: Any) -> Any:
    model = _PAYLOAD_MODELS.get(key)
    if model is None or not isinstance(value, dict):
        return value
    return model.model_validate(value)
