"""Tenant-scoped PostgreSQL repository for immutable approval decisions."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.domain.advertising.entities import ApprovalRequest
from marketing_ai.domain.advertising.enums import ApprovalStatus
from marketing_ai.domain.advertising.repositories import ApprovalRequestCreation
from marketing_ai.domain.advertising.value_objects import PayloadHash
from marketing_ai.infrastructure.database.models.approvals import ApprovalModel


def _entity(model: ApprovalModel) -> ApprovalRequest:
    try:
        return ApprovalRequest.from_persistence(
            approval_id=model.approval_id,
            seller_id=model.seller_id,
            campaign_id=model.draft_id,
            payload_hash=PayloadHash(model.payload_hash),
            requested_at=model.requested_at,
            expires_at=model.expires_at,
            requested_by=model.requested_by,
            proposal_version=model.proposal_version,
            status=ApprovalStatus(model.status),
            decided_by=model.decided_by,
            decided_at=model.decided_at,
        )
    except ValueError:
        raise ValueError("Stored approval is invalid") from None


class ApprovalRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(
        self, *, seller_id: UUID, approval_id: UUID, lock_for_update: bool = False
    ) -> ApprovalRequest | None:
        statement = select(ApprovalModel).where(
            ApprovalModel.seller_id == seller_id,
            ApprovalModel.approval_id == approval_id,
        )
        if lock_for_update:
            statement = statement.with_for_update()
        model = await self._session.scalar(statement)
        return None if model is None else _entity(model)

    async def get_for_payload(
        self,
        *,
        seller_id: UUID,
        draft_id: UUID,
        proposal_version: int,
        payload_hash: PayloadHash,
    ) -> ApprovalRequest | None:
        model = await self._session.scalar(
            select(ApprovalModel).where(
                ApprovalModel.seller_id == seller_id,
                ApprovalModel.draft_id == draft_id,
                ApprovalModel.proposal_version == proposal_version,
                ApprovalModel.payload_hash == payload_hash.digest,
            )
        )
        return None if model is None else _entity(model)

    async def create(self, request: ApprovalRequest) -> ApprovalRequestCreation:
        model = ApprovalModel(
            approval_id=request.approval_id,
            seller_id=request.seller_id,
            draft_id=request.campaign_id,
            requested_by=request.requested_by,
            proposal_version=request.proposal_version,
            payload_hash=request.payload_hash.digest,
            status=request.status.value,
            requested_at=request.requested_at,
            expires_at=request.expires_at,
            decided_by=request.decided_by,
            decided_at=request.decided_at,
        )
        try:
            async with self._session.begin_nested():
                self._session.add(model)
                await self._session.flush()
        except IntegrityError:
            existing = await self.get_for_payload(
                seller_id=request.seller_id,
                draft_id=request.campaign_id,
                proposal_version=request.proposal_version,
                payload_hash=request.payload_hash,
            )
            if existing is None:
                raise
            return ApprovalRequestCreation(existing, created=False)
        return ApprovalRequestCreation(_entity(model), created=True)

    async def save(self, request: ApprovalRequest) -> ApprovalRequest:
        model = await self._session.scalar(
            select(ApprovalModel)
            .where(
                ApprovalModel.seller_id == request.seller_id,
                ApprovalModel.approval_id == request.approval_id,
            )
            .with_for_update()
        )
        if model is None:
            raise LookupError("Approval not found")
        typed_model = model
        typed_model.status = request.status.value
        typed_model.decided_by = request.decided_by
        typed_model.decided_at = request.decided_at
        await self._session.flush()
        return _entity(typed_model)
