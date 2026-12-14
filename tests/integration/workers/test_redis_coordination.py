"""Disposable real Redis: leases, atomic quotas, broker JSON delivery and cleanup."""

import asyncio
import json
import subprocess
import threading
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import pytest
from celery.contrib.testing.worker import start_worker

from marketing_ai.application.campaigns.sync_performance import SyncTarget
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.infrastructure.redis.client import create_redis_client, redis_ready
from marketing_ai.infrastructure.redis.locks import RedisSyncCoordination
from marketing_ai.workers import campaign_sync
from marketing_ai.workers.celery_app import create_celery_app

pytestmark = pytest.mark.container


def docker(*arguments: str) -> str:
    result = subprocess.run(["docker", *arguments], capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


@pytest.fixture
def redis_settings(worker_values: dict[str, Any]) -> Iterator[Settings]:
    container = docker(
        "run",
        "--rm",
        "-d",
        "-p",
        "127.0.0.1::6379",
        "redis:7.4-bookworm",
        "redis-server",
        "--save",
        "",
        "--appendonly",
        "no",
    )
    try:
        deadline = time.monotonic() + 20  # Isolated test watchdog.
        while True:
            if docker("exec", container, "redis-cli", "ping") == "PONG":
                break
            assert time.monotonic() < deadline
            time.sleep(0.05)
        ports = json.loads(
            docker("inspect", "--format", "{{json .NetworkSettings.Ports}}", container)
        )
        port = ports["6379/tcp"][0]["HostPort"]
        yield Settings(
            _env_file=None, **(worker_values | {"REDIS_URL": f"redis://127.0.0.1:{port}/0"})
        )
    finally:
        docker("rm", "-f", container)


@pytest.mark.anyio
async def test_real_redis_lease_exclusion_owner_safe_release_and_atomic_rate(
    redis_settings: Settings,
) -> None:
    client = create_redis_client(redis_settings)
    try:
        assert await redis_ready(client)
        assert redis_settings.REDIS_LOCK_TTL_SECONDS is not None
        assert redis_settings.META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE is not None
        coord = RedisSyncCoordination(
            client=client,
            lock_ttl_seconds=redis_settings.REDIS_LOCK_TTL_SECONDS,
            requests_per_minute=redis_settings.META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE,
            buffer_pct=redis_settings.META_API_RATE_LIMIT_BUFFER_PCT,
        )
        target = SyncTarget(uuid4(), uuid4(), "act_1", "campaign_1")
        now = datetime.now(UTC)
        async with coord.lease(target=target, bucket=now) as acquired:
            assert acquired
            async with coord.lease(target=target, bucket=now) as second:
                assert not second
            key = f"sync:lease:{target.seller_id}:{target.campaign_id}:{int(now.timestamp())}"
            await client.set(key, "replacement-owner", ex=redis_settings.REDIS_LOCK_TTL_SECONDS)
        assert await client.get(key) == "replacement-owner"
        await client.delete(key)
        async with coord.lease(target=target, bucket=now) as acquired:
            assert acquired
        assert await client.get(key) is None

        async def request() -> bool:
            try:
                await coord.check_rate(target=target, now=now)
                return True
            except ApplicationError as error:
                assert error.code == ErrorCode.RATE_LIMITED
                return False

        results = await asyncio.gather(*(request() for _ in range(coord.capacity + 1)))
        assert sum(results) == coord.capacity
        # Different accounts still share the seller budget; another seller is independent.
        with pytest.raises(ApplicationError) as limited:
            await coord.check_rate(
                target=SyncTarget(target.seller_id, uuid4(), "act_2", "campaign_2"), now=now
            )
        assert limited.value.code == ErrorCode.RATE_LIMITED
        await coord.check_rate(target=SyncTarget(uuid4(), uuid4(), "act_1", "campaign_1"), now=now)
    finally:
        await client.aclose()


def test_actual_celery_worker_consumes_json_task_from_redis(
    redis_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    executed = threading.Event()
    observed: dict[str, object] = {}

    async def run(settings: Settings, **kwargs: Any) -> str:
        observed.update(kwargs)
        executed.set()
        return "created"

    monkeypatch.setattr(campaign_sync, "run_campaign_sync", run)
    app = create_celery_app(redis_settings)
    seller, campaign = uuid4(), uuid4()
    # Solo is only the embedded test worker; production is configured prefork.
    with start_worker(app, pool="solo", perform_ping_check=False, shutdown_timeout=10):
        app.send_task(
            "marketing_ai.sync_campaign_performance",
            kwargs={
                "seller_id": str(seller),
                "campaign_id": str(campaign),
                "bucket": datetime.now(UTC).isoformat(),
            },
        )
        assert executed.wait(10), "Real Redis broker task was not delivered"
    assert observed["seller_id"] == seller and observed["campaign_id"] == campaign
    assert app.conf.result_backend is None
