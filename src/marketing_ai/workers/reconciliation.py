"""Run bounded, row-locked reconciliation for stale Meta publication attempts.

PURPOSE: drive recovery from durable PostgreSQL candidates.
RESPONSIBILITY: schedule safe retry delays and commits; never decide business policy or own state.
DEPENDENCIES: application reconciliation protocol and database scanning protocol.
USED BY: future Celery wiring in P15.
TESTED BY: tests/resilience/test_double_worker.py.
"""

from __future__ import annotations

import asyncio
import logging
import random
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID

from marketing_ai.application.campaigns.reconcile import ReconciliationResult
from marketing_ai.domain.advertising.entities import CampaignExecution

logger = logging.getLogger(__name__)


def utc_now() -> datetime:
    return datetime.now(UTC)


class ReconciliationService(Protocol):
    async def execute(
        self, *, seller_id: UUID, execution_id: UUID, now: datetime
    ) -> ReconciliationResult: ...


class StaleExecutionScanner(Protocol):
    async def list_stale(
        self, *, now: datetime, stale_after_minutes: int, limit: int
    ) -> tuple[CampaignExecution, ...]: ...


def bounded_backoff_seconds(
    *, attempt: int, timeout_seconds: int, jitter: Callable[[], float] = random.random
) -> float:
    """Return jittered exponential delay bounded by the configured Meta timeout."""
    if (
        isinstance(attempt, bool)
        or not isinstance(attempt, int)
        or attempt < 0
        or isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, int)
        or timeout_seconds <= 0
    ):
        raise ValueError("Retry backoff requires non-negative attempt and positive timeout")
    random_fraction = jitter()
    if not isinstance(random_fraction, float) or not 0 <= random_fraction < 1:
        raise ValueError("Retry jitter must return a fraction in [0, 1)")
    cap = float(timeout_seconds)
    if attempt >= timeout_seconds.bit_length():
        exponential = cap
    else:
        exponential = float(1 << attempt)
    return min(exponential + (random_fraction * exponential), cap)


async def reconcile_execution(
    *,
    service: ReconciliationService,
    commit: Callable[[], Awaitable[None]],
    seller_id: UUID,
    execution_id: UUID,
    now: datetime,
    max_safe_retries: int,
    timeout_seconds: int,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    jitter: Callable[[], float] = random.random,
    clock: Callable[[], datetime] = utc_now,
) -> ReconciliationResult:
    """Commit each row-locked attempt; retry only known-safe read/pre-write outcomes."""
    if (
        isinstance(max_safe_retries, bool)
        or not isinstance(max_safe_retries, int)
        or max_safe_retries < 0
    ):
        raise ValueError("Safe reconciliation retries must be a non-negative integer")
    result: ReconciliationResult | None = None
    for attempt in range(max_safe_retries + 1):
        attempt_now = now if attempt == 0 else clock()
        result = await service.execute(
            seller_id=seller_id, execution_id=execution_id, now=attempt_now
        )
        await commit()
        logger.info(
            "reconciliation_attempt_complete",
            extra={
                "execution_id": str(execution_id),
                "seller_id": str(seller_id),
                "category": None if result.category is None else result.category.value,
                "status": result.execution.status.value,
            },
        )
        if not result.should_retry_now or attempt == max_safe_retries:
            return result
        await sleep(
            bounded_backoff_seconds(
                attempt=attempt,
                timeout_seconds=timeout_seconds,
                jitter=jitter,
            )
        )
    raise AssertionError("bounded reconciliation must return a result")


async def reconcile_stale_executions(
    *,
    scanner: StaleExecutionScanner,
    service: ReconciliationService,
    commit: Callable[[], Awaitable[None]],
    now: datetime,
    stale_after_minutes: int,
    limit: int,
    max_safe_retries: int,
    timeout_seconds: int,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    jitter: Callable[[], float] = random.random,
    clock: Callable[[], datetime] = utc_now,
) -> tuple[ReconciliationResult, ...]:
    """Scan a caller-bounded batch; P15 owns periodic Celery scheduling."""
    candidates = await scanner.list_stale(
        now=now, stale_after_minutes=stale_after_minutes, limit=limit
    )
    results: list[ReconciliationResult] = []
    for candidate in candidates:
        results.append(
            await reconcile_execution(
                service=service,
                commit=commit,
                seller_id=candidate.seller_id,
                execution_id=candidate.execution_id,
                now=now,
                max_safe_retries=max_safe_retries,
                timeout_seconds=timeout_seconds,
                sleep=sleep,
                jitter=jitter,
                clock=clock,
            )
        )
    return tuple(results)
