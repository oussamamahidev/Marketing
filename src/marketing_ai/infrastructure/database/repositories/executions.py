"""PostgreSQL adapter for seller-scoped campaign execution progress."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.domain.advertising.entities import CampaignExecution
from marketing_ai.domain.advertising.enums import ExecutionStatus
from marketing_ai.domain.advertising.value_objects import PayloadHash
from marketing_ai.infrastructure.database.models.executions import CampaignExecutionModel


def _entity(model: CampaignExecutionModel) -> CampaignExecution:
    return CampaignExecution(
        execution_id=model.execution_id,
        seller_id=model.seller_id,
        campaign_id=model.draft_id,
        approval_id=model.approval_id,
        idempotency_key=model.idempotency_key,
        payload_hash=PayloadHash(model.payload_hash),
        requested_by=model.requested_by,
        requested_at=model.requested_at,
        status=ExecutionStatus(model.status),
        updated_at=model.updated_at,
        external_campaign_id=model.external_campaign_id,
        external_ad_set_id=model.external_ad_set_id,
        external_creative_id=model.external_creative_id,
        external_ad_id=model.external_ad_id,
        external_status=model.external_status,
        failure_code=model.failure_code,
    )


class ExecutionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(
        self, *, seller_id: UUID, execution_id: UUID, lock_for_update: bool = False
    ) -> CampaignExecution | None:
        statement = select(CampaignExecutionModel).where(
            CampaignExecutionModel.seller_id == seller_id,
            CampaignExecutionModel.execution_id == execution_id,
        )
        if lock_for_update:
            statement = statement.with_for_update()
        model = await self._session.scalar(statement)
        return None if model is None else _entity(model)

    async def get_latest_for_campaign(
        self, *, seller_id: UUID, campaign_id: UUID, lock_for_update: bool = False
    ) -> CampaignExecution | None:
        statement = (
            select(CampaignExecutionModel)
            .where(
                CampaignExecutionModel.seller_id == seller_id,
                CampaignExecutionModel.draft_id == campaign_id,
            )
            .order_by(
                CampaignExecutionModel.updated_at.desc(), CampaignExecutionModel.execution_id.desc()
            )
            .limit(1)
        )
        if lock_for_update:
            statement = statement.with_for_update()
        model = await self._session.scalar(statement)
        return None if model is None else _entity(model)

    async def create(self, execution: CampaignExecution) -> CampaignExecution:
        model = CampaignExecutionModel(
            execution_id=execution.execution_id,
            seller_id=execution.seller_id,
            draft_id=execution.campaign_id,
            approval_id=execution.approval_id,
            requested_by=execution.requested_by,
            idempotency_key=execution.idempotency_key,
            payload_hash=execution.payload_hash.digest,
            status=execution.status.value,
            requested_at=execution.requested_at,
            updated_at=execution.updated_at or execution.requested_at,
            external_campaign_id=execution.external_campaign_id,
            external_ad_set_id=execution.external_ad_set_id,
            external_creative_id=execution.external_creative_id,
            external_ad_id=execution.external_ad_id,
            external_status=execution.external_status,
            failure_code=execution.failure_code,
        )
        self._session.add(model)
        await self._session.flush()
        return _entity(model)

    async def delete(self, *, seller_id: UUID, execution_id: UUID) -> None:
        await self._session.execute(
            delete(CampaignExecutionModel).where(
                CampaignExecutionModel.seller_id == seller_id,
                CampaignExecutionModel.execution_id == execution_id,
            )
        )

    async def save(self, execution: CampaignExecution) -> CampaignExecution:
        model = await self._session.scalar(
            select(CampaignExecutionModel)
            .where(
                CampaignExecutionModel.seller_id == execution.seller_id,
                CampaignExecutionModel.execution_id == execution.execution_id,
            )
            .with_for_update()
        )
        if model is None:
            raise LookupError("Campaign execution not found")
        model.status = execution.status.value
        model.updated_at = execution.updated_at or execution.requested_at
        model.external_campaign_id = execution.external_campaign_id
        model.external_ad_set_id = execution.external_ad_set_id
        model.external_creative_id = execution.external_creative_id
        model.external_ad_id = execution.external_ad_id
        model.external_status = execution.external_status
        model.failure_code = execution.failure_code
        await self._session.flush()
        return _entity(model)
