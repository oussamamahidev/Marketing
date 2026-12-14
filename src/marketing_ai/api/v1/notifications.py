"""Thin seller dashboard feed endpoints; text is a controlled presentation mapping."""

from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.api.dependencies import (
    get_seller_context,
    get_session,
    get_settings,
    require_permission,
)
from marketing_ai.application.notifications.service import (
    Notification,
    NotificationKind,
    Notifications,
)
from marketing_ai.core.config import Settings
from marketing_ai.domain.identity.permissions import Permission
from marketing_ai.domain.identity.principal import SellerContext
from marketing_ai.infrastructure.database.repositories.notifications import NotificationRepository

router = APIRouter(prefix="/api/v1/notifications", tags=["notifications"])
MESSAGES = {
    NotificationKind.CONNECTION_EXPIRED: "Your Meta connection expired. Reconnect before managing ads.",
    NotificationKind.PUBLICATION_SUCCEEDED: "Campaign publication completed. Review the paused campaign before activating it.",
    NotificationKind.PUBLICATION_FAILED: "Campaign publication needs attention. Review its execution status before retrying.",
    NotificationKind.STOCK_RISK: "Measured stock is low. Review inventory and the recommendation before changing advertising.",
    NotificationKind.RECOMMENDATION_AVAILABLE: "A campaign recommendation is available for review.",
    NotificationKind.ADMIN_DISABLED_WRITES: "A platform administrator has temporarily disabled Meta writes. Reads remain available.",
}


class NotificationOut(BaseModel):
    notification_id: UUID
    kind: NotificationKind
    object_id: UUID | None
    created_at: datetime
    read_at: datetime | None
    message: str


class NotificationListOut(BaseModel):
    items: tuple[NotificationOut, ...]
    next_cursor: UUID | None


def output(row: Notification) -> NotificationOut:
    return NotificationOut(**vars(row), message=MESSAGES[row.kind])


async def get_notifications(
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Notifications:
    return Notifications(
        NotificationRepository(session), settings.DEFAULT_PAGE_SIZE, settings.MAX_PAGE_SIZE
    )


@router.get("", response_model=NotificationListOut)
async def list_notifications(
    context: Annotated[SellerContext, Depends(get_seller_context)],
    _: Annotated[object, Depends(require_permission(Permission.ADS_READ))],
    service: Annotated[Notifications, Depends(get_notifications)],
    session: Annotated[AsyncSession, Depends(get_session)],
    cursor: UUID | None = None,
    limit: int | None = None,
    unread_only: bool = False,
) -> NotificationListOut:
    page = await service.list(
        seller_id=context.seller_id,
        cursor=cursor,
        limit=limit,
        unread_only=unread_only,
        now=datetime.now(UTC),
    )
    await session.commit()
    return NotificationListOut(
        items=tuple(output(row) for row in page.items), next_cursor=page.next_cursor
    )


@router.post("/{notification_id}/read", response_model=NotificationOut)
async def read_notification(
    notification_id: UUID,
    context: Annotated[SellerContext, Depends(get_seller_context)],
    _: Annotated[object, Depends(require_permission(Permission.ADS_READ))],
    service: Annotated[Notifications, Depends(get_notifications)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> NotificationOut:
    row = await service.acknowledge(
        seller_id=context.seller_id, notification_id=notification_id, now=datetime.now(UTC)
    )
    await session.commit()
    return output(row)
