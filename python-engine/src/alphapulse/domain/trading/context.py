from pydantic import BaseModel, ConfigDict

from alphapulse.domain.trading.enums import EventType, PermissionScope


class MissingContextError(ValueError):
    def __init__(self, event_type: EventType, missing_fields: tuple[str, ...]) -> None:
        self.event_type = event_type
        self.missing_fields = missing_fields
        fields = ", ".join(missing_fields)
        super().__init__(f"{event_type} is missing required context fields: {fields}")


class ExecutionContext(BaseModel):
    model_config = ConfigDict(frozen=True)

    user_id: str | None = None
    account_id: str | None = None
    strategy_id: str | None = None
    run_id: str | None = None
    job_id: str | None = None
    agent_token_id: str | None = None
    permission_scope: PermissionScope | None = None
    idempotency_key: str | None = None
    request_id: str | None = None
