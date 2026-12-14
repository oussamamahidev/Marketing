"""Bounded background observation of SQL recovery and Redis broker backlogs.

Uses read-only aggregates; owns no execution state or scheduling decision. Never
query databases in the metrics scrape path. Main runs/joins this task.
"""

import asyncio
from collections.abc import Awaitable
from datetime import UTC, datetime, timedelta
from typing import cast

from redis.asyncio import Redis
from sqlalchemy import and_, func, or_, select, text

from marketing_ai.core.config import Settings
from marketing_ai.infrastructure.database.models.executions import CampaignExecutionModel
from marketing_ai.infrastructure.database.session import Database
from marketing_ai.observability.metrics import (
    QUEUE_BACKLOG,
    RECONCILIATION_BACKLOG,
    SNAPSHOT_AVAILABLE,
    safe_record,
)


async def observe_backlogs(settings: Settings, database: Database, redis: Redis) -> None:
    assert settings.OBSERVABILITY_COLLECTION_TIMEOUT_SECONDS is not None
    # Priority key separator/steps come from the configured broker implementation,
    # not invented traffic thresholds. The app uses Celery's default Redis queue.
    from kombu.transport.redis import Channel

    async with asyncio.timeout(settings.OBSERVABILITY_COLLECTION_TIMEOUT_SECONDS):
        boundary = datetime.now(UTC) - timedelta(
            minutes=settings.EXECUTING_STATE_STALE_AFTER_MINUTES
        )
        async with database.session() as session:
            async with session.begin():
                await session.execute(text("SET TRANSACTION READ ONLY"))
                backlog = await session.scalar(
                    select(func.count())
                    .select_from(CampaignExecutionModel)
                    .where(
                        or_(
                            CampaignExecutionModel.status == "RECONCILIATION_REQUIRED",
                            and_(
                                CampaignExecutionModel.status == "EXECUTING",
                                CampaignExecutionModel.updated_at <= boundary,
                            ),
                        )
                    )
                )
        keys = [
            "performance" if priority == 0 else f"performance{Channel.sep}{priority}"
            for priority in Channel.priority_steps
        ]
        queued = await asyncio.gather(*(cast(Awaitable[int], redis.llen(key)) for key in keys))
    safe_record(lambda: RECONCILIATION_BACKLOG.set(backlog or 0))
    safe_record(lambda: QUEUE_BACKLOG.labels("performance").set(sum(queued)))
    safe_record(lambda: SNAPSHOT_AVAILABLE.set(1))


async def collect_backlogs(settings: Settings, database: Database, redis: Redis) -> None:
    assert settings.OBSERVABILITY_COLLECTION_INTERVAL_SECONDS is not None
    while True:
        try:
            await observe_backlogs(settings, database, redis)
        except asyncio.CancelledError:
            raise
        except Exception:
            safe_record(lambda: SNAPSHOT_AVAILABLE.set(0))
            # Old gauge observations are marked unavailable, never reported as zero backlog.
        await asyncio.sleep(settings.OBSERVABILITY_COLLECTION_INTERVAL_SECONDS)
