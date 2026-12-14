"""Persist seller-owned advisory diagnoses and durable bounded AI-run reservations."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0009_recommendations"
down_revision = "0008_analytics_snapshots"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "campaign_recommendations",
        sa.Column("run_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("seller_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("campaign_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("actor_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("idempotency_key", sa.String(255), nullable=False),
        sa.Column("request_digest", sa.String(64), nullable=False),
        sa.Column("evidence_digest", sa.String(64), nullable=False),
        sa.Column("evidence_snapshot", postgresql.JSONB(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        *(
            sa.Column(name, sa.BigInteger(), nullable=False)
            for name in ("reserved_cost_centimes", "cost_centimes", "input_tokens", "output_tokens")
        ),
        sa.Column("cost_is_uncertain", sa.Boolean(), nullable=False),
        sa.Column("prompt_version", sa.String(64), nullable=False),
        sa.Column("model_versions", postgresql.JSONB(), nullable=False),
        sa.Column("diagnosis", postgresql.JSONB(none_as_null=True)),
        sa.Column("failure_code", sa.String(64)),
        sa.ForeignKeyConstraint(
            ["seller_id", "campaign_id"], ["campaign_drafts.seller_id", "campaign_drafts.draft_id"]
        ),
        sa.UniqueConstraint("seller_id", "idempotency_key", name="seller_analysis_idempotency"),
        sa.CheckConstraint("length(idempotency_key) > 0", name="analysis_key_present"),
        sa.CheckConstraint(
            "status IN ('RUNNING', 'COMPLETED', 'INSUFFICIENT_DATA', 'FAILED')",
            name="analysis_status",
        ),
        sa.CheckConstraint(
            "reserved_cost_centimes >= 0 AND cost_centimes >= 0 AND input_tokens >= 0 AND output_tokens >= 0",
            name="analysis_usage_nonnegative",
        ),
        sa.CheckConstraint(
            "((status IN ('COMPLETED', 'INSUFFICIENT_DATA') AND diagnosis IS NOT NULL AND failure_code IS NULL) OR (status IN ('RUNNING', 'FAILED') AND diagnosis IS NULL))",
            name="analysis_result_state",
        ),
    )
    op.create_index(
        "ix_analysis_seller_campaign_run",
        "campaign_recommendations",
        ["seller_id", "campaign_id", "run_id"],
    )
    op.create_index(
        "ix_analysis_seller_requested", "campaign_recommendations", ["seller_id", "requested_at"]
    )


def downgrade() -> None:
    op.drop_table("campaign_recommendations")
