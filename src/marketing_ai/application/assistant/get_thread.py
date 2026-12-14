"""Seller-scoped reads/creation over a fresh unit of work; never model calls."""

from datetime import datetime
from uuid import UUID

from marketing_ai.application.assistant.contracts import (
    AssistantLimits,
    AssistantOperation,
    AssistantStore,
    AssistantThread,
    ThreadView,
)


class GetThread:
    def __init__(self, store: AssistantStore, limits: AssistantLimits) -> None:
        self.store, self.limits = store, limits

    async def create(self, *, seller_id: UUID, now: datetime) -> AssistantThread:
        async with self.store() as unit:
            thread = await unit.repository.create_thread(
                seller_id=seller_id, now=now, limits=self.limits
            )
            await unit.transaction.commit()
            return thread

    async def execute(self, *, seller_id: UUID, thread_id: UUID, now: datetime) -> ThreadView:
        async with self.store() as unit:
            return await unit.repository.get_thread(
                seller_id=seller_id, thread_id=thread_id, now=now, limit=self.limits.history_size
            )

    async def operation(
        self, *, seller_id: UUID, thread_id: UUID, operation_id: UUID, now: datetime
    ) -> AssistantOperation:
        async with self.store() as unit:
            return await unit.repository.get_operation(
                seller_id=seller_id, thread_id=thread_id, operation_id=operation_id, now=now
            )
