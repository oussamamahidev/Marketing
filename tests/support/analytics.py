"""Synthetic aggregate evidence only; never imported by production code."""

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from marketing_ai.application.analytics.commerce import CommerceBatch
from marketing_ai.application.analytics.metrics import (
    AnalyticsCampaign,
    AnalyticsEvidence,
    AnalyticsWindow,
    CommerceObservation,
    PerformanceObservation,
)
from marketing_ai.core.config import Settings
from marketing_ai.domain.advertising.analytics import CommerceDay
from marketing_ai.domain.advertising.value_objects import Money


def day(settings: Settings, cohort_date: date | None = None, **changes: Any) -> CommerceDay:
    sample = settings.MIN_ORDERS_FOR_RATE_CONFIDENCE
    values: dict[str, Any] = dict(
        cohort_date=cohort_date or datetime.now(UTC).date() - timedelta(days=1),
        placed=sample * 2,
        confirmed=None,
        shipped=sample,
        delivered=sample,
        cancelled=2,
        returned=3,
        pending=0,
        confirmation_eligible=sample * 2,
        delivery_attempted=sample,
        delivered_revenue_centimes=1_000_000,
        returned_revenue_centimes=100_000,
        cogs_centimes=200_000,
        complete=True,
    )
    return CommerceDay(**(values | changes))


def campaign(seller_id: UUID | None = None) -> AnalyticsCampaign:
    return AnalyticsCampaign(
        seller_id or uuid4(), uuid4(), uuid4(), "act_analytics", "campaign_analytics"
    )


def batch(
    settings: Settings,
    target: AnalyticsCampaign,
    window: AnalyticsWindow,
    now: datetime,
    **changes: Any,
) -> CommerceBatch:
    value = CommerceBatch(
        target.seller_id,
        target.campaign_id,
        target.product_id,
        target.external_campaign_id or "campaign_analytics",
        window,
        now,
        "MAD",
        "orders-approved-rule-v1",
        settings.PROFITABILITY_ATTRIBUTION_WINDOW_DAYS,
        "orders-revision-1",
        tuple(day(settings, value) for value in window.dates()),
    )
    return replace(value, **changes)


def evidence(
    settings: Settings, target: AnalyticsCampaign, window: AnalyticsWindow
) -> AnalyticsEvidence:
    now = datetime.now(UTC)
    cost = Money.from_decimal(
        settings.DELIVERY_COST_PER_ORDER_MAD, settings.PLATFORM_CURRENCY
    ).centimes
    return AnalyticsEvidence(
        tuple(
            PerformanceObservation(
                target.campaign_id, value, now, 100_000, 2000, 80, 9_000_000, 900, "UTC"
            )
            for value in window.dates()
        ),
        tuple(
            CommerceObservation(
                target.campaign_id,
                day(settings, value),
                now,
                "MAD",
                "orders-approved-rule-v1",
                settings.PROFITABILITY_ATTRIBUTION_WINDOW_DAYS,
                "orders-revision-1",
                "test-config-1",
                cost,
            )
            for value in window.dates()
        ),
    )


class MemoryAnalytics:
    def __init__(self, target: AnalyticsCampaign, observations: AnalyticsEvidence) -> None:
        self.target, self.observations = target, observations
        self.loads = 0

    async def get_campaign(self, *, seller_id: UUID, campaign_id: UUID) -> AnalyticsCampaign | None:
        return (
            self.target
            if (seller_id, campaign_id) == (self.target.seller_id, self.target.campaign_id)
            else None
        )

    async def list_campaigns(
        self, *, seller_id: UUID, cursor: UUID | None, limit: int
    ) -> tuple[AnalyticsCampaign, ...]:
        del limit
        return (self.target,) if seller_id == self.target.seller_id and cursor is None else ()

    async def load_observations(
        self,
        *,
        seller_id: UUID,
        campaigns: tuple[AnalyticsCampaign, ...],
        window: AnalyticsWindow,
        now: datetime,
    ) -> AnalyticsEvidence:
        del window, now
        assert all(row.seller_id == seller_id for row in campaigns)
        self.loads += 1
        return self.observations if campaigns else AnalyticsEvidence((), ())
