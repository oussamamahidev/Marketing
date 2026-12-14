"""Seller-owned notification feed, bounded pagination and idempotent acknowledgement."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Protocol
from uuid import UUID

from marketing_ai.core.errors import ApplicationError, ErrorCode


class NotificationKind(StrEnum):
    CONNECTION_EXPIRED = "CONNECTION_EXPIRED"
    PUBLICATION_SUCCEEDED = "PUBLICATION_SUCCEEDED"
    PUBLICATION_FAILED = "PUBLICATION_FAILED"
    STOCK_RISK = "STOCK_RISK"
    RECOMMENDATION_AVAILABLE = "RECOMMENDATION_AVAILABLE"
    ADMIN_DISABLED_WRITES = "ADMIN_DISABLED_WRITES"


@dataclass(frozen=True)
class Notification:
    notification_id: UUID
    kind: NotificationKind
    object_id: UUID | None
    created_at: datetime
    read_at: datetime | None


@dataclass(frozen=True)
class NotificationPage:
    items: tuple[Notification, ...]
    next_cursor: UUID | None


class NotificationStore(Protocol):
    async def refresh(self, *, seller_id: UUID, now: datetime, limit: int) -> None: ...
    async def list(
        self,
        *,
        seller_id: UUID,
        cursor: UUID | None,
        limit: int,
        unread_only: bool,
    ) -> tuple[Notification, ...]: ...
    async def acknowledge(
        self,
        *,
        seller_id: UUID,
        notification_id: UUID,
        now: datetime,
    ) -> Notification | None: ...


class Notifications:
    def __init__(
        self, store: NotificationStore, default_page_size: int, max_page_size: int
    ) -> None:
        self.store, self.default_page_size, self.max_page_size = (
            store,
            default_page_size,
            max_page_size,
        )

    async def list(
        self,
        *,
        seller_id: UUID,
        cursor: UUID | None,
        limit: int | None,
        unread_only: bool,
        now: datetime,
    ) -> NotificationPage:
        size = self.default_page_size if limit is None else limit
        if type(size) is not int or not 1 <= size <= self.max_page_size:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        await self.store.refresh(seller_id=seller_id, now=now, limit=self.max_page_size)
        rows = await self.store.list(
            seller_id=seller_id,
            cursor=cursor,
            limit=size + 1,
            unread_only=unread_only,
        )
        return NotificationPage(
            rows[:size], rows[size - 1].notification_id if len(rows) > size else None
        )

    async def acknowledge(
        self, *, seller_id: UUID, notification_id: UUID, now: datetime
    ) -> Notification:
        row = await self.store.acknowledge(
            seller_id=seller_id, notification_id=notification_id, now=now
        )
        if row is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        return row
