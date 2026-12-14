"""Create bounded seller-owned assistant history and durable replay receipts."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0010_assistant_threads"
down_revision = "0009_recommendations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "assistant_threads",
        sa.Column("thread_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("seller_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("seller_id", "thread_id", name="seller_assistant_thread"),
        sa.CheckConstraint("expires_at > created_at", name="assistant_thread_lifetime"),
    )
    op.create_index(
        "ix_assistant_threads_seller_created", "assistant_threads", ["seller_id", "created_at"]
    )
    op.create_index("ix_assistant_threads_expiry", "assistant_threads", ["expires_at", "thread_id"])
    op.create_table(
        "assistant_operations",
        sa.Column("operation_id", postgresql.UUID(as_uuid=True), primary_key=True),
        *(
            sa.Column(name, postgresql.UUID(as_uuid=True), nullable=False)
            for name in ("seller_id", "thread_id", "actor_id")
        ),
        sa.Column("idempotency_key", sa.String(255), nullable=False),
        sa.Column("request_digest", sa.String(64), nullable=False),
        sa.Column("intent", sa.String(32), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("input_units", sa.BigInteger(), nullable=False),
        sa.Column("cost_centimes", sa.BigInteger(), nullable=False),
        sa.Column("result", postgresql.JSONB(none_as_null=True)),
        sa.Column("failure_code", sa.String(64)),
        sa.ForeignKeyConstraint(
            ["seller_id", "thread_id"],
            ["assistant_threads.seller_id", "assistant_threads.thread_id"],
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("seller_id", "idempotency_key", name="seller_assistant_key"),
        sa.UniqueConstraint(
            "seller_id", "thread_id", "operation_id", name="seller_thread_operation"
        ),
        sa.CheckConstraint("length(idempotency_key) > 0", name="assistant_key_present"),
        sa.CheckConstraint(
            "intent IN ('explain_campaign', 'start_proposal', 'inspect_metrics', 'list_recommendations')",
            name="assistant_intent",
        ),
        sa.CheckConstraint("input_units > 0 AND cost_centimes >= 0", name="assistant_usage"),
        sa.CheckConstraint(
            "(status = 'RUNNING' AND result IS NULL AND failure_code IS NULL) OR (status = 'COMPLETED' AND result IS NOT NULL AND failure_code IS NULL) OR (status = 'FAILED' AND result IS NULL AND failure_code IS NOT NULL)",
            name="assistant_result_state",
        ),
    )
    op.create_index(
        "ix_assistant_operations_seller_requested",
        "assistant_operations",
        ["seller_id", "requested_at"],
    )
    op.create_table(
        "assistant_messages",
        sa.Column("message_id", postgresql.UUID(as_uuid=True), primary_key=True),
        *(
            sa.Column(name, postgresql.UUID(as_uuid=True), nullable=False)
            for name in ("seller_id", "thread_id", "operation_id")
        ),
        sa.Column("role", sa.String(16), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["seller_id", "thread_id", "operation_id"],
            [
                "assistant_operations.seller_id",
                "assistant_operations.thread_id",
                "assistant_operations.operation_id",
            ],
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("operation_id", "role", name="assistant_operation_role"),
        sa.CheckConstraint("role IN ('user', 'assistant')", name="assistant_message_role"),
    )
    op.create_index(
        "ix_assistant_messages_owned_time",
        "assistant_messages",
        ["seller_id", "thread_id", "created_at", "message_id"],
    )


def downgrade() -> None:
    op.drop_table("assistant_messages")
    op.drop_table("assistant_operations")
    op.drop_table("assistant_threads")
