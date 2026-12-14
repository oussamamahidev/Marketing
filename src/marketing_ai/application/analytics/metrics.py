"""Bounded tenant-scoped analytics over daily evidence, not cumulative bucket sums.

Owns typed repository contracts and read use cases. Depends only on domain/core
and Python; API/repositories use these contracts. Tested by analytics/API/SQL tests.
"""

from dataclasses import dataclass, fields
from datetime import UTC, date, datetime, time, timedelta
from typing import Protocol
from uuid import UUID

from marketing_ai.application.analytics.profitability import (
    CommerceEvidence,
    calculate_profitability,
    sum_known,
)
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.analytics import (
    CommerceDay,
    MetricReason,
    ProfitabilityMetrics,
)


@dataclass(frozen=True)
class AnalyticsLimits:
    maximum_range_days: int
    retention_days: int
    default_page_size: int
    maximum_page_size: int
    minimum_rate_sample: int

    def __post_init__(self) -> None:
        if (
            any(
                type(getattr(self, field.name)) is not int or getattr(self, field.name) <= 0
                for field in fields(self)
            )
            or self.default_page_size > self.maximum_page_size
        ):
            raise ValueError("Analytics limits must be positive and ordered")


@dataclass(frozen=True)
class AnalyticsWindow:
    date_start: date
    date_end: date

    def validate(self, limits: AnalyticsLimits, now: datetime) -> None:
        if (
            type(self.date_start) is not date
            or type(self.date_end) is not date
            or now.tzinfo is None
            or now.utcoffset() is None
        ):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        days = (self.date_end - self.date_start).days
        today = now.astimezone(UTC).date()
        if (
            not 0 < days <= limits.maximum_range_days
            or self.date_end > today + timedelta(days=1)
            or self.date_start < today - timedelta(days=limits.retention_days)
        ):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)

    def dates(self) -> tuple[date, ...]:
        return tuple(
            self.date_start + timedelta(days=i)
            for i in range((self.date_end - self.date_start).days)
        )


@dataclass(frozen=True)
class AnalyticsCampaign:
    seller_id: UUID
    campaign_id: UUID
    product_id: UUID
    external_account_id: str
    external_campaign_id: str | None


@dataclass(frozen=True)
class PerformanceObservation:
    campaign_id: UUID
    reporting_date: date
    observed_at: datetime
    spend_centimes: int
    impressions: int
    clicks: int
    purchase_value_centimes: int | None
    purchases: int | None
    reporting_timezone: str | None = None


@dataclass(frozen=True)
class CommerceObservation:
    campaign_id: UUID
    facts: CommerceDay
    observed_at: datetime
    currency: str
    attribution_rule_version: str | None
    attribution_window_days: int
    source_version: str
    configuration_version: str
    delivery_cost_per_order_centimes: int


@dataclass(frozen=True)
class AnalyticsEvidence:
    performance: tuple[PerformanceObservation, ...]
    commerce: tuple[CommerceObservation, ...]


class AnalyticsRepository(Protocol):
    async def get_campaign(
        self, *, seller_id: UUID, campaign_id: UUID
    ) -> AnalyticsCampaign | None: ...
    async def list_campaigns(
        self, *, seller_id: UUID, cursor: UUID | None, limit: int
    ) -> tuple[AnalyticsCampaign, ...]: ...
    async def load_observations(
        self,
        *,
        seller_id: UUID,
        campaigns: tuple[AnalyticsCampaign, ...],
        window: AnalyticsWindow,
        now: datetime,
    ) -> AnalyticsEvidence: ...


@dataclass(frozen=True)
class AnalyticsSummary:
    campaign_id: UUID
    product_id: UUID
    window: AnalyticsWindow
    spend_centimes: int | None
    impressions: int | None
    clicks: int | None
    meta_purchases: int | None
    counts: dict[str, int | None]
    metrics: ProfitabilityMetrics
    performance_days: int
    commerce_days: int
    performance_complete: bool
    commerce_complete: bool
    provisional: bool
    performance_observed_at: datetime | None
    commerce_observed_at: datetime | None
    attribution_rule_versions: tuple[str, ...]
    source_versions: tuple[str, ...]
    configuration_versions: tuple[str, ...]
    reporting_timezones: tuple[str, ...]
    period_alignment_available: bool


@dataclass(frozen=True)
class AnalyticsPage:
    items: tuple[AnalyticsSummary, ...]
    next_cursor: UUID | None


@dataclass(frozen=True)
class AnalyticsDailyPage:
    items: tuple[AnalyticsSummary, ...]
    next_cursor: date | None


def summarize(
    campaign: AnalyticsCampaign,
    evidence: AnalyticsEvidence,
    window: AnalyticsWindow,
    minimum_rate_sample: int,
) -> AnalyticsSummary:
    dates = set(window.dates())
    performance = tuple(
        row
        for row in evidence.performance
        if row.campaign_id == campaign.campaign_id and row.reporting_date in dates
    )
    commerce = tuple(
        row
        for row in evidence.commerce
        if row.campaign_id == campaign.campaign_id and row.facts.cohort_date in dates
    )
    performance_complete = {row.reporting_date for row in performance} == dates and len(
        performance
    ) == len(dates)
    commerce_coverage = {row.facts.cohort_date for row in commerce} == dates and len(
        commerce
    ) == len(dates)
    rules = {(row.attribution_rule_version, row.attribution_window_days) for row in commerce}
    commerce_reason = (
        MetricReason.ATTRIBUTION_UNAVAILABLE
        if not commerce or any(not row.attribution_rule_version for row in commerce)
        else MetricReason.INCOMPATIBLE_ATTRIBUTION
        if len(rules) > 1
        else MetricReason.CURRENCY_MISMATCH
        if any(row.currency != "MAD" for row in commerce)
        else MetricReason.MISSING_COMMERCE
        if not commerce_coverage
        else None
    )
    spend = (
        sum_known(tuple(row.spend_centimes for row in performance))
        if performance_complete
        else None
    )
    purchase_value = (
        sum_known(tuple(row.purchase_value_centimes for row in performance))
        if performance_complete
        else None
    )
    usable = commerce_reason is None
    count_fields = (
        "placed",
        "confirmed",
        "shipped",
        "delivered",
        "cancelled",
        "returned",
        "pending",
        "confirmation_eligible",
        "delivery_attempted",
    )
    counts = {
        name: sum_known(tuple(getattr(row.facts, name) for row in commerce)) if usable else None
        for name in count_fields
    }
    return AnalyticsSummary(
        campaign.campaign_id,
        campaign.product_id,
        window,
        spend,
        sum_known(tuple(row.impressions for row in performance)) if performance_complete else None,
        sum_known(tuple(row.clicks for row in performance)) if performance_complete else None,
        sum_known(tuple(row.purchases for row in performance)) if performance_complete else None,
        counts,
        calculate_profitability(
            spend_centimes=spend,
            meta_purchase_value_centimes=purchase_value,
            commerce=tuple(
                CommerceEvidence(row.facts, row.delivery_cost_per_order_centimes)
                for row in commerce
            ),
            minimum_rate_sample=minimum_rate_sample,
            commerce_reason=commerce_reason,
            spend_alignment_available=all(row.reporting_timezone == "UTC" for row in performance),
        ),
        len(performance),
        len(commerce),
        performance_complete,
        commerce_coverage and usable and all(row.facts.complete for row in commerce),
        not performance_complete
        or not commerce_coverage
        or not usable
        or any(
            not row.facts.complete or row.facts.pending is None or row.facts.pending > 0
            for row in commerce
        )
        or any(row.reporting_timezone != "UTC" for row in performance)
        or any(
            row.observed_at
            < datetime.combine(row.reporting_date + timedelta(days=1), time.min, UTC)
            for row in performance
        ),
        max((row.observed_at for row in performance), default=None),
        max((row.observed_at for row in commerce), default=None),
        tuple(
            sorted(
                {row.attribution_rule_version for row in commerce if row.attribution_rule_version}
            )
        ),
        tuple(sorted({row.source_version for row in commerce})),
        tuple(sorted({row.configuration_version for row in commerce})),
        tuple(sorted({row.reporting_timezone for row in performance if row.reporting_timezone})),
        bool(performance) and all(row.reporting_timezone == "UTC" for row in performance),
    )


class GetCampaignAnalytics:
    def __init__(self, repository: AnalyticsRepository, limits: AnalyticsLimits) -> None:
        self.repository, self.limits = repository, limits

    async def execute(
        self, *, seller_id: UUID, campaign_id: UUID, window: AnalyticsWindow, now: datetime
    ) -> AnalyticsSummary:
        if not isinstance(seller_id, UUID) or not isinstance(campaign_id, UUID):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        window.validate(self.limits, now)
        campaign = await self.repository.get_campaign(seller_id=seller_id, campaign_id=campaign_id)
        if campaign is None or campaign.seller_id != seller_id:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        evidence = await self.repository.load_observations(
            seller_id=seller_id, campaigns=(campaign,), window=window, now=now
        )
        return summarize(campaign, evidence, window, self.limits.minimum_rate_sample)


class ListCampaignAnalytics:
    def __init__(self, repository: AnalyticsRepository, limits: AnalyticsLimits) -> None:
        self.repository, self.limits = repository, limits

    async def execute(
        self,
        *,
        seller_id: UUID,
        window: AnalyticsWindow,
        cursor: UUID | None,
        limit: int | None,
        now: datetime,
    ) -> AnalyticsPage:
        page_size = self.limits.default_page_size if limit is None else limit
        if (
            not isinstance(seller_id, UUID)
            or (cursor is not None and not isinstance(cursor, UUID))
            or type(page_size) is not int
            or not 0 < page_size <= self.limits.maximum_page_size
        ):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        window.validate(self.limits, now)
        rows = await self.repository.list_campaigns(
            seller_id=seller_id, cursor=cursor, limit=page_size + 1
        )
        if any(row.seller_id != seller_id for row in rows):
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        campaigns = rows[:page_size]
        evidence = await self.repository.load_observations(
            seller_id=seller_id, campaigns=campaigns, window=window, now=now
        )
        return AnalyticsPage(
            tuple(
                summarize(row, evidence, window, self.limits.minimum_rate_sample)
                for row in campaigns
            ),
            campaigns[-1].campaign_id if len(rows) > page_size else None,
        )


class GetCampaignDailyAnalytics:
    def __init__(self, repository: AnalyticsRepository, limits: AnalyticsLimits) -> None:
        self.repository, self.limits = repository, limits

    async def execute(
        self,
        *,
        seller_id: UUID,
        campaign_id: UUID,
        window: AnalyticsWindow,
        cursor: date | None,
        limit: int | None,
        now: datetime,
    ) -> AnalyticsDailyPage:
        page_size = self.limits.default_page_size if limit is None else limit
        window.validate(self.limits, now)
        if (
            type(page_size) is not int
            or not 0 < page_size <= self.limits.maximum_page_size
            or (
                cursor is not None
                and (type(cursor) is not date or not window.date_start <= cursor < window.date_end)
            )
        ):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        if not isinstance(seller_id, UUID) or not isinstance(campaign_id, UUID):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        campaign = await self.repository.get_campaign(seller_id=seller_id, campaign_id=campaign_id)
        if campaign is None or campaign.seller_id != seller_id:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        days = tuple(day for day in window.dates() if cursor is None or day > cursor)
        page_days = days[:page_size]
        if not page_days:
            return AnalyticsDailyPage((), None)
        selected = AnalyticsWindow(page_days[0], page_days[-1] + timedelta(days=1))
        evidence = await self.repository.load_observations(
            seller_id=seller_id, campaigns=(campaign,), window=selected, now=now
        )
        return AnalyticsDailyPage(
            tuple(
                summarize(
                    campaign,
                    evidence,
                    AnalyticsWindow(day, day + timedelta(days=1)),
                    self.limits.minimum_rate_sample,
                )
                for day in page_days
            ),
            page_days[-1] if len(days) > page_size else None,
        )
