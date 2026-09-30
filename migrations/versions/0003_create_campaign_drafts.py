"""Create seller-scoped manually authored campaign proposals."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0003_create_campaign_drafts"
down_revision = "0002_create_meta_connections"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "campaign_drafts",
        sa.Column("draft_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("seller_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("creative_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("ad_account_id", sa.String(255), nullable=False),
        sa.Column("goal", sa.String(32), nullable=False),
        sa.Column("budget_centimes", sa.Integer(), nullable=False),
        sa.Column("instructions", sa.String(1000), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("payload_digest", sa.String(64), nullable=False),
        sa.Column("idempotency_key", sa.String(255)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("budget_centimes > 0", name="campaign_draft_budget_positive"),
        sa.CheckConstraint("version > 0", name="campaign_draft_version_positive"),
        sa.UniqueConstraint("seller_id", "idempotency_key", name="seller_draft_idempotency"),
    )
    op.create_index("ix_campaign_drafts_seller_id", "campaign_drafts", ["seller_id"])


def downgrade() -> None:
    op.drop_table("campaign_drafts")
