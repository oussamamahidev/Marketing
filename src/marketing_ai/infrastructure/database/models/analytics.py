"""Normalized commerce cohorts with provenance and captured financial assumptions.

Owns durable seller/campaign/cohort/observation identity, not order PII or metric
calculation. SQLAlchemy only; analytics repository/Alembic register this model.
Tested on real PostgreSQL by integration/analytics/test_snapshot_repository.py.
"""

from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from marketing_ai.infrastructure.database.base import Base


class CampaignCommerceSnapshotModel(Base):
    __tablename__ = "campaign_commerce_snapshots"
    __table_args__ = (
        ForeignKeyConstraint(
            ["seller_id", "campaign_id"], ["campaign_drafts.seller_id", "campaign_drafts.draft_id"]
        ),
        UniqueConstraint(
            "seller_id",
            "campaign_id",
            "cohort_date",
            "time_bucket",
            name="seller_campaign_cohort_bucket",
        ),
        CheckConstraint(
            "attribution_window_days > 0 AND delivery_cost_per_order_centimes >= 0",
            name="commerce_policy_values",
        ),
        CheckConstraint(
            " AND ".join(
                f"{name} >= 0"
                for name in (
                    "placed",
                    "confirmed",
                    "shipped",
                    "delivered",
                    "cancelled",
                    "returned",
                    "pending",
                    "confirmation_eligible",
                    "delivery_attempted",
                    "delivered_revenue_centimes",
                    "returned_revenue_centimes",
                    "cogs_centimes",
                )
            ),
            name="commerce_values_nonnegative",
        ),
        Index(
            "ix_commerce_seller_campaign_cohort",
            "seller_id",
            "campaign_id",
            "cohort_date",
            "observed_at",
        ),
        Index("ix_commerce_time_bucket", "time_bucket"),
    )
    snapshot_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid4
    )
    seller_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    campaign_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    external_campaign_id: Mapped[str] = mapped_column(String(255), nullable=False)
    cohort_date: Mapped[date] = mapped_column(Date, nullable=False)
    time_bucket: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    attribution_rule_version: Mapped[str | None] = mapped_column(String(128))
    attribution_window_days: Mapped[int] = mapped_column(Integer, nullable=False)
    source_version: Mapped[str] = mapped_column(String(128), nullable=False)
    configuration_version: Mapped[str] = mapped_column(String(64), nullable=False)
    delivery_cost_per_order_centimes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    placed: Mapped[int | None] = mapped_column(BigInteger)
    confirmed: Mapped[int | None] = mapped_column(BigInteger)
    shipped: Mapped[int | None] = mapped_column(BigInteger)
    delivered: Mapped[int | None] = mapped_column(BigInteger)
    cancelled: Mapped[int | None] = mapped_column(BigInteger)
    returned: Mapped[int | None] = mapped_column(BigInteger)
    pending: Mapped[int | None] = mapped_column(BigInteger)
    confirmation_eligible: Mapped[int | None] = mapped_column(BigInteger)
    delivery_attempted: Mapped[int | None] = mapped_column(BigInteger)
    delivered_revenue_centimes: Mapped[int | None] = mapped_column(BigInteger)
    returned_revenue_centimes: Mapped[int | None] = mapped_column(BigInteger)
    cogs_centimes: Mapped[int | None] = mapped_column(BigInteger)
    complete: Mapped[bool] = mapped_column(Boolean, nullable=False)
