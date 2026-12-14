"""Authoritative advisory diagnosis and AI-run/usage ledger, never campaign actions.

Owns relational identity, unique replay and durable reservations. Repository and
Alembic use it; real PostgreSQL tests verify tenant keys and state transitions.
"""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from marketing_ai.infrastructure.database.base import Base


class CampaignRecommendationModel(Base):
    __tablename__ = "campaign_recommendations"
    __table_args__ = (
        ForeignKeyConstraint(
            ["seller_id", "campaign_id"], ["campaign_drafts.seller_id", "campaign_drafts.draft_id"]
        ),
        UniqueConstraint("seller_id", "idempotency_key", name="seller_analysis_idempotency"),
        CheckConstraint("length(idempotency_key) > 0", name="analysis_key_present"),
        CheckConstraint(
            "status IN ('RUNNING', 'COMPLETED', 'INSUFFICIENT_DATA', 'FAILED')",
            name="analysis_status",
        ),
        CheckConstraint(
            "reserved_cost_centimes >= 0 AND cost_centimes >= 0 AND input_tokens >= 0 AND output_tokens >= 0",
            name="analysis_usage_nonnegative",
        ),
        CheckConstraint(
            "((status IN ('COMPLETED', 'INSUFFICIENT_DATA') AND diagnosis IS NOT NULL AND failure_code IS NULL) OR (status IN ('RUNNING', 'FAILED') AND diagnosis IS NULL))",
            name="analysis_result_state",
        ),
        Index("ix_analysis_seller_campaign_run", "seller_id", "campaign_id", "run_id"),
        Index("ix_analysis_seller_requested", "seller_id", "requested_at"),
    )
    run_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    seller_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    campaign_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    actor_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(255), nullable=False)
    request_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    evidence_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    evidence_snapshot: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reserved_cost_centimes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    cost_centimes: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    cost_is_uncertain: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    input_tokens: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    output_tokens: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    prompt_version: Mapped[str] = mapped_column(String(64), nullable=False)
    model_versions: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    diagnosis: Mapped[dict[str, object] | None] = mapped_column(JSONB(none_as_null=True))
    failure_code: Mapped[str | None] = mapped_column(String(64))
