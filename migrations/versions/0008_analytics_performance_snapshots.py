"""Extend existing performance evidence and add normalized commerce cohorts."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0008_analytics_snapshots"
down_revision = "0007_performance_snapshots"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "campaign_performance_snapshots", sa.Column("purchase_value_centimes", sa.BigInteger())
    )
    op.add_column("campaign_performance_snapshots", sa.Column("purchases", sa.BigInteger()))
    op.add_column("campaign_performance_snapshots", sa.Column("reporting_timezone", sa.String(64)))
    op.create_check_constraint(
        "performance_meta_values_nonnegative",
        "campaign_performance_snapshots",
        "purchase_value_centimes >= 0 AND purchases >= 0",
    )
    op.create_index(
        "ix_performance_seller_campaign_reporting",
        "campaign_performance_snapshots",
        ["seller_id", "campaign_id", "date_start", "observed_at"],
    )
    counts = (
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
    op.create_table(
        "campaign_commerce_snapshots",
        sa.Column("snapshot_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("seller_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("campaign_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("external_campaign_id", sa.String(255), nullable=False),
        sa.Column("cohort_date", sa.Date(), nullable=False),
        sa.Column("time_bucket", sa.DateTime(timezone=True), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("attribution_rule_version", sa.String(128)),
        sa.Column("attribution_window_days", sa.Integer(), nullable=False),
        sa.Column("source_version", sa.String(128), nullable=False),
        sa.Column("configuration_version", sa.String(64), nullable=False),
        sa.Column("delivery_cost_per_order_centimes", sa.BigInteger(), nullable=False),
        *(sa.Column(name, sa.BigInteger()) for name in counts),
        sa.Column("complete", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["seller_id", "campaign_id"], ["campaign_drafts.seller_id", "campaign_drafts.draft_id"]
        ),
        sa.UniqueConstraint(
            "seller_id",
            "campaign_id",
            "cohort_date",
            "time_bucket",
            name="seller_campaign_cohort_bucket",
        ),
        sa.CheckConstraint(
            "attribution_window_days > 0 AND delivery_cost_per_order_centimes >= 0",
            name="commerce_policy_values",
        ),
        sa.CheckConstraint(
            " AND ".join(f"{name} >= 0" for name in counts), name="commerce_values_nonnegative"
        ),
    )
    op.create_index(
        "ix_commerce_seller_campaign_cohort",
        "campaign_commerce_snapshots",
        ["seller_id", "campaign_id", "cohort_date", "observed_at"],
    )
    op.create_index("ix_commerce_time_bucket", "campaign_commerce_snapshots", ["time_bucket"])


def downgrade() -> None:
    op.drop_table("campaign_commerce_snapshots")
    op.drop_index(
        "ix_performance_seller_campaign_reporting", table_name="campaign_performance_snapshots"
    )
    op.drop_constraint(
        "performance_meta_values_nonnegative", "campaign_performance_snapshots", type_="check"
    )
    op.drop_column("campaign_performance_snapshots", "reporting_timezone")
    op.drop_column("campaign_performance_snapshots", "purchases")
    op.drop_column("campaign_performance_snapshots", "purchase_value_centimes")
