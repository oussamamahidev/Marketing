"""Tenant-scoped PostgreSQL repository for manually created campaign proposals."""

from __future__ import annotations

from datetime import UTC, datetime, time
from typing import cast
from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.domain.advertising.repositories import (
    CampaignProposalCreation,
    CampaignProposalRecord,
    NewCampaignProposal,
)
from marketing_ai.infrastructure.database.models.campaigns import CampaignDraftModel


class CampaignDraftRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, proposal: NewCampaignProposal) -> CampaignProposalCreation:
        draft = CampaignDraftModel(
            draft_id=proposal.draft_id,
            seller_id=proposal.seller_id,
            product_id=proposal.product_id,
            creative_id=proposal.creative_id,
            ad_account_id=proposal.ad_account_id,
            goal=proposal.goal,
            budget_centimes=proposal.budget_centimes,
            instructions=proposal.instructions,
            status=proposal.status,
            version=proposal.version,
            payload_digest=proposal.payload_digest,
            idempotency_key=proposal.idempotency_key,
            created_at=proposal.created_at,
            updated_at=proposal.updated_at,
            ai_proposal=dict(proposal.ai_proposal) if proposal.ai_proposal is not None else None,
            ai_prompt_version=proposal.ai_prompt_version,
            ai_model_version=proposal.ai_model_version,
            ai_input_tokens=proposal.ai_input_tokens,
            ai_output_tokens=proposal.ai_output_tokens,
            ai_estimated_cost_centimes=proposal.ai_estimated_cost_centimes,
            ai_generated_at=proposal.ai_generated_at,
        )
        if proposal.idempotency_key is None:
            self._session.add(draft)
            await self._session.flush()
            return CampaignProposalCreation(draft=draft, created=True)

        try:
            async with self._session.begin_nested():
                self._session.add(draft)
                await self._session.flush()
        except IntegrityError:
            existing = await self.by_idempotency_key(
                seller_id=proposal.seller_id, key=proposal.idempotency_key
            )
            if existing is None:
                raise
            return CampaignProposalCreation(draft=existing, created=False)
        return CampaignProposalCreation(draft=draft, created=True)

    async def get(
        self, *, seller_id: UUID, draft_id: UUID, lock_for_update: bool = False
    ) -> CampaignProposalRecord | None:
        statement = select(CampaignDraftModel).where(
            CampaignDraftModel.seller_id == seller_id,
            CampaignDraftModel.draft_id == draft_id,
        )
        if lock_for_update:
            statement = statement.with_for_update()
        return cast(CampaignProposalRecord | None, await self._session.scalar(statement))

    async def list(
        self, *, seller_id: UUID, after: UUID | None, limit: int
    ) -> tuple[CampaignProposalRecord, ...]:
        stmt = (
            select(CampaignDraftModel)
            .where(CampaignDraftModel.seller_id == seller_id)
            .order_by(CampaignDraftModel.created_at, CampaignDraftModel.draft_id)
            .limit(limit)
        )
        if after is not None:
            cursor = await self.get(seller_id=seller_id, draft_id=after)
            if cursor is None:
                return ()
            stmt = stmt.where(
                or_(
                    CampaignDraftModel.created_at > cursor.created_at,
                    (CampaignDraftModel.created_at == cursor.created_at)
                    & (CampaignDraftModel.draft_id > cursor.draft_id),
                )
            )
        return cast(
            tuple[CampaignProposalRecord, ...], tuple((await self._session.scalars(stmt)).all())
        )

    async def by_idempotency_key(
        self, *, seller_id: UUID, key: str
    ) -> CampaignProposalRecord | None:
        return cast(
            CampaignProposalRecord | None,
            await self._session.scalar(
                select(CampaignDraftModel).where(
                    CampaignDraftModel.seller_id == seller_id,
                    CampaignDraftModel.idempotency_key == key,
                )
            ),
        )

    async def ai_usage_for_day(self, *, seller_id: UUID, now: datetime) -> tuple[int, int]:
        start = datetime.combine(now.astimezone(UTC).date(), time.min, UTC)
        count, cost = (
            await self._session.execute(
                select(
                    func.count(CampaignDraftModel.draft_id),
                    func.coalesce(func.sum(CampaignDraftModel.ai_estimated_cost_centimes), 0),
                ).where(
                    CampaignDraftModel.seller_id == seller_id,
                    CampaignDraftModel.ai_generated_at >= start,
                )
            )
        ).one()
        return int(count), int(cost)

    async def reserved_budget_centimes(
        self, *, seller_id: UUID, excluding_draft_id: UUID | None = None
    ) -> int:
        statement = select(func.coalesce(func.sum(CampaignDraftModel.budget_centimes), 0)).where(
            CampaignDraftModel.seller_id == seller_id,
            CampaignDraftModel.status.in_(
                ("PENDING_APPROVAL", "APPROVED", "EXECUTING", "PUBLISHED")
            ),
        )
        if excluding_draft_id is not None:
            statement = statement.where(CampaignDraftModel.draft_id != excluding_draft_id)
        return int(await self._session.scalar(statement))

    async def set_publication_status(
        self,
        *,
        seller_id: UUID,
        draft_id: UUID,
        expected_version: int,
        status: str,
        now: datetime,
    ) -> CampaignProposalRecord:
        return await self.set_approval_status(
            seller_id=seller_id,
            draft_id=draft_id,
            expected_version=expected_version,
            status=status,
            now=now,
        )

    async def set_approval_status(
        self,
        *,
        seller_id: UUID,
        draft_id: UUID,
        expected_version: int,
        status: str,
        now: datetime,
    ) -> CampaignProposalRecord:
        result = await self._session.execute(
            update(CampaignDraftModel)
            .where(
                CampaignDraftModel.seller_id == seller_id,
                CampaignDraftModel.draft_id == draft_id,
                CampaignDraftModel.version == expected_version,
            )
            .values(status=status, version=CampaignDraftModel.version + 1, updated_at=now)
            .returning(CampaignDraftModel)
        )
        model = result.scalar_one_or_none()
        if model is None:
            existing = await self.get(seller_id=seller_id, draft_id=draft_id)
            if existing is None:
                raise LookupError("Campaign proposal not found")
            raise RuntimeError("Campaign proposal version changed")
        return cast(CampaignProposalRecord, model)
