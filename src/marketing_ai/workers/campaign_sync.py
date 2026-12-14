"""Worker composition for durable performance reads and bounded ID-only dispatch.

HTTP and Celery invoke the application use case; this module owns task resources,
transactions, retries, correlation, and metrics, never publication or policy.
Tested by integration/workers and resilience/test_redis_unavailable.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from time import perf_counter
from typing import Any
from uuid import UUID, uuid4

import httpx2
from billiard.exceptions import SoftTimeLimitExceeded
from celery import Celery
from prometheus_client import Counter, Histogram
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.application.analytics.commerce import SyncCommerceSnapshots
from marketing_ai.application.campaigns.sync_performance import (
    SyncCampaignPerformance,
    SyncTarget,
    performance_bucket,
    validate_sync_window,
)
from marketing_ai.core.config import ConfigurationError, Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.core.logging import correlation_id_context, request_id_context
from marketing_ai.domain.advertising.value_objects import Money
from marketing_ai.infrastructure.database.repositories.analytics import CampaignAnalyticsRepository
from marketing_ai.infrastructure.database.repositories.meta_connections import (
    MetaConnectionRepository,
)
from marketing_ai.infrastructure.database.repositories.performance import (
    CampaignPerformanceRepository,
)
from marketing_ai.infrastructure.database.session import Database
from marketing_ai.infrastructure.integrations.meta.gateway import MetaMcpGateway
from marketing_ai.infrastructure.integrations.meta.mcp_client import (
    MetaMcpClient,
    MetaReadClientConfig,
)
from marketing_ai.infrastructure.integrations.meta.performance import (
    ConnectedPerformanceReader,
    load_credential_resolver,
)
from marketing_ai.infrastructure.integrations.orders.client import OrdersClient
from marketing_ai.infrastructure.redis.client import create_redis_client
from marketing_ai.infrastructure.redis.locks import RedisSyncCoordination
from marketing_ai.workers.reconciliation import bounded_backoff_seconds

logger = logging.getLogger(__name__)
COMMERCE_SYNCS = Counter(
    "marketing_ai_commerce_sync_total", "Commerce aggregate sync outcomes", ["outcome"]
)
COMMERCE_SYNC_DURATION = Histogram(
    "marketing_ai_commerce_sync_duration_seconds", "Commerce aggregate sync latency", ["outcome"]
)
SYNC_RUNS = Counter(
    "marketing_ai_performance_sync_total", "Performance sync task outcomes", ["outcome"]
)
SYNC_DURATION = Histogram(
    "marketing_ai_performance_sync_duration_seconds", "Performance sync task latency", ["outcome"]
)
RETRYABLE = frozenset(
    {
        ErrorCode.RATE_LIMITED,
        ErrorCode.UPSTREAM_TIMEOUT,
        ErrorCode.DEPENDENCY_UNAVAILABLE,
        ErrorCode.STATE_CONFLICT,
    }
)


async def scan_sync_batch(
    settings: Settings, *, after_id: UUID | None, now: datetime
) -> tuple[SyncTarget, ...]:
    if settings.PERFORMANCE_SYNC_BATCH_SIZE is None:
        raise ConfigurationError("PERFORMANCE_SYNC_BATCH_SIZE: required")
    database = Database(settings)
    try:
        async with database.session() as session:
            repository = CampaignPerformanceRepository(session)
            targets = await repository.scan(
                after_id=after_id, limit=settings.PERFORMANCE_SYNC_BATCH_SIZE
            )
            await repository.prune(
                now=now,
                retention_days=settings.PERFORMANCE_SNAPSHOT_RETENTION_DAYS,
                limit=settings.PERFORMANCE_SYNC_BATCH_SIZE,
            )
            await CampaignAnalyticsRepository(session).prune(
                now=now,
                retention_days=settings.PERFORMANCE_SNAPSHOT_RETENTION_DAYS,
                limit=settings.PERFORMANCE_SYNC_BATCH_SIZE,
            )
            await session.commit()
            return targets
    except SQLAlchemyError:
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
    finally:
        await database.close()


async def run_campaign_sync(
    settings: Settings, *, seller_id: UUID, campaign_id: UUID, bucket: datetime, now: datetime
) -> str:
    validate_sync_window(
        seller_id=seller_id,
        campaign_id=campaign_id,
        bucket=bucket,
        now=now,
        interval_minutes=settings.PERFORMANCE_SYNC_INTERVAL_MINUTES,
        backfill_max_days=settings.SYNC_BACKFILL_MAX_DAYS,
    )
    bucket, now = bucket.astimezone(UTC), now.astimezone(UTC)
    redis = create_redis_client(settings)
    database = Database(settings)
    try:
        async with database.session() as session:
            repository = CampaignPerformanceRepository(session)
            # Reject foreign/missing resources before resolving protected credentials.
            if await repository.get_target(seller_id=seller_id, campaign_id=campaign_id) is None:
                raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
            if await repository.exists(seller_id=seller_id, campaign_id=campaign_id, bucket=bucket):
                await sync_commerce_observation(
                    settings,
                    session=session,
                    seller_id=seller_id,
                    campaign_id=campaign_id,
                    bucket=bucket,
                    now=now,
                )
                return "duplicate"
            resolver = load_credential_resolver(settings)
            assert settings.REDIS_LOCK_TTL_SECONDS is not None
            assert settings.META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE is not None
            assert settings.META_MCP_BASE_URL is not None
            async with httpx2.AsyncClient() as http:
                # Zero transport retries: every task retry passes the Redis rate budget again.
                gateway = MetaMcpGateway(
                    MetaMcpClient(
                        config=MetaReadClientConfig(
                            settings.META_MCP_BASE_URL, settings.META_WRITE_TIMEOUT_SECONDS, 0
                        ),
                        http_client=http,
                        credential_resolver=resolver,
                    )
                )
                service = SyncCampaignPerformance(
                    repository=repository,
                    reader=ConnectedPerformanceReader(MetaConnectionRepository(session), gateway),
                    coordination=RedisSyncCoordination(
                        client=redis,
                        lock_ttl_seconds=settings.REDIS_LOCK_TTL_SECONDS,
                        requests_per_minute=settings.META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE,
                        buffer_pct=settings.META_API_RATE_LIMIT_BUFFER_PCT,
                    ),
                    interval_minutes=settings.PERFORMANCE_SYNC_INTERVAL_MINUTES,
                    backfill_max_days=settings.SYNC_BACKFILL_MAX_DAYS,
                )
                result = await service.execute(
                    seller_id=seller_id, campaign_id=campaign_id, bucket=bucket, now=now
                )
                await session.commit()
                # Meta is already durable if Orders fails. Retry skips the Meta read
                # and resumes commerce collection with the same original bucket.
                await sync_commerce_observation(
                    settings,
                    session=session,
                    seller_id=seller_id,
                    campaign_id=campaign_id,
                    bucket=bucket,
                    now=now,
                )
                return result
    except SQLAlchemyError:
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
    finally:
        try:
            await redis.aclose()
        finally:
            await database.close()


async def sync_commerce_observation(
    settings: Settings,
    *,
    session: AsyncSession,
    seller_id: UUID,
    campaign_id: UUID,
    bucket: datetime,
    now: datetime,
) -> None:
    started = perf_counter()
    outcome = "unavailable"
    try:
        if settings.ORDERS_SERVICE_BASE_URL is None:
            # HTTP analytics accurately reports missing commerce/attribution.
            # An HTTP-only/Meta-only deployment remains supported.
            return
        async with httpx2.AsyncClient() as http:
            service = SyncCommerceSnapshots(
                repository=CampaignAnalyticsRepository(session),
                reader=OrdersClient.from_settings(settings=settings, http_client=http),
                attribution_window_days=settings.PROFITABILITY_ATTRIBUTION_WINDOW_DAYS,
                delivery_cost_centimes=Money.from_decimal(
                    settings.DELIVERY_COST_PER_ORDER_MAD, settings.PLATFORM_CURRENCY
                ).centimes,
                minimum_rate_sample=settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
            )
            outcome = await service.execute(
                seller_id=seller_id, campaign_id=campaign_id, bucket=bucket, now=now
            )
            await session.commit()
    except BaseException:
        outcome = "failure"
        await session.rollback()
        raise
    finally:
        COMMERCE_SYNCS.labels(outcome).inc()
        COMMERCE_SYNC_DURATION.labels(outcome).observe(perf_counter() - started)
        logger.info(
            "commerce_sync_complete",
            extra={
                "seller_id": str(seller_id),
                "campaign_id": str(campaign_id),
                "outcome": outcome,
            },
        )


def _identifier(value: object) -> str:
    try:
        return str(UUID(str(value)))
    except ValueError, TypeError:
        return str(uuid4())


class RetryableSyncError(RuntimeError):
    """Carry only a canonical code across Celery's internal exception handling."""

    def __init__(self, code: ErrorCode | str) -> None:
        self.code = ErrorCode(code)
        super().__init__(self.code.value)


def _retry(task: Any, *, settings: Settings, code: ErrorCode) -> None:
    delay = bounded_backoff_seconds(
        attempt=task.request.retries, timeout_seconds=settings.META_WRITE_TIMEOUT_SECONDS
    )
    if code == ErrorCode.RATE_LIMITED:
        delay = max(delay, 60)  # Allow the per-minute quota window to replenish.
    raise task.retry(
        exc=RetryableSyncError(code), countdown=delay, max_retries=settings.MAX_RETRIES_META_WRITE
    )


def register_sync_tasks(app: Celery, settings: Settings) -> None:
    def start(task: Any) -> None:
        bucket = performance_bucket(datetime.now(UTC), settings.PERFORMANCE_SYNC_INTERVAL_MINUTES)
        try:
            app.send_task(
                "marketing_ai.dispatch_performance_sync",
                kwargs={"bucket": bucket.isoformat(), "after_id": None},
                headers={
                    "correlation_id": correlation_id_context.get() or _identifier(task.request.id)
                },
            )
        except Exception:
            logger.warning("background_dispatch_failed")
            _retry(task, settings=settings, code=ErrorCode.DEPENDENCY_UNAVAILABLE)

    def dispatch(task: Any, *, bucket: str | None = None, after_id: str | None = None) -> None:
        try:
            if bucket is None:
                raise ApplicationError(ErrorCode.VALIDATION_FAILED)
            parsed_bucket = datetime.fromisoformat(bucket)
            now = datetime.now(UTC)
            if (
                parsed_bucket.tzinfo is None
                or parsed_bucket
                != performance_bucket(parsed_bucket, settings.PERFORMANCE_SYNC_INTERVAL_MINUTES)
                or parsed_bucket > now
                or now - parsed_bucket > timedelta(days=settings.SYNC_BACKFILL_MAX_DAYS)
            ):
                raise ApplicationError(ErrorCode.VALIDATION_FAILED)
            parsed_bucket = parsed_bucket.astimezone(UTC)
            targets = asyncio.run(
                scan_sync_batch(
                    settings,
                    after_id=None if after_id is None else UUID(str(after_id)),
                    now=datetime.now(UTC),
                )
            )
            headers = {
                "correlation_id": correlation_id_context.get() or _identifier(task.request.id)
            }
            for target in targets:
                app.send_task(
                    "marketing_ai.sync_campaign_performance",
                    kwargs={
                        "seller_id": str(target.seller_id),
                        "campaign_id": str(target.campaign_id),
                        "bucket": parsed_bucket.isoformat(),
                    },
                    headers=headers,
                )
            if targets and len(targets) == settings.PERFORMANCE_SYNC_BATCH_SIZE:
                app.send_task(
                    "marketing_ai.dispatch_performance_sync",
                    kwargs={
                        "bucket": parsed_bucket.isoformat(),
                        "after_id": str(targets[-1].campaign_id),
                    },
                    headers=headers,
                )
        except ApplicationError as exc:
            if exc.code in RETRYABLE:
                _retry(task, settings=settings, code=exc.code)
            raise
        except ValueError, TypeError:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED) from None
        except Exception:
            logger.warning("background_dispatch_failed")
            _retry(task, settings=settings, code=ErrorCode.DEPENDENCY_UNAVAILABLE)

    def sync(
        task: Any,
        *,
        seller_id: str | None = None,
        campaign_id: str | None = None,
        bucket: str | None = None,
    ) -> str:
        req = request_id_context.set(_identifier(task.request.id))
        headers = task.request.headers or {}
        corr = correlation_id_context.set(
            _identifier(headers.get("correlation_id", task.request.id))
        )
        started = perf_counter()
        outcome = "failure"
        try:
            try:
                seller, campaign = UUID(str(seller_id)), UUID(str(campaign_id))
                if bucket is None:
                    raise ApplicationError(ErrorCode.VALIDATION_FAILED)
                time_bucket = datetime.fromisoformat(bucket)
            except ValueError, TypeError:
                raise ApplicationError(ErrorCode.VALIDATION_FAILED) from None
            outcome = asyncio.run(
                run_campaign_sync(
                    settings,
                    seller_id=seller,
                    campaign_id=campaign,
                    bucket=time_bucket,
                    now=datetime.now(UTC),
                )
            )
            logger.info(
                "performance_sync_complete",
                extra={
                    "seller_id": str(seller),
                    "campaign_id": str(campaign),
                    "outcome": outcome,
                    "duration_ms": (perf_counter() - started) * 1000,
                },
            )
            return outcome
        except SoftTimeLimitExceeded:
            outcome = "cancelled"
            logger.warning("performance_sync_cancelled")
            _retry(task, settings=settings, code=ErrorCode.UPSTREAM_TIMEOUT)
            raise AssertionError("retry must raise")
        except ApplicationError as exc:
            logger.warning("performance_sync_failed")
            if exc.code in RETRYABLE:
                _retry(task, settings=settings, code=exc.code)
            raise
        except ConfigurationError:
            logger.error("performance_sync_failed")
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
        except Exception:
            logger.error("performance_sync_failed")
            raise ApplicationError(ErrorCode.INTERNAL_ERROR) from None
        finally:
            SYNC_RUNS.labels(outcome).inc()
            SYNC_DURATION.labels(outcome).observe(perf_counter() - started)
            request_id_context.reset(req)
            correlation_id_context.reset(corr)

    def traced(function: Callable[..., object]) -> Callable[..., object]:
        def call(task: Any, **kwargs: Any) -> object:
            req = request_id_context.set(_identifier(task.request.id))
            corr = correlation_id_context.set(
                _identifier((task.request.headers or {}).get("correlation_id", task.request.id))
            )
            try:
                return function(task, **kwargs)
            finally:
                request_id_context.reset(req)
                correlation_id_context.reset(corr)

        return call

    options = {"max_retries": settings.MAX_RETRIES_META_WRITE, "shared": False, "lazy": False}
    app.task(name="marketing_ai.start_performance_sync", bind=True, **options)(traced(start))
    app.task(name="marketing_ai.dispatch_performance_sync", bind=True, **options)(traced(dispatch))
    app.task(name="marketing_ai.sync_campaign_performance", bind=True, **options)(sync)
