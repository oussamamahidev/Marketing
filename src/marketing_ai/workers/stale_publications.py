"""Flag stale claims in one bounded transaction, without provider access."""

import asyncio
import logging
from datetime import UTC, datetime, timedelta

from celery import Celery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.core.config import Settings
from marketing_ai.domain.advertising.enums import ExecutionStatus
from marketing_ai.infrastructure.database.models.campaigns import CampaignDraftModel
from marketing_ai.infrastructure.database.models.executions import CampaignExecutionModel
from marketing_ai.infrastructure.database.session import Database

logger = logging.getLogger(__name__)


async def flag_stale(session: AsyncSession, settings: Settings, now: datetime) -> int:
    cutoff = now - timedelta(minutes=settings.EXECUTING_STATE_STALE_AFTER_MINUTES)
    execution = CampaignExecutionModel
    draft = CampaignDraftModel
    pairs = await session.execute(
        select(execution, draft)
        .join(
            draft, (draft.draft_id == execution.draft_id) & (draft.seller_id == execution.seller_id)
        )
        .where(
            execution.status == ExecutionStatus.EXECUTING.value,
            execution.updated_at <= cutoff,
            draft.status == "EXECUTING",
        )
        .order_by(execution.updated_at, execution.execution_id)
        .limit(settings.MAX_PAGE_SIZE)
        .with_for_update(skip_locked=True)
    )
    count = 0
    for attempt, proposal in pairs:
        attempt.status = ExecutionStatus.RECONCILIATION_REQUIRED.value
        attempt.updated_at = now
        proposal.status = "RECONCILIATION_REQUIRED"
        proposal.updated_at = now
        proposal.version += 1
        count += 1
    return count


async def scan(settings: Settings) -> int:
    database = Database(settings)
    try:
        async with database.session() as session:
            count = await flag_stale(session, settings, datetime.now(UTC))
            await session.commit()
            return count
    finally:
        await database.close()


def register_scanner(app: Celery, settings: Settings) -> None:
    def run() -> None:
        count = asyncio.run(scan(settings))
        logger.info("stale_publication_scan_completed", extra={"count": count})

    app.task(shared=False, name="marketing_ai.scan_stale_publications")(run)
