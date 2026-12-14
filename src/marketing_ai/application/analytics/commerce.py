"""Snapshot trusted Orders aggregates without inventing campaign attribution.

Owns narrow batch contracts, scope checks and policy provenance, not HTTP or
commits. Worker uses this service; contract/unit/SQL analytics tests verify it.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Protocol
from uuid import UUID

from marketing_ai.application.analytics.metrics import AnalyticsCampaign, AnalyticsWindow
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.analytics import CommerceDay


@dataclass(frozen=True)
class CommerceBatch:
    seller_id: UUID
    campaign_id: UUID
    product_id: UUID
    external_campaign_id: str
    window: AnalyticsWindow
    observed_at: datetime
    currency: str
    attribution_rule_version: str | None
    attribution_window_days: int
    source_version: str
    days: tuple[CommerceDay, ...]


class CommerceOutcomeReader(Protocol):
    async def get_campaign_outcomes(
        self,
        *,
        campaign: AnalyticsCampaign,
        window: AnalyticsWindow,
        as_of: datetime,
        attribution_window_days: int,
    ) -> CommerceBatch: ...


class CommerceSnapshotRepository(Protocol):
    async def get_campaign(
        self, *, seller_id: UUID, campaign_id: UUID
    ) -> AnalyticsCampaign | None: ...
    async def commerce_exists(
        self, *, seller_id: UUID, campaign_id: UUID, bucket: datetime, window: AnalyticsWindow
    ) -> bool: ...
    async def store_commerce(
        self,
        *,
        campaign: AnalyticsCampaign,
        batch: CommerceBatch,
        bucket: datetime,
        delivery_cost_per_order_centimes: int,
        configuration_version: str,
    ) -> None: ...


def configuration_version(
    *, delivery_cost_centimes: int, attribution_window_days: int, minimum_rate_sample: int
) -> str:
    values = (delivery_cost_centimes, attribution_window_days, minimum_rate_sample)
    if (
        any(type(value) is not int for value in values)
        or delivery_cost_centimes < 0
        or attribution_window_days <= 0
        or minimum_rate_sample <= 0
    ):
        raise ValueError("Commerce policy values must be configured")
    return sha256(
        f"commerce-profitability-v1:MAD:{delivery_cost_centimes}:{attribution_window_days}:{minimum_rate_sample}".encode()
    ).hexdigest()


def validate_batch(
    batch: CommerceBatch,
    *,
    campaign: AnalyticsCampaign,
    window: AnalyticsWindow,
    now: datetime,
    attribution_window_days: int,
) -> None:
    if not isinstance(batch, CommerceBatch) or (
        batch.seller_id,
        batch.campaign_id,
        batch.product_id,
        batch.external_campaign_id,
    ) != (
        campaign.seller_id,
        campaign.campaign_id,
        campaign.product_id,
        campaign.external_campaign_id,
    ):
        raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
    if (
        batch.window != window
        or not isinstance(batch.observed_at, datetime)
        or batch.observed_at.tzinfo is None
        or batch.observed_at.utcoffset() is None
        or batch.observed_at > now
        or type(batch.attribution_window_days) is not int
        or batch.attribution_window_days != attribution_window_days
        or not isinstance(batch.source_version, str)
        or not batch.source_version.strip()
        or len(batch.source_version) > 128
        or batch.currency != "MAD"
        or (
            batch.attribution_rule_version is not None
            and (
                not isinstance(batch.attribution_rule_version, str)
                or not batch.attribution_rule_version.strip()
                or len(batch.attribution_rule_version) > 128
            )
        )
    ):
        raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
    if (
        not isinstance(batch.days, tuple)
        or any(not isinstance(day, CommerceDay) for day in batch.days)
        or len(batch.days) != len(window.dates())
        or {day.cohort_date for day in batch.days} != set(window.dates())
    ):
        raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
    if batch.attribution_rule_version is None and any(
        any(
            getattr(day, name) is not None
            for name in (
                "placed",
                "confirmed",
                "shipped",
                "delivered",
                "cancelled",
                "returned",
                "pending",
                "confirmation_eligible",
                "delivery_attempted",
                "delivered_revenue_centimes",
                "returned_revenue_centimes",
                "cogs_centimes",
            )
        )
        or day.complete
        for day in batch.days
    ):
        raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)


class SyncCommerceSnapshots:
    def __init__(
        self,
        *,
        repository: CommerceSnapshotRepository,
        reader: CommerceOutcomeReader,
        attribution_window_days: int,
        delivery_cost_centimes: int,
        minimum_rate_sample: int,
    ) -> None:
        self.repository, self.reader = repository, reader
        self.attribution_window_days = attribution_window_days
        self.delivery_cost_centimes = delivery_cost_centimes
        self.version = configuration_version(
            delivery_cost_centimes=delivery_cost_centimes,
            attribution_window_days=attribution_window_days,
            minimum_rate_sample=minimum_rate_sample,
        )

    async def execute(
        self, *, seller_id: UUID, campaign_id: UUID, bucket: datetime, now: datetime
    ) -> str:
        if (
            not isinstance(seller_id, UUID)
            or not isinstance(campaign_id, UUID)
            or bucket.tzinfo is None
            or now.tzinfo is None
            or bucket > now
        ):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        campaign = await self.repository.get_campaign(seller_id=seller_id, campaign_id=campaign_id)
        if campaign is None or campaign.seller_id != seller_id or not campaign.external_campaign_id:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        end = bucket.astimezone(UTC).date() + timedelta(days=1)
        window = AnalyticsWindow(end - timedelta(days=self.attribution_window_days), end)
        if await self.repository.commerce_exists(
            seller_id=seller_id, campaign_id=campaign_id, bucket=bucket, window=window
        ):
            return "duplicate"
        batch = await self.reader.get_campaign_outcomes(
            campaign=campaign,
            window=window,
            as_of=now,
            attribution_window_days=self.attribution_window_days,
        )
        validate_batch(
            batch,
            campaign=campaign,
            window=window,
            now=now,
            attribution_window_days=self.attribution_window_days,
        )
        if (
            await self.repository.get_campaign(seller_id=seller_id, campaign_id=campaign_id)
            != campaign
        ):
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        await self.repository.store_commerce(
            campaign=campaign,
            batch=batch,
            bucket=bucket,
            delivery_cost_per_order_centimes=self.delivery_cost_centimes,
            configuration_version=self.version,
        )
        return "created"
