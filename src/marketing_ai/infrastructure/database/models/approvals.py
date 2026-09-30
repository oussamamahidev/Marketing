"""Seller-scoped exact-payload human approval persistence."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from marketing_ai.infrastructure.database.base import Base


class ApprovalModel(Base):
    __tablename__ = "approvals"
    __table_args__ = (
        CheckConstraint("proposal_version > 0", name="approval_proposal_version_positive"),
        UniqueConstraint(
            "seller_id",
            "draft_id",
            "proposal_version",
            "payload_hash",
            name="approval_exact_payload",
        ),
    )
    approval_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid4
    )
    seller_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), index=True, nullable=False)
    draft_id: Mapped[UUID] = mapped_column(
        ForeignKey("campaign_drafts.draft_id"), nullable=False, index=True
    )
    requested_by: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    proposal_version: Mapped[int] = mapped_column(nullable=False)
    payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    decided_by: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
