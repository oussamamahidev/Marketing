"""PostgreSQL campaign read model for P14 seller-facing campaign views.

PURPOSE: assemble a draft and its newest execution into one seller-scoped read record.
RESPONSIBILITY: enforce filtering, stable ordering, and tenant scope in SQL.
DEPENDENCIES: SQLAlchemy, database models, and application read-model types.
USED BY: api.v1.campaigns.
TESTED BY: tests/api/test_campaigns.py and tests/security/test_campaign_idor.py.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import ColumnElement, Select, and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.application.campaigns.list_campaigns import (
    CampaignBusinessStatus,
    CampaignFilters,
    CampaignReadRecord,
)
from marketing_ai.domain.advertising.enums import ExecutionStatus
from marketing_ai.infrastructure.database.models.campaigns import CampaignDraftModel
from marketing_ai.infrastructure.database.models.executions import CampaignExecutionModel


class CampaignReadModelRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, *, seller_id: UUID, campaign_id: UUID) -> CampaignReadRecord | None:
        row = (
            await self._session.execute(
                self._statement(seller_id=seller_id, filters=CampaignFilters()).where(
                    CampaignDraftModel.draft_id == campaign_id
                )
            )
        ).first()
        return None if row is None else _record(*row)

    async def list(
        self,
        *,
        seller_id: UUID,
        filters: CampaignFilters,
        cursor: UUID | None,
        limit: int,
    ) -> tuple[CampaignReadRecord, ...]:
        statement = self._statement(seller_id=seller_id, filters=filters)
        if cursor is not None:
            cursor_row = await self._session.scalar(
                select(CampaignDraftModel).where(
                    CampaignDraftModel.seller_id == seller_id,
                    CampaignDraftModel.draft_id == cursor,
                )
            )
            if cursor_row is None:
                return ()
            statement = statement.where(
                or_(
                    CampaignDraftModel.created_at > cursor_row.created_at,
                    and_(
                        CampaignDraftModel.created_at == cursor_row.created_at,
                        CampaignDraftModel.draft_id > cursor_row.draft_id,
                    ),
                )
            )
        rows = await self._session.execute(
            statement.order_by(CampaignDraftModel.created_at, CampaignDraftModel.draft_id).limit(
                limit
            )
        )
        return tuple(_record(*row) for row in rows)

    @staticmethod
    def _statement(
        *, seller_id: UUID, filters: CampaignFilters
    ) -> Select[tuple[CampaignDraftModel, CampaignExecutionModel]]:
        latest_execution_id = (
            select(CampaignExecutionModel.execution_id)
            .where(
                CampaignExecutionModel.seller_id == seller_id,
                CampaignExecutionModel.draft_id == CampaignDraftModel.draft_id,
            )
            .order_by(
                CampaignExecutionModel.updated_at.desc(), CampaignExecutionModel.execution_id.desc()
            )
            .limit(1)
            .correlate(CampaignDraftModel)
            .scalar_subquery()
        )
        statement = (
            select(CampaignDraftModel, CampaignExecutionModel)
            .outerjoin(
                CampaignExecutionModel, CampaignExecutionModel.execution_id == latest_execution_id
            )
            .where(CampaignDraftModel.seller_id == seller_id)
        )
        if filters.product_id is not None:
            statement = statement.where(CampaignDraftModel.product_id == filters.product_id)
        if filters.ad_account_id is not None:
            statement = statement.where(CampaignDraftModel.ad_account_id == filters.ad_account_id)
        if filters.created_from is not None:
            statement = statement.where(CampaignDraftModel.created_at >= filters.created_from)
        if filters.created_to is not None:
            statement = statement.where(CampaignDraftModel.created_at <= filters.created_to)
        if filters.status is not None:
            statement = statement.where(_status_condition(filters.status))
        return statement


def _status_condition(status: CampaignBusinessStatus) -> ColumnElement[bool]:
    if status is CampaignBusinessStatus.DRAFT:
        return CampaignDraftModel.status == "DRAFT"
    if status is CampaignBusinessStatus.PENDING_APPROVAL:
        return CampaignDraftModel.status.in_(("VALIDATED", "PENDING_APPROVAL"))
    if status is CampaignBusinessStatus.READY_TO_PUBLISH:
        return CampaignDraftModel.status == "APPROVED"
    if status is CampaignBusinessStatus.PUBLISHING:
        return or_(
            CampaignDraftModel.status == "EXECUTING",
            CampaignExecutionModel.status == ExecutionStatus.EXECUTING.value,
        )
    if status is CampaignBusinessStatus.PAUSED:
        return and_(
            CampaignExecutionModel.status == ExecutionStatus.PUBLISHED.value,
            CampaignExecutionModel.external_status == "PAUSED",
        )
    if status is CampaignBusinessStatus.ACTIVE:
        return and_(
            CampaignExecutionModel.status == ExecutionStatus.PUBLISHED.value,
            CampaignExecutionModel.external_status == "ACTIVE",
        )
    if status is CampaignBusinessStatus.RECONCILIATION_REQUIRED:
        return or_(
            CampaignDraftModel.status == "RECONCILIATION_REQUIRED",
            CampaignExecutionModel.status == ExecutionStatus.RECONCILIATION_REQUIRED.value,
            CampaignExecutionModel.failure_code.like("PAUSE\\_%", escape="\\"),
            CampaignExecutionModel.failure_code.like("RESUME\\_%", escape="\\"),
        )
    if status is CampaignBusinessStatus.FAILED:
        return or_(
            CampaignDraftModel.status == "FAILED",
            CampaignExecutionModel.status == ExecutionStatus.FAILED.value,
        )
    return and_(
        CampaignDraftModel.status == "PUBLISHED",
        or_(
            CampaignExecutionModel.execution_id.is_(None),
            and_(
                CampaignExecutionModel.status == ExecutionStatus.PUBLISHED.value,
                or_(
                    CampaignExecutionModel.external_status.is_(None),
                    CampaignExecutionModel.external_status.not_in(("PAUSED", "ACTIVE")),
                ),
            ),
        ),
    )


def _record(
    draft: CampaignDraftModel, execution: CampaignExecutionModel | None
) -> CampaignReadRecord:
    return CampaignReadRecord(
        campaign_id=draft.draft_id,
        seller_id=draft.seller_id,
        product_id=draft.product_id,
        ad_account_id=draft.ad_account_id,
        draft_status=draft.status,
        created_at=draft.created_at,
        updated_at=max(
            draft.updated_at,
            execution.updated_at if execution is not None else draft.updated_at,
        ),
        execution_id=None if execution is None else execution.execution_id,
        execution_status=None if execution is None else ExecutionStatus(execution.status),
        external_campaign_id=None if execution is None else execution.external_campaign_id,
        external_status=None if execution is None else execution.external_status,
        failure_code=None if execution is None else execution.failure_code,
    )
