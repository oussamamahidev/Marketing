"""Redis loss cannot corrupt durable state or impersonate a PostgreSQL outage."""

from datetime import UTC, datetime
from typing import cast
from uuid import uuid4

import pytest
from fastapi import FastAPI
from httpx2 import AsyncClient
from redis.asyncio import Redis
from redis.exceptions import ConnectionError

from marketing_ai.api.dependencies import ReadinessProbe
from marketing_ai.application.campaigns.sync_performance import (
    SyncCampaignPerformance,
    SyncTarget,
    performance_bucket,
)
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.infrastructure.redis.client import redis_ready
from marketing_ai.infrastructure.redis.locks import RedisSyncCoordination
from tests.support.performance import MemoryRepository, Reader

pytestmark = pytest.mark.anyio


class Unavailable:
    async def set(self, *args: object, **kwargs: object) -> bool:
        raise ConnectionError("redis-secret-canary")

    async def eval(self, *args: object) -> int:
        raise ConnectionError("redis-secret-canary")

    async def ping(self) -> bool:
        raise ConnectionError("redis-secret-canary")


async def test_redis_down_never_calls_meta_or_writes_snapshot(settings: Settings) -> None:
    target = SyncTarget(uuid4(), uuid4(), "act_1", "campaign_1")
    repository, reader = MemoryRepository(target), Reader()
    coord = RedisSyncCoordination(
        client=cast(Redis, Unavailable()),
        lock_ttl_seconds=1,
        requests_per_minute=10,
        buffer_pct=settings.META_API_RATE_LIMIT_BUFFER_PCT,
    )
    service = SyncCampaignPerformance(
        repository=repository,
        reader=reader,
        coordination=coord,
        interval_minutes=settings.PERFORMANCE_SYNC_INTERVAL_MINUTES,
        backfill_max_days=settings.SYNC_BACKFILL_MAX_DAYS,
    )
    now = datetime.now(UTC)
    with pytest.raises(ApplicationError) as error:
        await service.execute(
            seller_id=target.seller_id,
            campaign_id=target.campaign_id,
            bucket=performance_bucket(now, settings.PERFORMANCE_SYNC_INTERVAL_MINUTES),
            now=now,
        )
    assert error.value.code == ErrorCode.DEPENDENCY_UNAVAILABLE
    assert "canary" not in str(error.value) and reader.calls == 0 and repository.snapshots == {}


async def test_rate_counter_outage_is_fail_closed(settings: Settings) -> None:
    coord = RedisSyncCoordination(
        client=cast(Redis, Unavailable()),
        lock_ttl_seconds=1,
        requests_per_minute=10,
        buffer_pct=settings.META_API_RATE_LIMIT_BUFFER_PCT,
    )
    with pytest.raises(ApplicationError) as error:
        await coord.check_rate(
            target=SyncTarget(uuid4(), uuid4(), "act_1", "campaign_1"), now=datetime.now(UTC)
        )
    assert error.value.code == ErrorCode.DEPENDENCY_UNAVAILABLE
    assert not await redis_ready(cast(Redis, Unavailable()))


async def test_readiness_degrades_background_without_marking_postgres_down(
    app: FastAPI, client: AsyncClient
) -> None:
    async def good() -> bool:
        return True

    async def bad() -> bool:
        return False

    app.state.readiness_probes = (
        ReadinessProbe("postgresql", good, 1),
        ReadinessProbe("redis", bad, 1),
    )
    response = await client.get("/health/ready")
    assert response.status_code == 200 and response.json() == {
        "status": "degraded",
        "background": "unavailable",
    }
    assert (await client.get("/health/live")).json() == {"status": "alive"}
    app.state.readiness_probes = (
        ReadinessProbe("postgresql", bad, 1),
        ReadinessProbe("redis", good, 1),
    )
    assert (await client.get("/health/ready")).status_code == 503
