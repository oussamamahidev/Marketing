"""Create seller-scoped exact-payload human approvals."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0005_create_approvals"
down_revision = "0004_add_ai_proposal_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "approvals",
        sa.Column("approval_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("seller_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("draft_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("requested_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("proposal_version", sa.Integer(), nullable=False),
        sa.Column("payload_hash", sa.String(64), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("decided_by", postgresql.UUID(as_uuid=True)),
        sa.Column("decided_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("proposal_version > 0", name="approval_proposal_version_positive"),
        sa.ForeignKeyConstraint(["draft_id"], ["campaign_drafts.draft_id"]),
        sa.UniqueConstraint(
            "seller_id",
            "draft_id",
            "proposal_version",
            "payload_hash",
            name="approval_exact_payload",
        ),
    )
    op.create_index("ix_approvals_seller_id", "approvals", ["seller_id"])
    op.create_index("ix_approvals_draft_id", "approvals", ["draft_id"])


def downgrade() -> None:
    op.drop_table("approvals")
