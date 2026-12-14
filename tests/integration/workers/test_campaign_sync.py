"""Sync flow plus real PostgreSQL idempotency, tenancy, crash and retention checks."""

import asyncio
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, select
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError

from marketing_ai.application.campaigns.sync_performance import (
    SyncCampaignPerformance,
    SyncTarget,
    performance_bucket,
)
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.meta_gateway import MetaCampaignInsights
from marketing_ai.infrastructure.database.models.approvals import ApprovalModel
from marketing_ai.infrastructure.database.models.campaigns import CampaignDraftModel
from marketing_ai.infrastructure.database.models.executions import CampaignExecutionModel
from marketing_ai.infrastructure.database.models.performance import (
    CampaignPerformanceSnapshotModel as Snapshot,
)
from marketing_ai.infrastructure.database.repositories.performance import (
    CampaignPerformanceRepository,
)
from marketing_ai.infrastructure.database.session import Database
from tests.support.performance import Coordination, MemoryRepository, Reader

pytestmark = pytest.mark.anyio
ROOT = Path(__file__).resolve().parents[3]


def service(
    repository: Any, settings: Settings, reader: Reader, coordination: Coordination
) -> SyncCampaignPerformance:
    return SyncCampaignPerformance(
        repository=repository,
        reader=reader,
        coordination=coordination,
        interval_minutes=settings.PERFORMANCE_SYNC_INTERVAL_MINUTES,
        backfill_max_days=settings.SYNC_BACKFILL_MAX_DAYS,
    )


async def test_duplicate_delivery_skips_provider_and_cross_seller_is_hidden(
    settings: Settings,
) -> None:
    target = SyncTarget(uuid4(), uuid4(), "act_1", "campaign_1")
    repository, reader, coordination = MemoryRepository(target), Reader(), Coordination()
    usecase = service(repository, settings, reader, coordination)
    now = datetime.now(UTC)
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
    assert reader.calls == 1 and len(repository.snapshots) == 1
    with pytest.raises(ApplicationError) as error:
        await usecase.execute(
            seller_id=uuid4(), campaign_id=target.campaign_id, bucket=bucket, now=now
        )
    assert error.value.code == ErrorCode.RESOURCE_NOT_FOUND and reader.calls == 1


@pytest.mark.parametrize(
    "code",
    [
        ErrorCode.UPSTREAM_TIMEOUT,
        ErrorCode.DEPENDENCY_UNAVAILABLE,
        ErrorCode.FORBIDDEN,
        ErrorCode.RATE_LIMITED,
    ],
)
async def test_provider_failures_never_persist_partial_snapshot(
    settings: Settings, code: ErrorCode
) -> None:
    target = SyncTarget(uuid4(), uuid4(), "act_1", "campaign_1")
    repository, reader, coordination = MemoryRepository(target), Reader(), Coordination()
    reader.error = code
    now = datetime.now(UTC)
    with pytest.raises(ApplicationError) as error:
        await service(repository, settings, reader, coordination).execute(
            seller_id=target.seller_id,
            campaign_id=target.campaign_id,
            bucket=performance_bucket(now, settings.PERFORMANCE_SYNC_INTERVAL_MINUTES),
            now=now,
        )
    assert error.value.code == code and repository.snapshots == {}


async def test_malformed_binding_and_busy_lease_fail_safely(settings: Settings) -> None:
    target = SyncTarget(uuid4(), uuid4(), "act_1", "campaign_1")
    repository, reader, coordination = MemoryRepository(target), Reader(), Coordination()
    now = datetime.now(UTC)
    bucket = performance_bucket(now, settings.PERFORMANCE_SYNC_INTERVAL_MINUTES)
    coordination.acquired = False
    with pytest.raises(ApplicationError) as busy:
        await service(repository, settings, reader, coordination).execute(
            seller_id=target.seller_id, campaign_id=target.campaign_id, bucket=bucket, now=now
        )
    assert busy.value.code == ErrorCode.STATE_CONFLICT and reader.calls == 0
    coordination.acquired = True
    reader.malformed = True
    with pytest.raises(ApplicationError) as invalid:
        await service(repository, settings, reader, coordination).execute(
            seller_id=target.seller_id, campaign_id=target.campaign_id, bucket=bucket, now=now
        )
    assert invalid.value.code == ErrorCode.UPSTREAM_INVALID_RESPONSE and repository.snapshots == {}


@pytest.mark.parametrize("offset", [-1, 0, 1])
async def test_backfill_limit_boundary(settings: Settings, offset: int) -> None:
    target = SyncTarget(uuid4(), uuid4(), "act_1", "campaign_1")
    now = performance_bucket(datetime.now(UTC), settings.PERFORMANCE_SYNC_INTERVAL_MINUTES)
    bucket = now - timedelta(days=settings.SYNC_BACKFILL_MAX_DAYS + offset)
    usecase = service(MemoryRepository(target), settings, Reader(), Coordination())
    if offset > 0:
        with pytest.raises(ApplicationError) as error:
            await usecase.execute(
                seller_id=target.seller_id, campaign_id=target.campaign_id, bucket=bucket, now=now
            )
        assert error.value.code == ErrorCode.VALIDATION_FAILED
    else:
        assert (
            await usecase.execute(
                seller_id=target.seller_id, campaign_id=target.campaign_id, bucket=bucket, now=now
            )
            == "created"
        )


@pytest.fixture
def database(
    worker_values: dict[str, Any],
    postgres_url: URL,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[Database]:
    values = worker_values | {"DATABASE_URL": postgres_url.render_as_string(hide_password=False)}
    for key, value in values.items():
        monkeypatch.setenv(key, str(value))
    monkeypatch.chdir(tmp_path)
    ini = tmp_path / "alembic.ini"
    ini.write_text(f"[alembic]\nscript_location = {ROOT / 'migrations'}\npath_separator = os\n")
    command.upgrade(Config(str(ini)), "head")
    db = Database(Settings(_env_file=None, **values))
    yield db
    asyncio.run(db.close())


async def seed(database: Database, now: datetime) -> SyncTarget:
    seller, campaign, approval_id = uuid4(), uuid4(), uuid4()
    draft = CampaignDraftModel(
        draft_id=campaign,
        seller_id=seller,
        product_id=uuid4(),
        creative_id=uuid4(),
        ad_account_id="act_1",
        goal="SALES",
        budget_centimes=5000,
        instructions="",
        status="PUBLISHED",
        version=1,
        payload_digest="a" * 64,
        created_at=now,
        updated_at=now,
    )
    approval = ApprovalModel(
        approval_id=approval_id,
        seller_id=seller,
        draft_id=campaign,
        requested_by=uuid4(),
        proposal_version=1,
        payload_hash="a" * 64,
        status="CONSUMED",
        requested_at=now,
        expires_at=now + timedelta(minutes=1),
    )
    execution = CampaignExecutionModel(
        execution_id=uuid4(),
        seller_id=seller,
        draft_id=campaign,
        approval_id=approval_id,
        requested_by=uuid4(),
        idempotency_key="publication",
        payload_hash="a" * 64,
        status="PUBLISHED",
        requested_at=now,
        updated_at=now,
        external_campaign_id="campaign_1",
        external_status="PAUSED",
    )
    async with database.session() as session:
        session.add(draft)
        await session.flush()
        session.add(approval)
        await session.flush()
        session.add(execution)
        await session.commit()
    return SyncTarget(seller, campaign, "act_1", "campaign_1")


@pytest.mark.database
async def test_concurrent_delivery_is_unique_even_without_redis_locks(
    database: Database, settings: Settings
) -> None:
    now = datetime.now(UTC)
    target = await seed(database, now)
    bucket = performance_bucket(now, settings.PERFORMANCE_SYNC_INTERVAL_MINUTES)
    reader = Reader()

    async def sync() -> str:
        async with database.session() as session:
            result = await service(
                CampaignPerformanceRepository(session), settings, reader, Coordination()
            ).execute(
                seller_id=target.seller_id, campaign_id=target.campaign_id, bucket=bucket, now=now
            )
            await session.commit()
            return result

    outcomes = await asyncio.gather(sync(), sync())
    assert sorted(outcomes) == ["created", "duplicate"]
    async with database.session() as session:
        assert await session.scalar(select(func.count()).select_from(Snapshot)) == 1
        snapshot = await session.scalar(select(Snapshot))
        assert snapshot is not None and snapshot.spend_centimes == 123
        repo = CampaignPerformanceRepository(session)
        assert await repo.get_target(seller_id=uuid4(), campaign_id=target.campaign_id) is None
    assert await sync() == "duplicate"


@pytest.mark.database
async def test_crash_before_commit_rolls_back_and_redelivery_recovers(
    database: Database, settings: Settings
) -> None:
    now = datetime.now(UTC)
    target = await seed(database, now)
    bucket = performance_bucket(now, settings.PERFORMANCE_SYNC_INTERVAL_MINUTES)
    async with database.session() as session:
        assert (
            await service(
                CampaignPerformanceRepository(session), settings, Reader(), Coordination()
            ).execute(
                seller_id=target.seller_id, campaign_id=target.campaign_id, bucket=bucket, now=now
            )
            == "created"
        )
        # Simulated lost worker: exit without commit; source of truth rolls back.
    async with database.session() as session:
        assert await session.scalar(select(func.count()).select_from(Snapshot)) == 0
        assert (
            await service(
                CampaignPerformanceRepository(session), settings, Reader(), Coordination()
            ).execute(
                seller_id=target.seller_id, campaign_id=target.campaign_id, bucket=bucket, now=now
            )
            == "created"
        )
        await session.commit()


@pytest.mark.database
async def test_database_rejects_foreign_seller_and_retention_is_bounded(
    database: Database, settings: Settings
) -> None:
    now = performance_bucket(datetime.now(UTC), settings.PERFORMANCE_SYNC_INTERVAL_MINUTES)
    target = await seed(database, now)
    reader = Reader()
    async with database.session() as session:
        repo = CampaignPerformanceRepository(session)
        for offset in [-1, 0, 1]:
            bucket = now - timedelta(days=settings.PERFORMANCE_SNAPSHOT_RETENTION_DAYS + offset)
            insights = await reader.read(target=target, bucket=bucket, now=now)
            await repo.store(target=target, bucket=bucket, observed_at=now, insights=insights)
        await session.commit()
        await repo.prune(
            now=now, retention_days=settings.PERFORMANCE_SNAPSHOT_RETENTION_DAYS, limit=1
        )
        await session.commit()
        assert await session.scalar(select(func.count()).select_from(Snapshot)) == 2
    async with database.session() as session:
        session.add(
            Snapshot(
                seller_id=uuid4(),
                campaign_id=target.campaign_id,
                external_account_id=target.external_account_id,
                external_campaign_id=target.external_campaign_id,
                time_bucket=now,
                observed_at=now,
                date_start=now.date(),
                date_end=now.date(),
                spend_centimes=0,
                impressions=0,
                clicks=0,
            )
        )
        with pytest.raises(IntegrityError):
            await session.flush()


@pytest.mark.database
@pytest.mark.parametrize(
    "failure",
    [
        None,
        "expired",
        "missing_scope",
        "redis_down",
        "timeout",
        "rate_limit",
        "malformed",
        "foreign",
    ],
)
async def test_complete_worker_http_mapping_and_postgres_persistence(
    database: Database,
    worker_values: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    failure: str | None,
) -> None:
    from typing import cast

    import httpx2
    from redis.asyncio import Redis

    from marketing_ai.infrastructure.database.models.meta import (
        MetaAdAccountLinkModel,
        MetaConnectionModel,
    )
    from marketing_ai.workers import campaign_sync

    now = datetime.now(UTC)
    target = await seed(database, now)
    connection_id = uuid4()
    async with database.session() as session:
        session.add(
            MetaConnectionModel(
                connection_id=connection_id,
                seller_id=target.seller_id,
                status="CONNECTED",
                scopes=[] if failure == "missing_scope" else ["ads_read"],
                external_user_id="meta-user",
                credential_reference="protected-reference",
                created_at=now,
                updated_at=now,
                expires_at=now + timedelta(days=-1 if failure == "expired" else 1),
            )
        )
        await session.flush()
        session.add(
            MetaAdAccountLinkModel(
                connection_id=connection_id,
                seller_id=target.seller_id,
                external_account_id=target.external_account_id,
                currency="MAD",
                is_active=True,
                created_at=now,
            )
        )
        await session.commit()

    calls: list[httpx2.Request] = []

    def response(request: httpx2.Request) -> httpx2.Response:
        calls.append(request)
        assert request.headers["Authorization"] == "Bearer credential-canary"
        assert (
            b"credential-canary" not in request.content
            and b"protected-reference" not in request.content
        )
        if failure == "timeout":
            raise httpx2.ReadTimeout("provider-secret-canary", request=request)
        if failure == "rate_limit":
            return httpx2.Response(429)
        if failure == "malformed":
            return httpx2.Response(200, json={"insights": {"spend_centimes": -1}})
        bucket = performance_bucket(now, int(worker_values["PERFORMANCE_SYNC_INTERVAL_MINUTES"]))
        return httpx2.Response(
            200,
            json={
                "insights": {
                    "campaign_id": target.external_campaign_id,
                    "account_id": target.external_account_id,
                    "date_start": bucket.date().isoformat(),
                    "date_end": bucket.date().isoformat(),
                    "spend_centimes": 123,
                    "impressions": 400,
                    "clicks": 8,
                }
            },
        )

    class Resolver:
        def resolve(self, reference: str) -> str:
            assert reference == "protected-reference"
            return "credential-canary"

    class EphemeralRedis:
        async def set(self, *args: object, **kwargs: object) -> bool:
            if failure == "redis_down":
                from redis.exceptions import ConnectionError

                raise ConnectionError("redis-secret-canary")
            return True

        async def eval(self, *args: object) -> int:
            return 1

        async def aclose(self) -> None:
            pass

    original_client = httpx2.AsyncClient

    def client_factory() -> httpx2.AsyncClient:
        return original_client(transport=httpx2.MockTransport(response))

    monkeypatch.setattr(httpx2, "AsyncClient", client_factory)
    monkeypatch.setattr(
        campaign_sync, "create_redis_client", lambda settings: cast(Redis, EphemeralRedis())
    )
    monkeypatch.setattr(campaign_sync, "load_credential_resolver", lambda settings: Resolver())
    settings = Settings(
        _env_file=None,
        **(
            worker_values
            | {
                "DATABASE_URL": database.engine.url.render_as_string(hide_password=False),
                "META_MCP_BASE_URL": "https://meta.test",
            }
        ),
    )
    bucket = performance_bucket(now, settings.PERFORMANCE_SYNC_INTERVAL_MINUTES)
    if failure:
        with pytest.raises(ApplicationError) as error:
            await campaign_sync.run_campaign_sync(
                settings,
                seller_id=uuid4() if failure == "foreign" else target.seller_id,
                campaign_id=target.campaign_id,
                bucket=bucket,
                now=now,
            )
        expected = {
            "expired": ErrorCode.FORBIDDEN,
            "missing_scope": ErrorCode.FORBIDDEN,
            "redis_down": ErrorCode.DEPENDENCY_UNAVAILABLE,
            "foreign": ErrorCode.RESOURCE_NOT_FOUND,
            "timeout": ErrorCode.UPSTREAM_TIMEOUT,
            "rate_limit": ErrorCode.RATE_LIMITED,
            "malformed": ErrorCode.UPSTREAM_INVALID_RESPONSE,
        }
        assert error.value.code == expected[failure] and "canary" not in str(error.value)
        assert len(calls) == (
            0 if failure in {"expired", "missing_scope", "redis_down", "foreign"} else 1
        )
    else:
        assert (
            await campaign_sync.run_campaign_sync(
                settings,
                seller_id=target.seller_id,
                campaign_id=target.campaign_id,
                bucket=bucket,
                now=now,
            )
            == "created"
        )
        assert (
            await campaign_sync.run_campaign_sync(
                settings,
                seller_id=target.seller_id,
                campaign_id=target.campaign_id,
                bucket=bucket,
                now=now,
            )
            == "duplicate"
        )
        assert len(calls) == 1
    async with database.session() as session:
        assert await session.scalar(select(func.count()).select_from(Snapshot)) == (
            0 if failure else 1
        )


async def test_cancelled_sync_does_not_write_snapshot(settings: Settings) -> None:
    target = SyncTarget(uuid4(), uuid4(), "act_1", "campaign_1")
    repository = MemoryRepository(target)
    entered = asyncio.Event()

    class WaitingReader(Reader):
        async def read(
            self, *, target: SyncTarget, bucket: datetime, now: datetime
        ) -> MetaCampaignInsights:
            entered.set()
            await asyncio.Event().wait()
            raise AssertionError("cancelled read must not complete")

    now = datetime.now(UTC)
    task = asyncio.create_task(
        service(repository, settings, WaitingReader(), Coordination()).execute(
            seller_id=target.seller_id,
            campaign_id=target.campaign_id,
            bucket=performance_bucket(now, settings.PERFORMANCE_SYNC_INTERVAL_MINUTES),
            now=now,
        )
    )
    try:
        async with asyncio.timeout(2):
            await entered.wait()
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        assert repository.snapshots == {}
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


@pytest.mark.database
async def test_scheduler_scans_stable_bounded_pages_across_sellers(
    database: Database, worker_settings: Settings
) -> None:
    assert worker_settings.PERFORMANCE_SYNC_BATCH_SIZE is not None
    targets = [
        await seed(database, datetime.now(UTC))
        for _ in range(worker_settings.PERFORMANCE_SYNC_BATCH_SIZE + 1)
    ]
    async with database.session() as session:
        repo = CampaignPerformanceRepository(session)
        first = await repo.scan(after_id=None, limit=worker_settings.PERFORMANCE_SYNC_BATCH_SIZE)
        second = await repo.scan(
            after_id=first[-1].campaign_id, limit=worker_settings.PERFORMANCE_SYNC_BATCH_SIZE
        )
        assert len(first) == worker_settings.PERFORMANCE_SYNC_BATCH_SIZE and len(second) == 1
        assert list(first + second) == sorted(targets, key=lambda target: target.campaign_id)


async def test_offset_bucket_uses_utc_reporting_date(settings: Settings) -> None:
    from datetime import timezone

    target = SyncTarget(uuid4(), uuid4(), "act_1", "campaign_1")
    repository = MemoryRepository(target)
    now = performance_bucket(
        datetime.now(UTC).replace(hour=23, minute=0, second=0, microsecond=0),
        settings.PERFORMANCE_SYNC_INTERVAL_MINUTES,
    )
    offset_bucket = now.astimezone(timezone(timedelta(hours=2)))
    assert offset_bucket.date() != now.date()
    result = await service(repository, settings, Reader(), Coordination()).execute(
        seller_id=target.seller_id, campaign_id=target.campaign_id, bucket=offset_bucket, now=now
    )
    assert result == "created"
    snapshot = next(iter(repository.snapshots.values()))
    assert snapshot.date_start == now.date()


async def test_metrics_must_fit_postgres_integer_storage(settings: Settings) -> None:
    target = SyncTarget(uuid4(), uuid4(), "act_1", "campaign_1")
    repository = MemoryRepository(target)

    class OverflowReader(Reader):
        async def read(
            self, *, target: SyncTarget, bucket: datetime, now: datetime
        ) -> MetaCampaignInsights:
            return MetaCampaignInsights(
                target.external_campaign_id,
                target.external_account_id,
                bucket.date(),
                bucket.date(),
                1 << 63,
                0,
                0,
            )

    now = datetime.now(UTC)
    with pytest.raises(ApplicationError) as error:
        await service(repository, settings, OverflowReader(), Coordination()).execute(
            seller_id=target.seller_id,
            campaign_id=target.campaign_id,
            bucket=performance_bucket(now, settings.PERFORMANCE_SYNC_INTERVAL_MINUTES),
            now=now,
        )
    assert error.value.code == ErrorCode.UPSTREAM_INVALID_RESPONSE and not repository.snapshots


@pytest.mark.database
async def test_commit_then_lost_ack_redelivery_works_during_redis_outage(
    database: Database, settings: Settings
) -> None:
    now = datetime.now(UTC)
    target = await seed(database, now)
    bucket = performance_bucket(now, settings.PERFORMANCE_SYNC_INTERVAL_MINUTES)
    reader = Reader()
    async with database.session() as session:
        assert (
            await service(
                CampaignPerformanceRepository(session), settings, reader, Coordination()
            ).execute(
                seller_id=target.seller_id, campaign_id=target.campaign_id, bucket=bucket, now=now
            )
            == "created"
        )
        await session.commit()
    # Lost acknowledgement after commit. Redis lease/counters may disappear before redelivery.
    down = Coordination()
    down.error = ErrorCode.DEPENDENCY_UNAVAILABLE
    async with database.session() as session:
        assert (
            await service(CampaignPerformanceRepository(session), settings, reader, down).execute(
                seller_id=target.seller_id, campaign_id=target.campaign_id, bucket=bucket, now=now
            )
            == "duplicate"
        )
        assert await session.scalar(select(func.count()).select_from(Snapshot)) == 1
    assert reader.calls == 1 and down.calls == 0


@pytest.mark.database
async def test_unpublished_execution_is_not_a_sync_target(
    database: Database, settings: Settings
) -> None:
    now = datetime.now(UTC)
    target = await seed(database, now)
    async with database.session() as session:
        execution = await session.scalar(
            select(CampaignExecutionModel).where(
                CampaignExecutionModel.seller_id == target.seller_id,
                CampaignExecutionModel.draft_id == target.campaign_id,
            )
        )
        assert execution is not None
        execution.status = "RECONCILIATION_REQUIRED"
        await session.commit()
    reader = Reader()
    async with database.session() as session:
        repository = CampaignPerformanceRepository(session)
        assert await repository.scan(after_id=None, limit=1) == ()
        with pytest.raises(ApplicationError) as error:
            await service(repository, settings, reader, Coordination()).execute(
                seller_id=target.seller_id,
                campaign_id=target.campaign_id,
                bucket=performance_bucket(now, settings.PERFORMANCE_SYNC_INTERVAL_MINUTES),
                now=now,
            )
        assert error.value.code == ErrorCode.RESOURCE_NOT_FOUND
        assert await session.scalar(select(func.count()).select_from(Snapshot)) == 0
    assert reader.calls == 0
