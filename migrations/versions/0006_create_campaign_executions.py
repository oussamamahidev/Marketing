"""Create idempotent campaign publication execution records."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0006_create_campaign_executions"
down_revision = "0005_create_approvals"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "campaign_executions",
        sa.Column("execution_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("seller_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("draft_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("approval_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("requested_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("idempotency_key", sa.String(length=255), nullable=False),
        sa.Column("payload_hash", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("external_campaign_id", sa.String(length=255)),
        sa.Column("external_ad_set_id", sa.String(length=255)),
        sa.Column("external_creative_id", sa.String(length=255)),
        sa.Column("external_ad_id", sa.String(length=255)),
        sa.Column("external_status", sa.String(length=32)),
        sa.Column("failure_code", sa.String(length=64)),
        sa.CheckConstraint("length(idempotency_key) > 0", name="execution_idempotency_key_present"),
        sa.ForeignKeyConstraint(["draft_id"], ["campaign_drafts.draft_id"]),
        sa.ForeignKeyConstraint(["approval_id"], ["approvals.approval_id"]),
        sa.UniqueConstraint("seller_id", "execution_id", name="seller_execution_identity"),
    )
    op.create_index("ix_campaign_executions_seller_id", "campaign_executions", ["seller_id"])
    op.create_index("ix_campaign_executions_draft_id", "campaign_executions", ["draft_id"])
    op.create_index("ix_campaign_executions_status", "campaign_executions", ["status"])
    op.create_table(
        "idempotency_records",
        sa.Column("record_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("seller_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("key", sa.String(length=255), nullable=False),
        sa.Column("payload_hash", sa.String(length=64), nullable=False),
        sa.Column("execution_id", postgresql.UUID(as_uuid=True), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["execution_id"], ["campaign_executions.execution_id"]),
        sa.UniqueConstraint("seller_id", "key", name="seller_idempotency_key"),
    )
    op.create_index("ix_idempotency_records_seller_id", "idempotency_records", ["seller_id"])
    op.create_index("ix_idempotency_records_expires_at", "idempotency_records", ["expires_at"])


def downgrade() -> None:
    op.drop_table("idempotency_records")
    op.drop_table("campaign_executions")
