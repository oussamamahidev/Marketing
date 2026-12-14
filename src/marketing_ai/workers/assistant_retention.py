"""Bounded scheduled removal of expired assistant data; never business dispatch.

Celery composes this task alongside performance maintenance. PostgreSQL owns
history; this idempotent cleanup needs no credentials in broker messages.
"""

import asyncio
import logging
from datetime import UTC, datetime
from typing import Any

from celery import Celery
from sqlalchemy import delete, select

from marketing_ai.core.config import Settings
from marketing_ai.infrastructure.database.models.assistant import AssistantThreadModel
from marketing_ai.infrastructure.database.session import Database

LOGGER = logging.getLogger(__name__)


async def purge_expired(settings: Settings, now: datetime) -> int:
    database = Database(settings)
    try:
        async with database.session() as session:
            day = now.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
            ids = tuple(
                await session.scalars(
                    select(AssistantThreadModel.thread_id)
                    .where(
                        AssistantThreadModel.expires_at <= now,
                        AssistantThreadModel.created_at < day,
                    )
                    .order_by(AssistantThreadModel.expires_at, AssistantThreadModel.thread_id)
                    .limit(settings.MAX_PAGE_SIZE)
                    .with_for_update(skip_locked=True)
                )
            )
            if ids:
                await session.execute(
                    delete(AssistantThreadModel).where(AssistantThreadModel.thread_id.in_(ids))
                )
            await session.commit()
            return len(ids)
    finally:
        await database.close()


def register_retention_task(app: Celery, settings: Settings) -> None:
    def clean(task: Any) -> None:
        try:
            count = asyncio.run(purge_expired(settings, datetime.now(UTC)))
        except Exception:
            LOGGER.warning("assistant_retention_failed")
            task.retry(
                exc=RuntimeError("Assistant retention unavailable"),
                countdown=settings.META_WRITE_TIMEOUT_SECONDS,
            )
            return
        LOGGER.info("assistant_retention_completed")
        if count == settings.MAX_PAGE_SIZE:
            app.send_task("marketing_ai.purge_assistant_history")

    app.task(
        shared=False,
        name="marketing_ai.purge_assistant_history",
        bind=True,
        max_retries=settings.MAX_RETRIES_META_WRITE,
    )(clean)
