"""P14 tenant-isolation and deterministic-action security tests."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from marketing_ai.application.campaigns.pause import PauseCampaign
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.entities import CampaignExecution
from marketing_ai.domain.advertising.enums import ExecutionStatus
from marketing_ai.domain.advertising.meta_gateway import MetaCampaignStatus
from marketing_ai.domain.advertising.policies import execution_payload_hash
from tests.support.controls import AllowedWrites


@dataclass
class Draft:
    draft_id: UUID
    seller_id: UUID
    product_id: UUID
    ad_account_id: str
    status: str
    version: int
    created_at: datetime
    updated_at: datetime


class Drafts:
    def __init__(self, draft: Draft) -> None:
        self.draft = draft

    async def get(self, *, seller_id: UUID, draft_id: UUID, **_: object) -> Draft | None:
        if seller_id == self.draft.seller_id and draft_id == self.draft.draft_id:
            return self.draft
        return None

    async def set_publication_status(self, *, status: str, now: datetime, **_: object) -> Draft:
        self.draft.status = status
        self.draft.version += 1
        self.draft.updated_at = now
        return self.draft


class Executions:
    def __init__(self, execution: CampaignExecution) -> None:
        self.execution = execution

    async def get_latest_for_campaign(
        self, *, seller_id: UUID, campaign_id: UUID, **_: object
    ) -> CampaignExecution | None:
        if seller_id == self.execution.seller_id and campaign_id == self.execution.campaign_id:
            return self.execution
        return None

    async def save(self, execution: CampaignExecution) -> CampaignExecution:
        self.execution = execution
        return execution


@dataclass
class Connection:
    credential_reference: str | None


class Connections:
    async def get_connected_for_ad_account(
        self, *, seller_id: UUID, external_account_id: str, now: datetime
    ) -> Connection | None:
        del seller_id, external_account_id, now
        return Connection("opaque-reference")


class Gateway:
    def __init__(self, *, error: ApplicationError | None = None) -> None:
        self.error = error
        self.pause_calls = 0

    async def pause_campaign(self, **kwargs: object) -> MetaCampaignStatus:
        self.pause_calls += 1
        if self.error is not None:
            raise self.error
        return MetaCampaignStatus(
            external_account_id=str(kwargs["external_account_id"]),
            external_campaign_id=str(kwargs["external_campaign_id"]),
            status="PAUSED",
        )

    async def resume_campaign(self, **_: object) -> MetaCampaignStatus:
        raise AssertionError("resume should not be called by pause")


def setup(*, gateway: Gateway) -> tuple[PauseCampaign, Draft, Executions, Gateway]:
    now = datetime.now(UTC)
    seller_id, campaign_id = uuid4(), uuid4()
    draft = Draft(campaign_id, seller_id, uuid4(), "act_123", "PUBLISHED", 1, now, now)
    execution = CampaignExecution(
        execution_id=uuid4(),
        seller_id=seller_id,
        campaign_id=campaign_id,
        approval_id=uuid4(),
        idempotency_key="publication-key",
        payload_hash=execution_payload_hash({"campaign": str(campaign_id)}),
        requested_by=uuid4(),
        requested_at=now,
        status=ExecutionStatus.PUBLISHED,
        updated_at=now,
        external_campaign_id="campaign_123",
        external_ad_set_id="adset_123",
        external_creative_id="creative_123",
        external_ad_id="ad_123",
        external_status="ACTIVE",
    )
    executions = Executions(execution)
    return (
        PauseCampaign(
            drafts=Drafts(draft),
            executions=executions,
            connections=Connections(),
            gateway=gateway,  # type: ignore[arg-type]
            writes=AllowedWrites(),
        ),
        draft,
        executions,
        gateway,
    )


@pytest.mark.anyio
async def test_pause_hides_foreign_campaign_and_never_calls_meta() -> None:
    service, draft, _, gateway = setup(gateway=Gateway())

    with pytest.raises(ApplicationError) as raised:
        await service.execute(
            seller_id=uuid4(),
            actor_id=uuid4(),
            campaign_id=draft.draft_id,
            idempotency_key="pause-key",
            now=datetime.now(UTC),
        )

    assert raised.value.code is ErrorCode.RESOURCE_NOT_FOUND
    assert gateway.pause_calls == 0


@pytest.mark.anyio
async def test_pause_is_idempotent_and_ambiguous_failure_requires_reconciliation() -> None:
    service, draft, executions, gateway = setup(gateway=Gateway())
    actor_id = uuid4()

    changed = await service.execute(
        seller_id=draft.seller_id,
        actor_id=actor_id,
        campaign_id=draft.draft_id,
        idempotency_key="pause-key",
        now=datetime.now(UTC),
    )
    replay = await service.execute(
        seller_id=draft.seller_id,
        actor_id=actor_id,
        campaign_id=draft.draft_id,
        idempotency_key="pause-key",
        now=datetime.now(UTC),
    )
    assert changed.changed is True and replay.changed is False
    assert gateway.pause_calls == 1 and executions.execution.external_status == "PAUSED"

    uncertain_service, uncertain_draft, uncertain_executions, uncertain_gateway = setup(
        gateway=Gateway(error=ApplicationError(ErrorCode.UPSTREAM_TIMEOUT))
    )
    uncertain = await uncertain_service.execute(
        seller_id=uncertain_draft.seller_id,
        actor_id=uuid4(),
        campaign_id=uncertain_draft.draft_id,
        idempotency_key="pause-uncertain",
        now=datetime.now(UTC),
    )
    assert uncertain.changed is False and uncertain.is_uncertain
    assert uncertain_executions.execution.status is ExecutionStatus.PUBLISHED
    assert uncertain_executions.execution.failure_code == "PAUSE_UPSTREAM_TIMEOUT"
    assert uncertain_draft.status == "PUBLISHED"
    assert uncertain_gateway.pause_calls == 1


@pytest.mark.anyio
async def test_action_locks_execution_before_draft_to_match_reconciliation_order() -> None:
    now = datetime.now(UTC)
    seller_id, campaign_id = uuid4(), uuid4()
    draft = Draft(campaign_id, seller_id, uuid4(), "act_123", "PUBLISHED", 1, now, now)
    execution = CampaignExecution(
        execution_id=uuid4(),
        seller_id=seller_id,
        campaign_id=campaign_id,
        approval_id=uuid4(),
        idempotency_key="publication-key",
        payload_hash=execution_payload_hash({"campaign": str(campaign_id)}),
        requested_by=uuid4(),
        requested_at=now,
        status=ExecutionStatus.PUBLISHED,
        updated_at=now,
        external_campaign_id="campaign_123",
        external_ad_set_id="adset_123",
        external_creative_id="creative_123",
        external_ad_id="ad_123",
        external_status="ACTIVE",
    )
    order: list[str] = []

    class OrderedDrafts(Drafts):
        async def get(self, *, seller_id: UUID, draft_id: UUID, **kwargs: object) -> Draft | None:
            del kwargs
            order.append("draft")
            return await super().get(seller_id=seller_id, draft_id=draft_id)

    class OrderedExecutions(Executions):
        async def get_latest_for_campaign(
            self, *, seller_id: UUID, campaign_id: UUID, **kwargs: object
        ) -> CampaignExecution | None:
            del kwargs
            order.append("execution")
            return await super().get_latest_for_campaign(
                seller_id=seller_id, campaign_id=campaign_id
            )

    service = PauseCampaign(
        drafts=OrderedDrafts(draft),
        executions=OrderedExecutions(execution),
        connections=Connections(),
        gateway=Gateway(),  # type: ignore[arg-type]
        writes=AllowedWrites(),
    )
    await service.execute(
        seller_id=seller_id,
        actor_id=uuid4(),
        campaign_id=campaign_id,
        idempotency_key="pause-key",
        now=now,
    )

    assert order[:2] == ["execution", "draft"]


@pytest.mark.anyio
async def test_action_reports_existing_publication_uncertainty_without_calling_meta() -> None:
    service, draft, executions, gateway = setup(gateway=Gateway())
    draft.status = "RECONCILIATION_REQUIRED"
    executions.execution = CampaignExecution(
        **{
            **executions.execution.__dict__,
            "status": ExecutionStatus.RECONCILIATION_REQUIRED,
            "failure_code": ErrorCode.UPSTREAM_TIMEOUT.value,
        }
    )

    result = await service.execute(
        seller_id=draft.seller_id,
        actor_id=uuid4(),
        campaign_id=draft.draft_id,
        idempotency_key="pause-key",
        now=datetime.now(UTC),
    )

    assert result.changed is False and result.is_uncertain
    assert result.campaign.status.value == "RECONCILIATION_REQUIRED"
    assert gateway.pause_calls == 0


@pytest.mark.anyio
async def test_rate_limit_does_not_change_campaign_state_or_mark_ambiguity() -> None:
    service, draft, executions, gateway = setup(
        gateway=Gateway(error=ApplicationError(ErrorCode.RATE_LIMITED))
    )

    with pytest.raises(ApplicationError) as raised:
        await service.execute(
            seller_id=draft.seller_id,
            actor_id=uuid4(),
            campaign_id=draft.draft_id,
            idempotency_key="pause-key",
            now=datetime.now(UTC),
        )

    assert raised.value.code is ErrorCode.RATE_LIMITED
    assert executions.execution.status is ExecutionStatus.PUBLISHED
    assert executions.execution.failure_code is None
    assert gateway.pause_calls == 1
