"""SQL-only notification creation/replay and owned bounded dashboard reads."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import select, text, tuple_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.application.notifications.service import Notification, NotificationKind
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.infrastructure.database.models.notifications import NotificationModel as Model


def notification(row: Model) -> Notification:
    return Notification(
        row.notification_id, NotificationKind(row.kind), row.object_id, row.created_at, row.read_at
    )


class NotificationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        *,
        seller_id: UUID,
        key: str,
        kind: NotificationKind,
        object_id: UUID | None,
        now: datetime,
    ) -> None:
        await self.session.execute(
            insert(Model)
            .values(
                notification_id=uuid4(),
                seller_id=seller_id,
                dedupe_key=key,
                kind=kind.value,
                object_id=object_id,
                created_at=now,
            )
            .on_conflict_do_nothing(constraint="seller_notification_dedupe")
        )

    async def refresh(self, *, seller_id: UUID, now: datetime, limit: int) -> None:
        # Time expiry does not perform a row update; discover a bounded set on dashboard access.
        await self.session.execute(
            text("""
            INSERT INTO seller_notifications (notification_id, seller_id, dedupe_key, kind, object_id, created_at)
            SELECT gen_random_uuid(), c.seller_id, 'expiry:' || c.connection_id || ':' || extract(epoch FROM c.expires_at)::text,
                   'CONNECTION_EXPIRED', c.connection_id, :now
            FROM meta_connections c
            WHERE c.seller_id = :seller AND c.status = 'CONNECTED' AND c.expires_at <= :now
              AND NOT EXISTS (SELECT 1 FROM seller_notifications n WHERE n.seller_id = c.seller_id
                AND n.dedupe_key = 'expiry:' || c.connection_id || ':' || extract(epoch FROM c.expires_at)::text)
            ORDER BY c.expires_at, c.connection_id LIMIT :limit
            ON CONFLICT (seller_id, dedupe_key) DO NOTHING
        """),
            {"seller": seller_id, "now": now, "limit": limit},
        )
        await self.session.execute(
            text("""
            INSERT INTO seller_notifications (notification_id, seller_id, dedupe_key, kind, object_id, created_at)
            SELECT gen_random_uuid(), :seller, 'admin-disabled:' || version,
                   'ADMIN_DISABLED_WRITES', NULL, :now FROM write_controls
            WHERE control_id = 'META_WRITES' AND disabled
            ON CONFLICT (seller_id, dedupe_key) DO NOTHING
        """),
            {"seller": seller_id, "now": now},
        )

    async def list(
        self, *, seller_id: UUID, cursor: UUID | None, limit: int, unread_only: bool
    ) -> tuple[Notification, ...]:
        statement = select(Model).where(Model.seller_id == seller_id)
        if cursor is not None:
            anchor = await self.session.scalar(
                select(Model).where(
                    Model.seller_id == seller_id,
                    Model.notification_id == cursor,
                )
            )
            if anchor is None:
                raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
            statement = statement.where(
                tuple_(Model.created_at, Model.notification_id)
                < (anchor.created_at, anchor.notification_id)
            )
        if unread_only:
            statement = statement.where(Model.read_at.is_(None))
        rows = (
            await self.session.scalars(
                statement.order_by(Model.created_at.desc(), Model.notification_id.desc()).limit(
                    limit
                )
            )
        ).all()
        return tuple(notification(row) for row in rows)

    async def acknowledge(
        self, *, seller_id: UUID, notification_id: UUID, now: datetime
    ) -> Notification | None:
        row = await self.session.scalar(
            select(Model)
            .where(
                Model.seller_id == seller_id,
                Model.notification_id == notification_id,
            )
            .with_for_update()
        )
        if row is None:
            return None
        if row.read_at is None:
            row.read_at = now
            await self.session.flush()
        return notification(row)
