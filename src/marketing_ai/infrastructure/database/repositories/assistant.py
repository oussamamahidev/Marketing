"""Tenant-scoped SQL ledger, serialized quota admission and bounded text history.

Never commits: application owns the transaction. Independent sessions are used
by HTTP admission and detached execution. Tested with disposable PostgreSQL.
"""

import hashlib
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import delete, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.application.assistant.contracts import (
    AssistantLimits,
    AssistantMessage,
    AssistantOperation,
    AssistantThread,
    ThreadView,
)
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.infrastructure.database.models.assistant import AssistantMessageModel as Message
from marketing_ai.infrastructure.database.models.assistant import (
    AssistantOperationModel as Operation,
)
from marketing_ai.infrastructure.database.models.assistant import AssistantThreadModel as Thread


def operation_view(row: Operation) -> AssistantOperation:
    return AssistantOperation(
        row.operation_id,
        row.thread_id,
        row.status,
        row.intent,
        row.result,
        row.failure_code,
        row.cost_centimes,
    )


class AssistantRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _lock(self, seller_id: UUID) -> None:
        digest = hashlib.sha256(f"assistant:{seller_id}".encode()).digest()
        await self.session.execute(
            text("SELECT pg_advisory_xact_lock(:key)"),
            {"key": int.from_bytes(digest[:8], "big", signed=True)},
        )

    async def _cleanup(self, seller_id: UUID, now: datetime) -> None:
        # Keep current-day quota receipts even with a shorter deployment TTL.
        day = now.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        await self.session.execute(
            delete(Thread).where(
                Thread.seller_id == seller_id, Thread.expires_at <= now, Thread.created_at < day
            )
        )

    async def _thread(self, seller_id: UUID, thread_id: UUID, now: datetime) -> Thread:
        row = await self.session.scalar(
            select(Thread).where(
                Thread.seller_id == seller_id,
                Thread.thread_id == thread_id,
                Thread.expires_at > now,
            )
        )
        if row is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        return row

    async def create_thread(
        self, *, seller_id: UUID, now: datetime, limits: AssistantLimits
    ) -> AssistantThread:
        await self._lock(seller_id)
        await self._cleanup(seller_id, now)
        minute, day = (
            now - timedelta(minutes=1),
            now.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0),
        )
        minute_count = (
            await self.session.scalar(
                select(func.count())
                .select_from(Thread)
                .where(Thread.seller_id == seller_id, Thread.created_at > minute)
            )
            or 0
        )
        day_count = (
            await self.session.scalar(
                select(func.count())
                .select_from(Thread)
                .where(Thread.seller_id == seller_id, Thread.created_at >= day)
            )
            or 0
        )
        if minute_count >= limits.creations_per_minute or day_count >= limits.runs_per_day:
            raise ApplicationError(ErrorCode.RATE_LIMITED)
        row = Thread(
            thread_id=uuid4(),
            seller_id=seller_id,
            created_at=now,
            expires_at=now + timedelta(hours=limits.retention_hours),
        )
        self.session.add(row)
        await self.session.flush()
        return AssistantThread(row.thread_id, row.created_at, row.expires_at)

    async def get_thread(
        self, *, seller_id: UUID, thread_id: UUID, now: datetime, limit: int
    ) -> ThreadView:
        thread = await self._thread(seller_id, thread_id, now)
        rows = (
            await self.session.scalars(
                select(Message)
                .where(Message.seller_id == seller_id, Message.thread_id == thread_id)
                .order_by(Message.created_at.desc(), Message.message_id.desc())
                .limit(limit)
            )
        ).all()
        return ThreadView(
            AssistantThread(thread.thread_id, thread.created_at, thread.expires_at),
            tuple(
                AssistantMessage(
                    row.message_id, row.role, row.text, row.created_at, row.operation_id
                )
                for row in reversed(rows)
            ),
        )

    async def get_operation(
        self, *, seller_id: UUID, thread_id: UUID, operation_id: UUID, now: datetime
    ) -> AssistantOperation:
        await self._thread(seller_id, thread_id, now)
        row = await self.session.scalar(
            select(Operation).where(
                Operation.seller_id == seller_id,
                Operation.thread_id == thread_id,
                Operation.operation_id == operation_id,
            )
        )
        if row is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        return operation_view(row)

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
    ) -> tuple[AssistantOperation, bool]:
        await self._lock(seller_id)
        await self._cleanup(seller_id, now)
        thread = await self._thread(seller_id, thread_id, now)
        existing = await self.session.scalar(
            select(Operation).where(
                Operation.seller_id == seller_id, Operation.idempotency_key == key
            )
        )
        if existing is not None:
            if existing.thread_id != thread_id or existing.request_digest != digest:
                raise ApplicationError(ErrorCode.STATE_CONFLICT)
            return operation_view(existing), False
        if thread.expires_at <= now + timedelta(seconds=limits.stream_seconds):
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        minute, day = (
            now - timedelta(minutes=1),
            now.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0),
        )
        recent = (
            await self.session.scalar(
                select(func.count())
                .select_from(Operation)
                .where(Operation.seller_id == seller_id, Operation.requested_at > minute)
            )
            or 0
        )
        count, cost = (
            await self.session.execute(
                select(func.count(), func.coalesce(func.sum(Operation.cost_centimes), 0)).where(
                    Operation.seller_id == seller_id, Operation.requested_at >= day
                )
            )
        ).one()
        if recent >= limits.requests_per_minute or count >= limits.runs_per_day:
            raise ApplicationError(ErrorCode.RATE_LIMITED)
        reserved = (
            max(0, limits.cost_centimes_per_day - int(cost)) if intent == "start_proposal" else 0
        )
        if intent == "start_proposal" and reserved == 0:
            raise ApplicationError(ErrorCode.AI_BUDGET_EXCEEDED)
        row = Operation(
            operation_id=uuid4(),
            seller_id=seller_id,
            thread_id=thread_id,
            actor_id=actor_id,
            idempotency_key=key,
            request_digest=digest,
            intent=intent,
            status="RUNNING",
            requested_at=now,
            input_units=input_units,
            cost_centimes=reserved,
        )
        self.session.add(row)
        await self.session.flush()
        self.session.add(
            Message(
                message_id=uuid4(),
                seller_id=seller_id,
                thread_id=thread_id,
                operation_id=row.operation_id,
                role="user",
                text=text,
                created_at=now,
            )
        )
        await self.session.flush()
        await self._prune(seller_id, thread_id, limits.history_size)
        return operation_view(row), True

    async def _prune(self, seller_id: UUID, thread_id: UUID, maximum: int) -> None:
        retained = (
            select(Message.message_id)
            .where(Message.seller_id == seller_id, Message.thread_id == thread_id)
            .order_by(Message.created_at.desc(), Message.message_id.desc())
            .limit(maximum)
        )
        await self.session.execute(
            delete(Message).where(
                Message.seller_id == seller_id,
                Message.thread_id == thread_id,
                Message.message_id.not_in(retained),
            )
        )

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
    ) -> AssistantOperation:
        await self._lock(seller_id)
        row = await self.session.scalar(
            select(Operation)
            .where(Operation.seller_id == seller_id, Operation.operation_id == operation_id)
            .with_for_update()
        )
        if row is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if row.status != "RUNNING":
            return operation_view(row)
        row.status, row.result, row.failure_code, row.cost_centimes = (
            ("FAILED" if failure_code else "COMPLETED"),
            result,
            failure_code,
            cost_centimes,
        )
        self.session.add(
            Message(
                message_id=uuid4(),
                seller_id=seller_id,
                thread_id=row.thread_id,
                operation_id=operation_id,
                role="assistant",
                text=str(result["display"])
                if result
                else "The operation could not complete. Check its status before retrying.",
                created_at=now,
            )
        )
        await self.session.flush()
        await self._prune(seller_id, row.thread_id, limits.history_size)
        return operation_view(row)
