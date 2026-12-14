"""Synchronize a seller-owned observation; PostgreSQL owns identity and persistence.

The worker supplies ephemeral coordination through protocols. This use case
never publishes ads, accepts credentials in messages, or owns a broker/session.
Tested by integration/workers/test_campaign_sync and resilience tests.
"""

from __future__ import annotations

from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol
from uuid import UUID

from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.meta_gateway import MetaCampaignInsights


@dataclass(frozen=True)
class SyncTarget:
    seller_id: UUID
    campaign_id: UUID
    external_account_id: str
    external_campaign_id: str


class PerformanceRepository(Protocol):
    async def get_target(self, *, seller_id: UUID, campaign_id: UUID) -> SyncTarget | None: ...
    async def exists(self, *, seller_id: UUID, campaign_id: UUID, bucket: datetime) -> bool: ...
    async def store(
        self,
        *,
        target: SyncTarget,
        bucket: datetime,
        observed_at: datetime,
        insights: MetaCampaignInsights,
    ) -> bool: ...


class PerformanceReader(Protocol):
    async def read(
        self, *, target: SyncTarget, bucket: datetime, now: datetime
    ) -> MetaCampaignInsights: ...


class SyncCoordination(Protocol):
    def lease(
        self, *, target: SyncTarget, bucket: datetime
    ) -> AbstractAsyncContextManager[bool]: ...
    async def check_rate(self, *, target: SyncTarget, now: datetime) -> None: ...


def performance_bucket(now: datetime, interval_minutes: int) -> datetime:
    if now.tzinfo is None or type(interval_minutes) is not int or interval_minutes <= 0:
        raise ApplicationError(ErrorCode.VALIDATION_FAILED)
    seconds = int(timedelta(minutes=interval_minutes).total_seconds())
    epoch_seconds = int(now.timestamp())
    return datetime.fromtimestamp(epoch_seconds - epoch_seconds % seconds, UTC)


def validate_sync_window(
    *,
    seller_id: UUID,
    campaign_id: UUID,
    bucket: datetime,
    now: datetime,
    interval_minutes: int,
    backfill_max_days: int,
) -> None:
    if (
        not isinstance(seller_id, UUID)
        or not isinstance(campaign_id, UUID)
        or now.tzinfo is None
        or bucket.tzinfo is None
        or bucket != performance_bucket(bucket, interval_minutes)
        or bucket > now
        or now - bucket > timedelta(days=backfill_max_days)
    ):
        raise ApplicationError(ErrorCode.VALIDATION_FAILED)


class SyncCampaignPerformance:
    def __init__(
        self,
        *,
        repository: PerformanceRepository,
        reader: PerformanceReader,
        coordination: SyncCoordination,
        interval_minutes: int,
        backfill_max_days: int,
    ) -> None:
        self.repository = repository
        self.reader = reader
        self.coordination = coordination
        self.interval_minutes = interval_minutes
        self.backfill_max_days = backfill_max_days

    async def execute(
        self, *, seller_id: UUID, campaign_id: UUID, bucket: datetime, now: datetime
    ) -> str:
        validate_sync_window(
            seller_id=seller_id,
            campaign_id=campaign_id,
            bucket=bucket,
            now=now,
            interval_minutes=self.interval_minutes,
            backfill_max_days=self.backfill_max_days,
        )
        bucket, now = bucket.astimezone(UTC), now.astimezone(UTC)
        target = await self.repository.get_target(seller_id=seller_id, campaign_id=campaign_id)
        if target is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if await self.repository.exists(
            seller_id=seller_id, campaign_id=campaign_id, bucket=bucket
        ):
            return "duplicate"
        async with self.coordination.lease(target=target, bucket=bucket) as acquired:
            if not acquired:
                raise ApplicationError(ErrorCode.STATE_CONFLICT)
            # Check again after acquiring the lease; DB uniqueness remains the final guard.
            if await self.repository.exists(
                seller_id=seller_id, campaign_id=campaign_id, bucket=bucket
            ):
                return "duplicate"
            await self.coordination.check_rate(target=target, now=now)
            insights = await self.reader.read(target=target, bucket=bucket, now=now)
            if (
                not isinstance(insights, MetaCampaignInsights)
                or insights.external_account_id != target.external_account_id
                or insights.external_campaign_id != target.external_campaign_id
                or insights.date_start != bucket.date()
                or insights.date_end != bucket.date()
                or any(
                    type(value) is not int
                    or not 0 <= value < (1 << 63)  # PostgreSQL BIGINT storage range.
                    for value in (insights.spend_centimes, insights.impressions, insights.clicks)
                )
                or any(
                    value is not None and (type(value) is not int or not 0 <= value < (1 << 63))
                    for value in (insights.purchase_value_centimes, insights.purchases)
                )
                or (
                    insights.reporting_timezone is not None
                    and (
                        not isinstance(insights.reporting_timezone, str)
                        or not insights.reporting_timezone.strip()
                        or len(insights.reporting_timezone) > 64
                    )
                )
            ):
                raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
            created = await self.repository.store(
                target=target, bucket=bucket, observed_at=now, insights=insights
            )
            return "created" if created else "duplicate"
