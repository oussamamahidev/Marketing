"""Typed append-only audit port; only safe state crosses the persistence boundary."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Protocol
from uuid import UUID, uuid4


class AuditSource(StrEnum):
    HUMAN = "HUMAN"
    AI = "AI"
    SYSTEM = "SYSTEM"


@dataclass(frozen=True)
class SafeState:
    status: str | None = None
    version: int | None = None
    disabled: bool | None = None
    payload_hash: str | None = None

    def as_dict(self) -> dict[str, object]:
        return {key: value for key, value in vars(self).items() if value is not None}


@dataclass(frozen=True)
class AuditEvent:
    event_id: UUID
    actor_id: UUID | None
    seller_id: UUID | None
    action: str
    object_type: str
    object_id: UUID | None
    before: dict[str, object]
    after: dict[str, object]
    request_id: UUID | None
    approval_id: UUID | None
    execution_id: UUID | None
    source: AuditSource
    occurred_at: datetime


class AuditWriter(Protocol):
    async def append(self, event: AuditEvent) -> None: ...


class AuditService:
    """Records controlled metadata in the caller's transaction, never raw payloads."""

    def __init__(self, writer: AuditWriter) -> None:
        self.writer = writer

    async def record(
        self,
        *,
        action: str,
        object_type: str,
        object_id: UUID,
        actor_id: UUID | None,
        seller_id: UUID | None,
        before: SafeState,
        after: SafeState,
        request_id: UUID | None,
        now: datetime,
        approval_id: UUID | None = None,
        execution_id: UUID | None = None,
        source: AuditSource = AuditSource.HUMAN,
    ) -> None:
        await self.writer.append(
            AuditEvent(
                uuid4(),
                actor_id,
                seller_id,
                action,
                object_type,
                object_id,
                before.as_dict(),
                after.as_dict(),
                request_id,
                approval_id,
                execution_id,
                source,
                now,
            )
        )
