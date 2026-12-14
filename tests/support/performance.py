"""Typed sync test doubles; no production paths import this module."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from uuid import UUID

from marketing_ai.application.campaigns.sync_performance import SyncTarget
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.meta_gateway import MetaCampaignInsights


class Coordination:
    error: ErrorCode | None = None
    acquired = True
    calls = 0

    @asynccontextmanager
    async def lease(self, *, target: SyncTarget, bucket: datetime) -> AsyncIterator[bool]:
        if self.error:
            raise ApplicationError(self.error)
        yield self.acquired

    async def check_rate(self, *, target: SyncTarget, now: datetime) -> None:
        self.calls += 1


class Reader:
    calls = 0
    error: ErrorCode | None = None
    malformed = False

    async def read(
        self, *, target: SyncTarget, bucket: datetime, now: datetime
    ) -> MetaCampaignInsights:
        self.calls += 1
        await asyncio.sleep(0)
        if self.error:
            raise ApplicationError(self.error)
        return MetaCampaignInsights(
            "foreign" if self.malformed else target.external_campaign_id,
            target.external_account_id,
            bucket.date(),
            bucket.date(),
            123,
            400,
            8,
        )


class MemoryRepository:
    def __init__(self, target: SyncTarget) -> None:
        self.target = target
        self.snapshots: dict[tuple[UUID, UUID, datetime], MetaCampaignInsights] = {}

    async def get_target(self, *, seller_id: UUID, campaign_id: UUID) -> SyncTarget | None:
        return (
            self.target
            if (seller_id, campaign_id) == (self.target.seller_id, self.target.campaign_id)
            else None
        )

    async def exists(self, *, seller_id: UUID, campaign_id: UUID, bucket: datetime) -> bool:
        return (seller_id, campaign_id, bucket) in self.snapshots

    async def store(
        self,
        *,
        target: SyncTarget,
        bucket: datetime,
        observed_at: datetime,
        insights: MetaCampaignInsights,
    ) -> bool:
        key = target.seller_id, target.campaign_id, bucket
        if key in self.snapshots:
            return False
        self.snapshots[key] = insights
        return True
