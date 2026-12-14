"""Deduplicated seller notification metadata; no raw provider/AI text is stored here."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, Index, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from marketing_ai.infrastructure.database.base import Base


class NotificationModel(Base):
    __tablename__ = "seller_notifications"
    __table_args__ = (
        UniqueConstraint("seller_id", "dedupe_key", name="seller_notification_dedupe"),
        CheckConstraint(
            "kind IN ('CONNECTION_EXPIRED', 'PUBLICATION_SUCCEEDED', 'PUBLICATION_FAILED', 'STOCK_RISK', 'RECOMMENDATION_AVAILABLE', 'ADMIN_DISABLED_WRITES')",
            name="notification_kind",
        ),
        Index("ix_notifications_seller_created", "seller_id", "created_at", "notification_id"),
        Index("ix_notifications_seller_unread", "seller_id", "read_at", "created_at"),
    )
    notification_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    seller_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    dedupe_key: Mapped[str] = mapped_column(String(255), nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    object_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
