"""Regression proofs for audit D01, D04 and D06; no external provider calls."""

from datetime import UTC, datetime
from typing import Any, cast
from uuid import uuid4

import pytest
from fastapi import Response

from marketing_ai.api.v1.campaign_proposals import publish
from marketing_ai.application.campaigns.publish import PublicationClaim, PublicationPreparation
from marketing_ai.core.config import Settings
from marketing_ai.domain.advertising.entities import ApprovalRequest
from marketing_ai.domain.advertising.enums import ApprovalStatus, ExecutionStatus
from marketing_ai.infrastructure.database.metrics import PUBLICATION_ATTEMPTS
from tests.unit.campaigns.test_publish_preconditions import Context, approved_fixture, service


def test_consuming_approval_retains_decision_actor_and_time(settings: Settings) -> None:
    _, approval = approved_fixture(settings)
    consumed = approval._consume()
    assert consumed.status is ApprovalStatus.CONSUMED
    assert consumed.decided_by == approval.decided_by
    assert consumed.decided_at == approval.decided_at
    assert approval.status is ApprovalStatus.APPROVED
    assert approval.requested_by is not None
    restored = ApprovalRequest.from_persistence(
        approval_id=consumed.approval_id,
        seller_id=consumed.seller_id,
        campaign_id=consumed.campaign_id,
        payload_hash=consumed.payload_hash,
        requested_at=consumed.requested_at,
        expires_at=consumed.expires_at,
        requested_by=approval.requested_by,
        proposal_version=consumed.proposal_version,
        status=consumed.status,
        decided_by=consumed.decided_by,
        decided_at=consumed.decided_at,
    )
    assert restored == consumed


@pytest.mark.anyio
@pytest.mark.parametrize("offset", [-1, 0, 1])
async def test_final_dispatch_rechecks_named_stock_minimum(settings: Settings, offset: int) -> None:
    item, approval = approved_fixture(settings)
    context = Context(stock=settings.MIN_STOCK_UNITS_TO_ADVERTISE)
    publisher, _, gateway, _ = service(settings, item, approval, context=context)
    now = datetime.now(UTC)
    prepared = await publisher.prepare(
        seller_id=item.seller_id,
        actor_id=uuid4(),
        draft_id=item.draft_id,
        idempotency_key="audit-stock",
        now=now,
    )
    await publisher.claim(
        seller_id=item.seller_id, execution_id=prepared.execution.execution_id, now=now
    )
    context.stock = settings.MIN_STOCK_UNITS_TO_ADVERTISE + offset
    result = await publisher.dispatch(
        seller_id=item.seller_id, execution_id=prepared.execution.execution_id, now=now
    )
    expected = ExecutionStatus.FAILED if offset < 0 else ExecutionStatus.PUBLISHED
    assert result.status is expected
    assert len(gateway.calls) == (0 if offset < 0 else 1)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "failure_at", ["prepare", "commit1", "claim", "commit2", "dispatch", "commit3"]
)
async def test_publication_exception_in_every_phase_is_counted_once(
    settings: Settings, failure_at: str
) -> None:
    item, approval = approved_fixture(settings)
    publisher, _, _, _ = service(settings, item, approval)
    now = datetime.now(UTC)
    prepared = await publisher.prepare(
        seller_id=item.seller_id,
        actor_id=uuid4(),
        draft_id=item.draft_id,
        idempotency_key="audit-metric",
        now=now,
    )

    class BrokenService:
        async def prepare(self, **kwargs: object) -> PublicationPreparation:
            if failure_at == "prepare":
                raise RuntimeError("synthetic failure")
            return prepared

        async def claim(self, **kwargs: object) -> PublicationClaim:
            if failure_at == "claim":
                raise RuntimeError("synthetic failure")
            return PublicationClaim(prepared.execution, claimed=True)

        async def dispatch(self, **kwargs: object) -> object:
            if failure_at == "dispatch":
                raise RuntimeError("synthetic failure")
            return prepared.execution

    class BrokenSession:
        commits = 0

        async def commit(self) -> None:
            self.commits += 1
            if failure_at == f"commit{self.commits}":
                raise RuntimeError("synthetic failure")

    from types import SimpleNamespace

    before = PUBLICATION_ATTEMPTS.labels("failure")._value.get()
    with pytest.raises(RuntimeError, match="synthetic failure"):
        await publish(
            draft_id=item.draft_id,
            context=cast(Any, SimpleNamespace(seller_id=item.seller_id)),
            principal=cast(Any, SimpleNamespace(user_id=uuid4())),
            _=None,
            service=cast(Any, BrokenService()),
            session=cast(Any, BrokenSession()),
            response=Response(),
            idempotency_key="audit-metric",
        )
    assert PUBLICATION_ATTEMPTS.labels("failure")._value.get() - before == 1
