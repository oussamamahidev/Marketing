"""Authoritative seller-owned assistant history and idempotent operation receipts.

Owns SQL constraints, never tools or permissions. Alembic/repository load these
models; disposable PostgreSQL checks cover composite tenant keys and retention.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from marketing_ai.infrastructure.database.base import Base


class AssistantThreadModel(Base):
    __tablename__ = "assistant_threads"
    __table_args__ = (
        UniqueConstraint("seller_id", "thread_id", name="seller_assistant_thread"),
        Index("ix_assistant_threads_seller_created", "seller_id", "created_at"),
        Index("ix_assistant_threads_expiry", "expires_at", "thread_id"),
        CheckConstraint("expires_at > created_at", name="assistant_thread_lifetime"),
    )
    thread_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    seller_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AssistantOperationModel(Base):
    __tablename__ = "assistant_operations"
    __table_args__ = (
        ForeignKeyConstraint(
            ["seller_id", "thread_id"],
            ["assistant_threads.seller_id", "assistant_threads.thread_id"],
            ondelete="CASCADE",
        ),
        UniqueConstraint("seller_id", "idempotency_key", name="seller_assistant_key"),
        UniqueConstraint("seller_id", "thread_id", "operation_id", name="seller_thread_operation"),
        CheckConstraint("length(idempotency_key) > 0", name="assistant_key_present"),
        CheckConstraint(
            "intent IN ('explain_campaign', 'start_proposal', 'inspect_metrics', 'list_recommendations')",
            name="assistant_intent",
        ),
        CheckConstraint("input_units > 0 AND cost_centimes >= 0", name="assistant_usage"),
        CheckConstraint(
            "(status = 'RUNNING' AND result IS NULL AND failure_code IS NULL) OR (status = 'COMPLETED' AND result IS NOT NULL AND failure_code IS NULL) OR (status = 'FAILED' AND result IS NULL AND failure_code IS NOT NULL)",
            name="assistant_result_state",
        ),
        Index("ix_assistant_operations_seller_requested", "seller_id", "requested_at"),
    )
    operation_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    seller_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    thread_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    actor_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(255), nullable=False)
    request_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    intent: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    input_units: Mapped[int] = mapped_column(BigInteger, nullable=False)
    cost_centimes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    result: Mapped[dict[str, object] | None] = mapped_column(JSONB(none_as_null=True))
    failure_code: Mapped[str | None] = mapped_column(String(64))


class AssistantMessageModel(Base):
    __tablename__ = "assistant_messages"
    __table_args__ = (
        ForeignKeyConstraint(
            ["seller_id", "thread_id", "operation_id"],
            [
                "assistant_operations.seller_id",
                "assistant_operations.thread_id",
                "assistant_operations.operation_id",
            ],
            ondelete="CASCADE",
        ),
        UniqueConstraint("operation_id", "role", name="assistant_operation_role"),
        CheckConstraint("role IN ('user', 'assistant')", name="assistant_message_role"),
        Index(
            "ix_assistant_messages_owned_time", "seller_id", "thread_id", "created_at", "message_id"
        ),
    )
    message_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    seller_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    thread_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    operation_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
