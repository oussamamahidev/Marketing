"""P13 worker tests for safe retry bounds and duplicate recovery delivery."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Any, cast
from uuid import UUID, uuid4

import pytest

from marketing_ai.application.campaigns.reconcile import ReconciliationResult
from marketing_ai.core.config import Settings
from marketing_ai.domain.advertising.entities import CampaignExecution
from marketing_ai.domain.advertising.enums import ExecutionStatus, ExternalFailureCategory
from marketing_ai.domain.advertising.policies import execution_payload_hash
from marketing_ai.workers.reconciliation import bounded_backoff_seconds, reconcile_execution


def execution() -> CampaignExecution:
    now = datetime.now(UTC)
    return CampaignExecution(
        execution_id=uuid4(),
        seller_id=uuid4(),
        campaign_id=uuid4(),
        approval_id=uuid4(),
        idempotency_key="reconciliation-key",
        payload_hash=execution_payload_hash({"execution": "reconciliation"}),
        requested_by=uuid4(),
        requested_at=now,
        status=ExecutionStatus.RECONCILIATION_REQUIRED,
        updated_at=now,
    )


class OneLogicalRecovery:
    def __init__(self, item: CampaignExecution) -> None:
        self.item = item
        self.lock = asyncio.Lock()
        self.external_follow_up_mutations = 0

    async def execute(
        self, *, seller_id: UUID, execution_id: UUID, now: datetime
    ) -> ReconciliationResult:
        del now
        async with self.lock:
            assert seller_id == self.item.seller_id and execution_id == self.item.execution_id
            if self.item.status is ExecutionStatus.PUBLISHED:
                return ReconciliationResult(self.item, None)
            await asyncio.sleep(0)
            self.external_follow_up_mutations += 1
            self.item = CampaignExecution(
                **{
                    **self.item.__dict__,
                    "status": ExecutionStatus.PUBLISHED,
                    "updated_at": datetime.now(UTC),
                }
            )
            return ReconciliationResult(self.item, None)


class SafeReadThenPublished:
    def __init__(self, item: CampaignExecution) -> None:
        self.item = item
        self.calls = 0

    async def execute(
        self, *, seller_id: UUID, execution_id: UUID, now: datetime
    ) -> ReconciliationResult:
        del seller_id, execution_id, now
        self.calls += 1
        if self.calls == 1:
            return ReconciliationResult(self.item, ExternalFailureCategory.SAFE_TO_RETRY_READ)
        self.item = CampaignExecution(
            **{
                **self.item.__dict__,
                "status": ExecutionStatus.PUBLISHED,
                "updated_at": datetime.now(UTC),
            }
        )
        return ReconciliationResult(self.item, None)


@pytest.mark.anyio
async def test_two_workers_cannot_duplicate_one_follow_up_mutation() -> None:
    item = execution()
    service = OneLogicalRecovery(item)
    commits = 0

    async def commit() -> None:
        nonlocal commits
        commits += 1

    first, second = await asyncio.gather(
        reconcile_execution(
            service=service,
            commit=commit,
            seller_id=item.seller_id,
            execution_id=item.execution_id,
            now=datetime.now(UTC),
            max_safe_retries=0,
            timeout_seconds=30,
        ),
        reconcile_execution(
            service=service,
            commit=commit,
            seller_id=item.seller_id,
            execution_id=item.execution_id,
            now=datetime.now(UTC),
            max_safe_retries=0,
            timeout_seconds=30,
        ),
    )

    assert first.execution.status is ExecutionStatus.PUBLISHED
    assert second.execution.status is ExecutionStatus.PUBLISHED
    assert service.external_follow_up_mutations == 1 and commits == 2


@pytest.mark.anyio
async def test_safe_read_retry_uses_bounded_jittered_backoff(settings: Settings) -> None:
    item = execution()
    service = SafeReadThenPublished(item)
    delays: list[float] = []

    async def commit() -> None:
        return None

    async def sleep(delay: float) -> None:
        delays.append(delay)

    result = await reconcile_execution(
        service=service,
        commit=commit,
        seller_id=item.seller_id,
        execution_id=item.execution_id,
        now=datetime.now(UTC),
        max_safe_retries=settings.MAX_RETRIES_META_WRITE,
        timeout_seconds=settings.META_WRITE_TIMEOUT_SECONDS,
        sleep=sleep,
        jitter=lambda: 0.5,
    )

    assert result.execution.status is ExecutionStatus.PUBLISHED
    assert service.calls == 2 and delays == [1.5]
    assert (
        bounded_backoff_seconds(
            attempt=10_000,
            timeout_seconds=settings.META_WRITE_TIMEOUT_SECONDS,
            jitter=lambda: 0.5,
        )
        == settings.META_WRITE_TIMEOUT_SECONDS
    )


@pytest.mark.anyio
async def test_reconciliation_rejects_non_integer_retry_limit() -> None:
    item = execution()

    async def commit() -> None:
        return None

    with pytest.raises(ValueError, match="non-negative"):
        await reconcile_execution(
            service=cast(Any, SafeReadThenPublished(item)),
            commit=commit,
            seller_id=item.seller_id,
            execution_id=item.execution_id,
            now=datetime.now(UTC),
            max_safe_retries=cast(Any, "3"),
            timeout_seconds=30,
        )


class TimestampRecordingRetry:
    def __init__(self, item: CampaignExecution) -> None:
        self.item = item
        self.times: list[datetime] = []

    async def execute(
        self, *, seller_id: UUID, execution_id: UUID, now: datetime
    ) -> ReconciliationResult:
        del seller_id, execution_id
        self.times.append(now)
        category = ExternalFailureCategory.SAFE_TO_RETRY_READ if len(self.times) == 1 else None
        return ReconciliationResult(self.item, category)


@pytest.mark.anyio
async def test_retry_refreshes_time_before_rechecking_approval() -> None:
    item = execution()
    service = TimestampRecordingRetry(item)
    initial = datetime(2026, 1, 1, tzinfo=UTC)
    refreshed = datetime(2026, 1, 1, 0, 0, 2, tzinfo=UTC)

    async def commit() -> None:
        return None

    async def sleep(_: float) -> None:
        return None

    await reconcile_execution(
        service=service,
        commit=commit,
        seller_id=item.seller_id,
        execution_id=item.execution_id,
        now=initial,
        max_safe_retries=1,
        timeout_seconds=30,
        sleep=sleep,
        jitter=lambda: 0.0,
        clock=lambda: refreshed,
    )

    assert service.times == [initial, refreshed]
