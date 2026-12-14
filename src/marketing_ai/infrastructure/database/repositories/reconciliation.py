"""Find stale campaign executions for P13 recovery workers.

PURPOSE: query the authoritative PostgreSQL backlog without queue-owned state.
RESPONSIBILITY: select stale recovery candidates; execution state changes stay in application use cases.
DEPENDENCIES: SQLAlchemy models and domain execution values.
USED BY: workers.reconciliation.
TESTED BY: tests/integration/campaigns/test_reconciliation.py.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.domain.advertising.entities import CampaignExecution
from marketing_ai.domain.advertising.enums import ExecutionStatus
from marketing_ai.infrastructure.database.models.executions import CampaignExecutionModel
from marketing_ai.infrastructure.database.repositories.executions import _entity


class ReconciliationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_stale(
        self,
        *,
        now: datetime,
        stale_after_minutes: int,
        limit: int,
    ) -> tuple[CampaignExecution, ...]:
        if (
            not isinstance(now, datetime)
            or now.tzinfo is None
            or now.utcoffset() is None
            or isinstance(stale_after_minutes, bool)
            or not isinstance(stale_after_minutes, int)
            or stale_after_minutes <= 0
            or isinstance(limit, bool)
            or not isinstance(limit, int)
            or limit <= 0
        ):
            raise ValueError("Reconciliation scan requires aware time and positive bounded inputs")
        stale_before = now - timedelta(minutes=stale_after_minutes)
        rows = await self._session.scalars(
            select(CampaignExecutionModel)
            .where(
                CampaignExecutionModel.status.in_(
                    (
                        ExecutionStatus.EXECUTING.value,
                        ExecutionStatus.RECONCILIATION_REQUIRED.value,
                    )
                ),
                CampaignExecutionModel.updated_at <= stale_before,
            )
            .order_by(CampaignExecutionModel.updated_at, CampaignExecutionModel.execution_id)
            .limit(limit)
        )
        return tuple(_entity(row) for row in rows)
