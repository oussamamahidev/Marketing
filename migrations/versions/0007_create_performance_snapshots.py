"""Add authoritative observations with tenant identity and duplicate constraints."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0007_performance_snapshots"
down_revision = "0006_create_campaign_executions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_unique_constraint(
        "seller_draft_identity", "campaign_drafts", ["seller_id", "draft_id"]
    )
    op.create_table(
        "campaign_performance_snapshots",
        sa.Column("snapshot_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("seller_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("campaign_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("external_account_id", sa.String(255), nullable=False),
        sa.Column("external_campaign_id", sa.String(255), nullable=False),
        sa.Column("time_bucket", sa.DateTime(timezone=True), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("date_start", sa.Date(), nullable=False),
        sa.Column("date_end", sa.Date(), nullable=False),
        sa.Column("spend_centimes", sa.BigInteger(), nullable=False),
        sa.Column("impressions", sa.BigInteger(), nullable=False),
        sa.Column("clicks", sa.BigInteger(), nullable=False),
        sa.UniqueConstraint(
            "seller_id", "campaign_id", "time_bucket", name="seller_campaign_bucket"
        ),
        sa.ForeignKeyConstraint(
            ["seller_id", "campaign_id"], ["campaign_drafts.seller_id", "campaign_drafts.draft_id"]
        ),
        sa.CheckConstraint(
            "spend_centimes >= 0 AND impressions >= 0 AND clicks >= 0",
            name="performance_metrics_nonnegative",
        ),
        sa.CheckConstraint("date_end >= date_start", name="performance_date_order"),
    )
    op.create_index(
        "ix_campaign_performance_snapshots_seller_id",
        "campaign_performance_snapshots",
        ["seller_id"],
    )
    op.create_index(
        "ix_campaign_performance_snapshots_time_bucket",
        "campaign_performance_snapshots",
        ["time_bucket"],
    )


def downgrade() -> None:
    op.drop_table("campaign_performance_snapshots")
    op.drop_constraint("seller_draft_identity", "campaign_drafts", type_="unique")
