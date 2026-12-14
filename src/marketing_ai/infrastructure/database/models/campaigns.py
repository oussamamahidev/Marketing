"""Seller-owned campaign draft persistence; no approval or Meta execution state."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import JSON, CheckConstraint, DateTime, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from marketing_ai.infrastructure.database.base import Base


class CampaignDraftModel(Base):
    __tablename__ = "campaign_drafts"
    __table_args__ = (
        CheckConstraint("budget_centimes > 0", name="campaign_draft_budget_positive"),
        CheckConstraint("version > 0", name="campaign_draft_version_positive"),
        UniqueConstraint("seller_id", "idempotency_key", name="seller_draft_idempotency"),
        UniqueConstraint("seller_id", "draft_id", name="seller_draft_identity"),
    )
    draft_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    seller_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), index=True, nullable=False)
    product_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    creative_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    ad_account_id: Mapped[str] = mapped_column(String(255), nullable=False)
    goal: Mapped[str] = mapped_column(String(32), nullable=False)
    budget_centimes: Mapped[int] = mapped_column(Integer, nullable=False)
    instructions: Mapped[str] = mapped_column(String(1000), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="DRAFT")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    payload_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ai_proposal: Mapped[dict[str, object] | None] = mapped_column(JSON)
    ai_prompt_version: Mapped[str | None] = mapped_column(String(64))
    ai_model_version: Mapped[str | None] = mapped_column(String())
    ai_input_tokens: Mapped[int | None] = mapped_column(Integer)
    ai_output_tokens: Mapped[int | None] = mapped_column(Integer)
    ai_estimated_cost_centimes: Mapped[int | None] = mapped_column(Integer)
    ai_generated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
