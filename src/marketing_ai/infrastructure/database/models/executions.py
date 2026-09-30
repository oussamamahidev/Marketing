"""Seller-scoped campaign publication attempts and their safe external progress."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from marketing_ai.infrastructure.database.base import Base


class CampaignExecutionModel(Base):
    __tablename__ = "campaign_executions"
    __table_args__ = (
        CheckConstraint("length(idempotency_key) > 0", name="execution_idempotency_key_present"),
        UniqueConstraint("seller_id", "execution_id", name="seller_execution_identity"),
    )

    execution_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid4
    )
    seller_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), index=True, nullable=False)
    draft_id: Mapped[UUID] = mapped_column(
        ForeignKey("campaign_drafts.draft_id"), nullable=False, index=True
    )
    approval_id: Mapped[UUID] = mapped_column(ForeignKey("approvals.approval_id"), nullable=False)
    requested_by: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(255), nullable=False)
    payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    external_campaign_id: Mapped[str | None] = mapped_column(String(255))
    external_ad_set_id: Mapped[str | None] = mapped_column(String(255))
    external_creative_id: Mapped[str | None] = mapped_column(String(255))
    external_ad_id: Mapped[str | None] = mapped_column(String(255))
    external_status: Mapped[str | None] = mapped_column(String(32))
    failure_code: Mapped[str | None] = mapped_column(String(64))
