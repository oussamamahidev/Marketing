"""PostgreSQL idempotency records bound to one seller and execution."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.domain.advertising.entities import IdempotencyRecord
from marketing_ai.domain.advertising.value_objects import PayloadHash
from marketing_ai.infrastructure.database.models.idempotency import IdempotencyRecordModel


def _entity(model: IdempotencyRecordModel) -> IdempotencyRecord:
    return IdempotencyRecord(
        seller_id=model.seller_id,
        key=model.key,
        payload_hash=PayloadHash(model.payload_hash),
        execution_id=model.execution_id,
        created_at=model.created_at,
        expires_at=model.expires_at,
    )


class IdempotencyRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, *, seller_id: UUID, key: str) -> IdempotencyRecord | None:
        model = await self._session.scalar(
            select(IdempotencyRecordModel).where(
                IdempotencyRecordModel.seller_id == seller_id,
                IdempotencyRecordModel.key == key,
            )
        )
        return None if model is None else _entity(model)

    async def create(self, record: IdempotencyRecord) -> IdempotencyRecord:
        if record.execution_id is None:
            raise ValueError("P12 idempotency records require an execution")
        model = IdempotencyRecordModel(
            seller_id=record.seller_id,
            key=record.key,
            payload_hash=record.payload_hash.digest,
            execution_id=record.execution_id,
            created_at=record.created_at,
            expires_at=record.expires_at,
        )
        try:
            async with self._session.begin_nested():
                self._session.add(model)
                await self._session.flush()
        except IntegrityError:
            existing = await self.get(seller_id=record.seller_id, key=record.key)
            if existing is None:
                raise
            return existing
        return _entity(model)

    async def delete_if_expired(self, *, seller_id: UUID, key: str, now: datetime) -> bool:
        result = await self._session.execute(
            delete(IdempotencyRecordModel).where(
                IdempotencyRecordModel.seller_id == seller_id,
                IdempotencyRecordModel.key == key,
                IdempotencyRecordModel.expires_at <= now,
            )
        )
        return bool(getattr(result, "rowcount", 0))
