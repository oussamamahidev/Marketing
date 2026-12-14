"""Append-only audit records and singleton SQL write control; migration enforces immutability."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, CheckConstraint, DateTime, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from marketing_ai.infrastructure.database.base import Base


class AuditEventModel(Base):
    __tablename__ = "audit_events"
    __table_args__ = (
        CheckConstraint("source IN ('AI', 'HUMAN', 'SYSTEM')", name="audit_source"),
        Index("ix_audit_seller_time", "seller_id", "occurred_at", "event_id"),
        Index("ix_audit_object", "object_type", "object_id", "occurred_at"),
    )
    event_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    actor_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    seller_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    action: Mapped[str] = mapped_column(String(96), nullable=False)
    object_type: Mapped[str] = mapped_column(String(64), nullable=False)
    object_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    before: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    after: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    request_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    approval_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    execution_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    source: Mapped[str] = mapped_column(String(16), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class WriteControlModel(Base):
    __tablename__ = "write_controls"
    __table_args__ = (
        CheckConstraint("control_id = 'META_WRITES'", name="control_singleton"),
        CheckConstraint("version > 0", name="control_version"),
    )
    control_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    disabled: Mapped[bool] = mapped_column(Boolean, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
