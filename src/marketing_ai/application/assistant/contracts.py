"""Bounded assistant records and unit-of-work port; SQL stays in Infrastructure.

Used by message/thread use cases and SQL adapter; covered by API and real SQL tests.
"""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True)
class AssistantLimits:
    history_size: int
    retention_hours: int
    instruction_chars: int
    input_tokens: int
    output_tokens: int
    requests_per_minute: int
    creations_per_minute: int
    runs_per_day: int
    cost_centimes_per_day: int
    stream_seconds: int

    def __post_init__(self) -> None:
        if (
            any(
                type(value) is not int or value <= 0
                for key, value in self.__dict__.items()
                if key != "cost_centimes_per_day"
            )
            or type(self.cost_centimes_per_day) is not int
            or self.cost_centimes_per_day < 0
        ):
            raise ValueError("Assistant limits must be configured positive integers")
        if timedelta(seconds=self.stream_seconds) >= timedelta(hours=self.retention_hours):
            raise ValueError("Assistant operation deadline must fit within thread retention")


@dataclass(frozen=True)
class AssistantThread:
    thread_id: UUID
    created_at: datetime
    expires_at: datetime


@dataclass(frozen=True)
class AssistantMessage:
    message_id: UUID
    role: str
    text: str
    created_at: datetime
    operation_id: UUID


@dataclass(frozen=True)
class AssistantOperation:
    operation_id: UUID
    thread_id: UUID
    status: str
    intent: str
    result: dict[str, object] | None = None
    failure_code: str | None = None
    cost_allowance_centimes: int = 0


@dataclass(frozen=True)
class ThreadView:
    thread: AssistantThread
    messages: tuple[AssistantMessage, ...]


class AssistantRepository(Protocol):
    async def create_thread(
        self, *, seller_id: UUID, now: datetime, limits: AssistantLimits
    ) -> AssistantThread: ...
    async def get_thread(
        self, *, seller_id: UUID, thread_id: UUID, now: datetime, limit: int
    ) -> ThreadView: ...
    async def get_operation(
        self, *, seller_id: UUID, thread_id: UUID, operation_id: UUID, now: datetime
    ) -> AssistantOperation: ...
    async def reserve(
        self,
        *,
        seller_id: UUID,
        thread_id: UUID,
        actor_id: UUID,
        key: str,
        digest: str,
        intent: str,
        text: str,
        input_units: int,
        now: datetime,
        limits: AssistantLimits,
    ) -> tuple[AssistantOperation, bool]: ...
    async def finish(
        self,
        *,
        seller_id: UUID,
        operation_id: UUID,
        result: dict[str, object] | None,
        failure_code: str | None,
        cost_centimes: int,
        now: datetime,
        limits: AssistantLimits,
    ) -> AssistantOperation: ...


class AssistantTransaction(Protocol):
    async def commit(self) -> None: ...


@dataclass(frozen=True)
class AssistantUnitOfWork:
    repository: AssistantRepository
    transaction: AssistantTransaction


AssistantStore = Callable[[], AbstractAsyncContextManager[AssistantUnitOfWork]]
