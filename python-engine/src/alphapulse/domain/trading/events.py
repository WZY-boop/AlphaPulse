from collections.abc import Callable
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, field_validator

from alphapulse.domain.trading.context import ExecutionContext, MissingContextError
from alphapulse.domain.trading.enums import EventType

COMMAND_EVENT_TYPES = frozenset({EventType.ORDER_REQUEST})


def is_command_event(event_type: EventType) -> bool:
    return event_type in COMMAND_EVENT_TYPES


class Event(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: EventType
    timestamp: datetime
    correlation_id: str
    source: str
    payload: dict[str, Any]
    context: ExecutionContext | None = None

    @field_validator("timestamp")
    @classmethod
    def _timestamp_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must be timezone-aware")
        return value

    def validate_for_publish(self) -> None:
        if self.type is not EventType.ORDER_REQUEST:
            return

        missing_fields = self._missing_order_request_context_fields()
        if missing_fields:
            raise MissingContextError(self.type, missing_fields)

    def _missing_order_request_context_fields(self) -> tuple[str, ...]:
        if self.context is None:
            return (
                "user_id",
                "account_id",
                "permission_scope",
                "idempotency_key",
                "request_id",
            )

        required_fields = (
            "user_id",
            "account_id",
            "permission_scope",
            "idempotency_key",
            "request_id",
        )
        return tuple(
            field_name
            for field_name in required_fields
            if getattr(self.context, field_name) is None
        )


EventHandler = Callable[[Event], None]
