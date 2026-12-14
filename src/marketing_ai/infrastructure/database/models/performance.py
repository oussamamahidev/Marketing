"""Authoritative seller-scoped Meta observations, never Celery results.

Owned by the performance repository, registered by Alembic, verified on real PostgreSQL.
"""

from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from marketing_ai.infrastructure.database.base import Base


class CampaignPerformanceSnapshotModel(Base):
    __tablename__ = "campaign_performance_snapshots"
    __table_args__ = (
        UniqueConstraint("seller_id", "campaign_id", "time_bucket", name="seller_campaign_bucket"),
        ForeignKeyConstraint(
            ["seller_id", "campaign_id"], ["campaign_drafts.seller_id", "campaign_drafts.draft_id"]
        ),
        CheckConstraint(
            "spend_centimes >= 0 AND impressions >= 0 AND clicks >= 0",
            name="performance_metrics_nonnegative",
        ),
        CheckConstraint("date_end >= date_start", name="performance_date_order"),
        CheckConstraint(
            "purchase_value_centimes >= 0 AND purchases >= 0",
            name="performance_meta_values_nonnegative",
        ),
        Index(
            "ix_performance_seller_campaign_reporting",
            "seller_id",
            "campaign_id",
            "date_start",
            "observed_at",
        ),
    )
    snapshot_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid4
    )
    seller_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    campaign_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    external_account_id: Mapped[str] = mapped_column(String(255), nullable=False)
    external_campaign_id: Mapped[str] = mapped_column(String(255), nullable=False)
    time_bucket: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    date_start: Mapped[date] = mapped_column(Date, nullable=False)
    date_end: Mapped[date] = mapped_column(Date, nullable=False)
    spend_centimes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    impressions: Mapped[int] = mapped_column(BigInteger, nullable=False)
    clicks: Mapped[int] = mapped_column(BigInteger, nullable=False)
    purchase_value_centimes: Mapped[int | None] = mapped_column(BigInteger)
    purchases: Mapped[int | None] = mapped_column(BigInteger)
    reporting_timezone: Mapped[str | None] = mapped_column(String(64))
