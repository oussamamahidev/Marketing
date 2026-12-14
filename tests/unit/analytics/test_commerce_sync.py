"""Attribution gaps, duplicate reads, late cohort refresh and failure atomicity."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from marketing_ai.application.analytics.commerce import (
    CommerceBatch,
    SyncCommerceSnapshots,
    configuration_version,
)
from marketing_ai.application.analytics.metrics import (
    AnalyticsCampaign,
    AnalyticsEvidence,
    AnalyticsWindow,
    summarize,
)
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.analytics import MetricReason
from tests.support.analytics import MemoryAnalytics, batch, campaign, evidence

pytestmark = pytest.mark.anyio


class Repository(MemoryAnalytics):
    def __init__(self, target: AnalyticsCampaign) -> None:
        super().__init__(target, AnalyticsEvidence((), ()))
        self.saved: dict[datetime, CommerceBatch] = {}

    async def commerce_exists(
        self, *, seller_id: UUID, campaign_id: UUID, bucket: datetime, window: AnalyticsWindow
    ) -> bool:
        del window
        return (seller_id, campaign_id) == (
            self.target.seller_id,
            self.target.campaign_id,
        ) and bucket in self.saved

    async def store_commerce(
        self,
        *,
        campaign: AnalyticsCampaign,
        batch: CommerceBatch,
        bucket: datetime,
        delivery_cost_per_order_centimes: int,
        configuration_version: str,
    ) -> None:
        del delivery_cost_per_order_centimes, configuration_version
        assert campaign == self.target
        self.saved.setdefault(bucket, batch)


class Reader:
    def __init__(self, settings: Settings) -> None:
        self.settings, self.calls = settings, 0
        self.error: ErrorCode | None = None
        self.foreign = False

    async def get_campaign_outcomes(
        self,
        *,
        campaign: AnalyticsCampaign,
        window: AnalyticsWindow,
        as_of: datetime,
        attribution_window_days: int,
    ) -> CommerceBatch:
        assert attribution_window_days == self.settings.PROFITABILITY_ATTRIBUTION_WINDOW_DAYS
        self.calls += 1
        if self.error:
            raise ApplicationError(self.error)
        value = batch(self.settings, campaign, window, as_of)
        return replace(value, seller_id=uuid4()) if self.foreign else value


def service(settings: Settings, repository: Repository, reader: Reader) -> SyncCommerceSnapshots:
    from marketing_ai.domain.advertising.value_objects import Money

    return SyncCommerceSnapshots(
        repository=repository,
        reader=reader,
        attribution_window_days=settings.PROFITABILITY_ATTRIBUTION_WINDOW_DAYS,
        delivery_cost_centimes=Money.from_decimal(
            settings.DELIVERY_COST_PER_ORDER_MAD, "MAD"
        ).centimes,
        minimum_rate_sample=settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
    )


async def test_duplicate_and_late_fulfilment_refresh_original_cohorts(settings: Settings) -> None:
    target = campaign()
    repository, reader = Repository(target), Reader(settings)
    usecase = service(settings, repository, reader)
    now = datetime.now(UTC)
    from marketing_ai.application.campaigns.sync_performance import performance_bucket

    bucket = performance_bucket(now, settings.PERFORMANCE_SYNC_INTERVAL_MINUTES)
    assert (
        await usecase.execute(
            seller_id=target.seller_id, campaign_id=target.campaign_id, bucket=bucket, now=now
        )
        == "created"
    )
    assert (
        await usecase.execute(
            seller_id=target.seller_id, campaign_id=target.campaign_id, bucket=bucket, now=now
        )
        == "duplicate"
    )
    assert reader.calls == 1
    later = bucket + timedelta(minutes=settings.PERFORMANCE_SYNC_INTERVAL_MINUTES)
    assert (
        await usecase.execute(
            seller_id=target.seller_id, campaign_id=target.campaign_id, bucket=later, now=later
        )
        == "created"
    )
    assert len(repository.saved) == 2 and reader.calls == 2
    assert {day.cohort_date for day in repository.saved[bucket].days} & {
        day.cohort_date for day in repository.saved[later].days
    }


@pytest.mark.parametrize(
    "code", [ErrorCode.UPSTREAM_TIMEOUT, ErrorCode.DEPENDENCY_UNAVAILABLE, ErrorCode.RATE_LIMITED]
)
async def test_upstream_failure_is_not_a_zero_revenue_snapshot(
    settings: Settings, code: ErrorCode
) -> None:
    target = campaign()
    repository, reader = Repository(target), Reader(settings)
    reader.error = code
    now = datetime.now(UTC)
    with pytest.raises(ApplicationError) as error:
        await service(settings, repository, reader).execute(
            seller_id=target.seller_id, campaign_id=target.campaign_id, bucket=now, now=now
        )
    assert error.value.code == code and not repository.saved


async def test_foreign_and_malformed_reader_facts_never_persist(settings: Settings) -> None:
    target = campaign()
    repository, reader = Repository(target), Reader(settings)
    now = datetime.now(UTC)
    usecase = service(settings, repository, reader)
    with pytest.raises(ApplicationError) as error:
        await usecase.execute(
            seller_id=uuid4(), campaign_id=target.campaign_id, bucket=now, now=now
        )
    assert error.value.code == ErrorCode.RESOURCE_NOT_FOUND and reader.calls == 0
    reader.foreign = True
    with pytest.raises(ApplicationError) as error:
        await usecase.execute(
            seller_id=target.seller_id, campaign_id=target.campaign_id, bucket=now, now=now
        )
    assert error.value.code == ErrorCode.UPSTREAM_INVALID_RESPONSE and not repository.saved


async def test_unknown_attribution_and_timezone_do_not_fabricate_profit(settings: Settings) -> None:
    target = campaign()
    end = datetime.now(UTC).date()
    window = AnalyticsWindow(end - timedelta(days=1), end)
    data = evidence(settings, target, window)
    unknown_rule = replace(data.commerce[0], attribution_rule_version=None)
    result = summarize(
        target,
        replace(data, commerce=(unknown_rule,)),
        window,
        settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
    )
    assert result.metrics.delivered_order_roas.reason == MetricReason.ATTRIBUTION_UNAVAILABLE
    assert result.counts["delivered"] is None
    unknown_timezone = replace(data.performance[0], reporting_timezone=None)
    result = summarize(
        target,
        replace(data, performance=(unknown_timezone,)),
        window,
        settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
    )
    assert result.metrics.delivered_order_roas.reason == MetricReason.PERIOD_ALIGNMENT_UNAVAILABLE
    assert (
        result.metrics.meta_roas.value == 90
        and result.metrics.net_revenue_centimes.value == 900_000
    )


async def test_configuration_digest_changes_with_assumption(settings: Settings) -> None:
    original = configuration_version(
        delivery_cost_centimes=1,
        attribution_window_days=settings.PROFITABILITY_ATTRIBUTION_WINDOW_DAYS,
        minimum_rate_sample=settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
    )
    changed = configuration_version(
        delivery_cost_centimes=2,
        attribution_window_days=settings.PROFITABILITY_ATTRIBUTION_WINDOW_DAYS,
        minimum_rate_sample=settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
    )
    assert len(original) == 64 and changed != original
