"""Real PostgreSQL latest-day aggregation, tenant keys, concurrency and rollback."""

import asyncio
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, select
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError

from marketing_ai.api.v1.analytics import limits
from marketing_ai.application.analytics.commerce import configuration_version
from marketing_ai.application.analytics.metrics import (
    AnalyticsCampaign,
    AnalyticsWindow,
    GetCampaignAnalytics,
)
from marketing_ai.application.campaigns.sync_performance import performance_bucket
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.meta_gateway import MetaCampaignInsights
from marketing_ai.domain.advertising.value_objects import Money
from marketing_ai.infrastructure.database.models.analytics import (
    CampaignCommerceSnapshotModel as Commerce,
)
from marketing_ai.infrastructure.database.models.performance import (
    CampaignPerformanceSnapshotModel as Performance,
)
from marketing_ai.infrastructure.database.repositories.analytics import CampaignAnalyticsRepository
from marketing_ai.infrastructure.database.repositories.performance import (
    CampaignPerformanceRepository,
)
from marketing_ai.infrastructure.database.session import Database
from marketing_ai.infrastructure.integrations.orders.client import OrdersClient
from tests.integration.workers.test_campaign_sync import seed
from tests.support.analytics import batch
from tests.support.performance import Coordination, Reader

pytestmark = [pytest.mark.database, pytest.mark.anyio]
ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def analytics_database(
    settings_values: dict[str, Any],
    postgres_url: URL,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[Database]:
    values = settings_values | {"DATABASE_URL": postgres_url.render_as_string(hide_password=False)}
    for key, value in values.items():
        monkeypatch.setenv(key, str(value))
    monkeypatch.chdir(tmp_path)
    ini = tmp_path / "alembic.ini"
    ini.write_text(f"[alembic]\nscript_location = {ROOT / 'migrations'}\npath_separator = os\n")
    command.upgrade(Config(str(ini)), "head")
    command.check(Config(str(ini)))
    database = Database(Settings(_env_file=None, **values))
    yield database
    asyncio.run(database.close())


async def owned_campaign(database: Database, now: datetime) -> AnalyticsCampaign:
    target = await seed(database, now)
    async with database.session() as session:
        value = await CampaignAnalyticsRepository(session).get_campaign(
            seller_id=target.seller_id, campaign_id=target.campaign_id
        )
        assert value is not None
        return value


async def test_worker_retry_keeps_meta_commit_and_resumes_failed_commerce(
    analytics_database: Database,
    settings_values: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from marketing_ai.workers import campaign_sync as worker

    database = analytics_database
    now = datetime.now(UTC)
    target = await owned_campaign(database, now)
    # Synthetic operational settings belong to the harness, not business defaults.
    configuration = Settings(
        _env_file=None,
        **(
            settings_values
            | {
                "DATABASE_URL": database.engine.url.render_as_string(hide_password=False),
                "REDIS_URL": "redis://127.0.0.1:1/0",
                "REDIS_SOCKET_TIMEOUT_SECONDS": "1",
                "REDIS_LOCK_TTL_SECONDS": "63",
                "META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE": "10",
                "ORDERS_SERVICE_BASE_URL": "http://orders.local",
                "INTERNAL_SERVICE_IDENTITY": "synthetic-analytics-worker-identity",
                "INTERNAL_READ_TIMEOUT_SECONDS": "1",
                "INTERNAL_READ_MAX_RETRIES": "0",
                "META_MCP_BASE_URL": "http://meta.local",
            }
        ),
    )

    class Redis:
        async def aclose(self) -> None:
            return None

    class Orders:
        calls = 0

        async def get_campaign_outcomes(
            self,
            *,
            campaign: AnalyticsCampaign,
            window: AnalyticsWindow,
            as_of: datetime,
            attribution_window_days: int,
        ) -> Any:
            self.calls += 1
            assert attribution_window_days == configuration.PROFITABILITY_ATTRIBUTION_WINDOW_DAYS
            if self.calls == 1:
                raise ApplicationError(ErrorCode.UPSTREAM_TIMEOUT)
            return batch(configuration, campaign, window, as_of)

    meta, orders = Reader(), Orders()
    monkeypatch.setattr(worker, "create_redis_client", lambda settings: Redis())
    monkeypatch.setattr(worker, "load_credential_resolver", lambda settings: object())
    monkeypatch.setattr(worker, "ConnectedPerformanceReader", lambda *args: meta)
    monkeypatch.setattr(worker, "RedisSyncCoordination", lambda **kwargs: Coordination())
    monkeypatch.setattr(OrdersClient, "from_settings", lambda **kwargs: orders)
    bucket = performance_bucket(now, configuration.PERFORMANCE_SYNC_INTERVAL_MINUTES)
    with pytest.raises(ApplicationError) as error:
        await worker.run_campaign_sync(
            configuration,
            seller_id=target.seller_id,
            campaign_id=target.campaign_id,
            bucket=bucket,
            now=now,
        )
    assert error.value.code == ErrorCode.UPSTREAM_TIMEOUT
    async with database.session() as session:
        assert await session.scalar(select(func.count()).select_from(Performance)) == 1
        assert await session.scalar(select(func.count()).select_from(Commerce)) == 0
    assert (
        await worker.run_campaign_sync(
            configuration,
            seller_id=target.seller_id,
            campaign_id=target.campaign_id,
            bucket=bucket,
            now=now,
        )
        == "duplicate"
    )
    async with database.session() as session:
        assert await session.scalar(select(func.count()).select_from(Performance)) == 1
        assert (
            await session.scalar(select(func.count()).select_from(Commerce))
            == configuration.PROFITABILITY_ATTRIBUTION_WINDOW_DAYS
        )
    assert meta.calls == 1 and orders.calls == 2


async def test_latest_per_day_is_not_sum_of_cumulative_buckets(
    analytics_database: Database, settings: Settings
) -> None:
    database = analytics_database
    now = datetime.now(UTC)
    target = await owned_campaign(database, now)
    day = now.date() - timedelta(days=1)
    window = AnalyticsWindow(day, day + timedelta(days=1))
    async with database.session() as session:
        performance = CampaignPerformanceRepository(session)
        sync_target = await performance.get_target(
            seller_id=target.seller_id, campaign_id=target.campaign_id
        )
        assert sync_target is not None
        bucket = datetime.combine(day, datetime.min.time(), UTC)
        for offset, spend in enumerate((100_000, 200_000)):
            assert await performance.store(
                target=sync_target,
                bucket=bucket
                + timedelta(minutes=offset * settings.PERFORMANCE_SYNC_INTERVAL_MINUTES),
                observed_at=now - timedelta(seconds=1 - offset),
                insights=MetaCampaignInsights(
                    sync_target.external_campaign_id,
                    sync_target.external_account_id,
                    day,
                    day,
                    spend,
                    1000,
                    20,
                    900_000,
                    999,
                    "UTC",
                ),
            )
        repository = CampaignAnalyticsRepository(session)
        cost = Money.from_decimal(settings.DELIVERY_COST_PER_ORDER_MAD, "MAD").centimes
        await repository.store_commerce(
            campaign=target,
            batch=batch(settings, target, window, now),
            bucket=bucket,
            delivery_cost_per_order_centimes=cost,
            configuration_version=configuration_version(
                delivery_cost_centimes=cost,
                attribution_window_days=settings.PROFITABILITY_ATTRIBUTION_WINDOW_DAYS,
                minimum_rate_sample=settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
            ),
        )
        await session.commit()
    async with database.session() as session:
        repository = CampaignAnalyticsRepository(session)
        result = await GetCampaignAnalytics(repository, limits(settings)).execute(
            seller_id=target.seller_id, campaign_id=target.campaign_id, window=window, now=now
        )
        assert result.spend_centimes == 200_000  # Never 300_000.
        assert result.metrics.delivered_order_roas.value == Fraction(900_000, 200_000)
        assert (
            result.meta_purchases == 999
            and result.counts["delivered"] == settings.MIN_ORDERS_FOR_RATE_CONFIDENCE
        )
        assert (
            await repository.get_campaign(seller_id=uuid4(), campaign_id=target.campaign_id) is None
        )
        assert (
            await repository.list_campaigns(seller_id=uuid4(), cursor=target.campaign_id, limit=1)
            == ()
        )
        with pytest.raises(ApplicationError) as error:
            await repository.load_observations(
                seller_id=uuid4(), campaigns=(target,), window=window, now=now
            )
        assert error.value.code == ErrorCode.RESOURCE_NOT_FOUND


async def test_concurrent_commerce_delivery_is_unique_and_first_assumption_is_preserved(
    analytics_database: Database, settings: Settings
) -> None:
    database = analytics_database
    now = datetime.now(UTC)
    target = await owned_campaign(database, now)
    window = AnalyticsWindow(now.date() - timedelta(days=1), now.date())
    value = batch(settings, target, window, now)

    async def store() -> None:
        async with database.session() as session:
            await CampaignAnalyticsRepository(session).store_commerce(
                campaign=target,
                batch=value,
                bucket=now,
                delivery_cost_per_order_centimes=1,
                configuration_version="first-config",
            )
            await session.commit()

    await asyncio.gather(store(), store())
    async with database.session() as session:
        repository = CampaignAnalyticsRepository(session)
        await repository.store_commerce(
            campaign=target,
            batch=value,
            bucket=now,
            delivery_cost_per_order_centimes=999,
            configuration_version="changed-config",
        )
        await session.commit()
        assert await session.scalar(select(func.count()).select_from(Commerce)) == 1
        row = await session.scalar(select(Commerce))
        assert (
            row is not None
            and row.delivery_cost_per_order_centimes == 1
            and row.configuration_version == "first-config"
        )
        assert await repository.commerce_exists(
            seller_id=target.seller_id, campaign_id=target.campaign_id, bucket=now, window=window
        )
        assert not await repository.commerce_exists(
            seller_id=uuid4(), campaign_id=target.campaign_id, bucket=now, window=window
        )


async def test_late_return_revises_original_cohort_and_transaction_rollback(
    analytics_database: Database, settings: Settings
) -> None:
    database = analytics_database
    now = datetime.now(UTC)
    target = await owned_campaign(database, now)
    window = AnalyticsWindow(now.date() - timedelta(days=1), now.date())
    old = batch(settings, target, window, now - timedelta(seconds=1))
    new = replace(
        old,
        observed_at=now,
        source_version="orders-revision-2",
        days=(replace(old.days[0], returned_revenue_centimes=200_000, cogs_centimes=150_000),),
    )
    async with database.session() as session:
        repository = CampaignAnalyticsRepository(session)
        await repository.store_commerce(
            campaign=target,
            batch=old,
            bucket=now - timedelta(minutes=settings.PERFORMANCE_SYNC_INTERVAL_MINUTES),
            delivery_cost_per_order_centimes=1,
            configuration_version="old-config",
        )
        await session.commit()
        await repository.store_commerce(
            campaign=target,
            batch=new,
            bucket=now,
            delivery_cost_per_order_centimes=2,
            configuration_version="new-config",
        )
        await session.rollback()
        rows = await repository.load_observations(
            seller_id=target.seller_id, campaigns=(target,), window=window, now=now
        )
        assert len(rows.commerce) == 1 and rows.commerce[0].source_version == "orders-revision-1"
        await repository.store_commerce(
            campaign=target,
            batch=new,
            bucket=now,
            delivery_cost_per_order_centimes=2,
            configuration_version="new-config",
        )
        await session.commit()
        rows = await repository.load_observations(
            seller_id=target.seller_id, campaigns=(target,), window=window, now=now
        )
        assert (
            len(rows.commerce) == 1 and rows.commerce[0].facts.returned_revenue_centimes == 200_000
        )
        assert rows.commerce[0].configuration_version == "new-config"


async def test_database_enforces_tenant_parent_and_nonnegative_values(
    analytics_database: Database, settings: Settings
) -> None:
    database = analytics_database
    now = datetime.now(UTC)
    target = await owned_campaign(database, now)
    async with database.session() as session:
        session.add(
            Commerce(
                snapshot_id=uuid4(),
                seller_id=uuid4(),
                campaign_id=target.campaign_id,
                external_campaign_id="campaign_1",
                cohort_date=now.date(),
                time_bucket=now,
                observed_at=now,
                currency="MAD",
                attribution_rule_version="rule",
                attribution_window_days=settings.PROFITABILITY_ATTRIBUTION_WINDOW_DAYS,
                source_version="orders-revision-1",
                configuration_version="config",
                delivery_cost_per_order_centimes=0,
                complete=False,
            )
        )
        with pytest.raises(IntegrityError):
            await session.flush()
        await session.rollback()
