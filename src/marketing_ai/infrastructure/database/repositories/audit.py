"""Insert/read audit adapter and indexed authoritative write barrier; never audit update/delete."""

import asyncio
import logging
from datetime import UTC, datetime
from time import perf_counter
from uuid import UUID, uuid4

from prometheus_client import Counter, Histogram
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from marketing_ai.application.admin.controls import ControlState, WriteAuditContext
from marketing_ai.application.audit.service import AuditEvent, AuditService, AuditSource, SafeState
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.infrastructure.database.models.audit import AuditEventModel, WriteControlModel

logger = logging.getLogger(__name__)
CONTROL_CHECKS = Counter(
    "marketing_ai_write_control_checks_total", "Authoritative Meta write admission", ["outcome"]
)
CONTROL_DURATION = Histogram(
    "marketing_ai_write_control_duration_seconds",
    "Authoritative Meta write barrier latency",
    ["outcome"],
)


class AuditRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def append(self, event: AuditEvent) -> None:
        self.session.add(AuditEventModel(**vars(event)))
        await self.session.flush()

    async def list(self, *, seller_id: UUID, limit: int) -> tuple[AuditEvent, ...]:
        rows = (
            await self.session.scalars(
                select(AuditEventModel)
                .where(
                    AuditEventModel.seller_id == seller_id,
                )
                .order_by(AuditEventModel.occurred_at.desc(), AuditEventModel.event_id.desc())
                .limit(limit)
            )
        ).all()
        return tuple(
            AuditEvent(
                row.event_id,
                row.actor_id,
                row.seller_id,
                row.action,
                row.object_type,
                row.object_id,
                row.before,
                row.after,
                row.request_id,
                row.approval_id,
                row.execution_id,
                AuditSource(row.source),
                row.occurred_at,
            )
            for row in rows
        )


class ControlRepository:
    """A shared row lock lasts until commit: acknowledged disable drains admitted writes."""

    def __init__(self, session: AsyncSession, lock_timeout_seconds: int) -> None:
        if type(lock_timeout_seconds) is not int or lock_timeout_seconds <= 0:
            raise ValueError("Write control requires a configured positive deadline")
        self.session, self.lock_timeout_seconds = session, lock_timeout_seconds

    async def _row(self, *, shared: bool = False, exclusive: bool = False) -> WriteControlModel:
        try:
            async with asyncio.timeout(self.lock_timeout_seconds):
                await self.session.execute(
                    text("SELECT set_config('lock_timeout', :timeout, true)"),
                    {"timeout": f"{self.lock_timeout_seconds * 1000}ms"},
                )
                statement = (
                    select(WriteControlModel)
                    .where(WriteControlModel.control_id == "META_WRITES")
                    .execution_options(populate_existing=True)
                )
                if shared or exclusive:
                    statement = statement.with_for_update(read=shared)
                row = await self.session.scalar(statement)
        except SQLAlchemyError, TimeoutError:
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
        if row is None:
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)
        return row

    async def _record_admission(self, context: WriteAuditContext | None, *, disabled: bool) -> None:
        # A separate short audit transaction survives rollback/death of the financial
        # transaction. It references UUIDs without object FKs, so it cannot wait for
        # the caller's uncommitted draft/execution row. Admission is not proof of success.
        request = self.session.info.get("audit_request")
        if not request:
            from marketing_ai.core.logging import request_id_context

            request = request_id_context.get()
        actor = context.actor_id if context else None
        if actor is None and self.session.info.get("audit_actor"):
            actor = UUID(self.session.info["audit_actor"])
        seller = context.seller_id if context else None
        if seller is None and self.session.info.get("audit_seller"):
            seller = UUID(self.session.info["audit_seller"])
        if self.session.bind is None:
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)
        factory = async_sessionmaker(self.session.bind, expire_on_commit=False, autoflush=False)
        async with asyncio.timeout(self.lock_timeout_seconds):
            async with factory() as audit_session:
                await AuditRepository(audit_session).append(
                    AuditEvent(
                        uuid4(),
                        actor,
                        seller,
                        (context.action if context else "META_WRITE")
                        + ("_BLOCKED" if disabled else "_ADMITTED"),
                        "campaign_drafts" if context and context.object_id else "write_controls",
                        context.object_id if context else None,
                        {},
                        {"disabled": disabled},
                        UUID(request) if request else None,
                        context.approval_id if context else None,
                        context.execution_id if context else None,
                        AuditSource.HUMAN
                        if actor and self.session.info.get("audit_source") == "HUMAN"
                        else AuditSource.SYSTEM,
                        datetime.now(UTC),
                    )
                )
                await audit_session.commit()

    async def assert_allowed(self, *, context: WriteAuditContext | None = None) -> None:
        started, outcome = perf_counter(), "unavailable"
        try:
            row = await self._row(shared=True)
            try:
                await self._record_admission(context, disabled=row.disabled)
            except SQLAlchemyError, TimeoutError:
                raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
            outcome = "disabled" if row.disabled else "allowed"
            if row.disabled:
                raise ApplicationError(ErrorCode.META_WRITES_DISABLED)
        finally:
            CONTROL_CHECKS.labels(outcome).inc()
            CONTROL_DURATION.labels(outcome).observe(perf_counter() - started)
            logger.info("meta_write_control_checked")

    async def get(self) -> ControlState:
        row = await self._row()
        return ControlState(row.disabled, row.version, row.updated_at)

    async def set(
        self,
        *,
        disabled: bool,
        expected_version: int,
        actor_id: UUID,
        request_id: UUID | None,
        now: datetime,
    ) -> ControlState:
        row = await self._row(exclusive=True)
        if row.version != expected_version:
            if row.version == expected_version + 1 and row.disabled == disabled:
                return ControlState(row.disabled, row.version, row.updated_at)
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        if row.disabled == disabled:
            return ControlState(row.disabled, row.version, row.updated_at)
        before = SafeState(disabled=row.disabled, version=row.version)
        row.disabled, row.version, row.updated_at = disabled, row.version + 1, now
        await AuditService(AuditRepository(self.session)).record(
            action="META_WRITES_DISABLED" if disabled else "META_WRITES_ENABLED",
            object_type="write_controls",
            object_id=UUID(int=0),
            actor_id=actor_id,
            seller_id=None,
            before=before,
            after=SafeState(disabled=disabled, version=row.version),
            request_id=request_id,
            now=now,
        )
        await self.session.flush()
        logger.info("meta_write_control_changed")
        return ControlState(row.disabled, row.version, row.updated_at)
