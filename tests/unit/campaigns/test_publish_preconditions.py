"""P12 policy, exact-payload, and paused-publication state tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any, cast
from uuid import UUID, uuid4

import pytest

from marketing_ai.ai.schemas import CampaignProposal
from marketing_ai.application.campaigns.publish import PublishCampaign
from marketing_ai.application.proposals.request_approval import (
    ProposalApprovalPolicy,
    material_execution_payload,
)
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.entities import (
    ApprovalRequest,
    CampaignExecution,
    IdempotencyRecord,
)
from marketing_ai.domain.advertising.enums import (
    ApprovalStatus,
    CallToAction,
    CampaignObjective,
    ExecutionStatus,
)
from marketing_ai.domain.advertising.meta_gateway import (
    MetaPausedCampaign,
    MetaPausedCampaignRequest,
)
from marketing_ai.domain.advertising.policies import AdvertisingPolicyConfig, execution_payload_hash
from marketing_ai.domain.advertising.value_objects import Money
from tests.support.controls import AllowedWrites


def config(settings: Settings) -> AdvertisingPolicyConfig:
    currency = settings.PLATFORM_CURRENCY
    return AdvertisingPolicyConfig(
        PLATFORM_CURRENCY=currency,
        MIN_DAILY_BUDGET_MAD=Money.from_decimal(settings.MIN_DAILY_BUDGET_MAD, currency),
        MAX_DAILY_BUDGET_MAD=Money.from_decimal(settings.MAX_DAILY_BUDGET_MAD, currency),
        MAX_DAILY_BUDGET_PER_SELLER_MAD=Money.from_decimal(
            settings.MAX_DAILY_BUDGET_PER_SELLER_MAD, currency
        ),
        MIN_STOCK_UNITS_TO_ADVERTISE=settings.MIN_STOCK_UNITS_TO_ADVERTISE,
        MIN_GROSS_MARGIN_PCT=settings.MIN_GROSS_MARGIN_PCT,
        MAX_ACCEPTABLE_CANCELLATION_RATE_PCT=settings.MAX_ACCEPTABLE_CANCELLATION_RATE_PCT,
        MAX_ACCEPTABLE_RETURN_RATE_PCT=settings.MAX_ACCEPTABLE_RETURN_RATE_PCT,
        MIN_ORDERS_FOR_RATE_CONFIDENCE=settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
        APPROVAL_PAYLOAD_TTL_MINUTES=settings.APPROVAL_PAYLOAD_TTL_MINUTES,
    )


def proposal(creative_id: UUID, budget_centimes: int) -> dict[str, object]:
    return CampaignProposal.model_validate(
        {
            "objective": CampaignObjective.SALES,
            "daily_budget_centimes": budget_centimes,
            "currency": "MAD",
            "targeting": {"locations": ["MA"]},
            "creative_id": creative_id,
            "headline": "Useful value",
            "primary_text": "Discover the product.",
            "call_to_action": CallToAction.SHOP_NOW,
            "explanation": "Authoritative catalog facts.",
            "evidence": ["catalog"],
            "prompt_version": "p10",
            "model_version": "test",
        }
    ).model_dump(mode="json")


class Drafts:
    def __init__(self, item: SimpleNamespace) -> None:
        self.item = item

    async def get(self, *, seller_id: UUID, draft_id: UUID, **kwargs: object) -> object | None:
        return (
            self.item
            if seller_id == self.item.seller_id and draft_id == self.item.draft_id
            else None
        )

    async def reserved_budget_centimes(
        self, *, seller_id: UUID, excluding_draft_id: UUID | None = None
    ) -> int:
        return 0

    async def set_publication_status(
        self,
        *,
        seller_id: UUID,
        draft_id: UUID,
        expected_version: int,
        status: str,
        now: datetime,
    ) -> object:
        if (
            seller_id != self.item.seller_id
            or draft_id != self.item.draft_id
            or expected_version != self.item.version
        ):
            raise RuntimeError
        self.item.status = status
        self.item.version += 1
        return self.item


class Approvals:
    def __init__(self, item: ApprovalRequest) -> None:
        self.item = item

    async def get(
        self, *, seller_id: UUID, approval_id: UUID, **kwargs: object
    ) -> ApprovalRequest | None:
        return (
            self.item
            if seller_id == self.item.seller_id and approval_id == self.item.approval_id
            else None
        )

    async def get_for_payload(self, **kwargs: object) -> ApprovalRequest | None:
        if (
            kwargs["seller_id"] == self.item.seller_id
            and kwargs["draft_id"] == self.item.campaign_id
            and kwargs["proposal_version"] == self.item.proposal_version
            and kwargs["payload_hash"] == self.item.payload_hash
        ):
            return self.item
        return None

    async def save(self, request: ApprovalRequest) -> ApprovalRequest:
        self.item = request
        return request


class Executions:
    def __init__(self) -> None:
        self.items: dict[UUID, CampaignExecution] = {}

    async def get(
        self, *, seller_id: UUID, execution_id: UUID, **kwargs: object
    ) -> CampaignExecution | None:
        value = self.items.get(execution_id)
        return value if value is not None and value.seller_id == seller_id else None

    async def create(self, execution: CampaignExecution) -> CampaignExecution:
        self.items[execution.execution_id] = execution
        return execution

    async def delete(self, *, seller_id: UUID, execution_id: UUID) -> None:
        self.items.pop(execution_id, None)

    async def save(self, execution: CampaignExecution) -> CampaignExecution:
        self.items[execution.execution_id] = execution
        return execution


class Idempotency:
    def __init__(self) -> None:
        self.items: dict[tuple[UUID, str], IdempotencyRecord] = {}

    async def get(self, *, seller_id: UUID, key: str) -> IdempotencyRecord | None:
        return self.items.get((seller_id, key))

    async def create(self, record: IdempotencyRecord) -> IdempotencyRecord:
        return self.items.setdefault((record.seller_id, record.key), record)

    async def delete_if_expired(self, *, seller_id: UUID, key: str, now: datetime) -> bool:
        record = self.items.get((seller_id, key))
        if record is not None and record.expires_at <= now:
            del self.items[(seller_id, key)]
            return True
        return False


class ConflictingIdempotencyRace:
    """Simulate another transaction winning the unique key with another payload."""

    def __init__(self, record: IdempotencyRecord) -> None:
        self.record = record

    async def get(self, *, seller_id: UUID, key: str) -> IdempotencyRecord | None:
        del seller_id, key
        return None

    async def create(self, record: IdempotencyRecord) -> IdempotencyRecord:
        del record
        return self.record

    async def delete_if_expired(self, *, seller_id: UUID, key: str, now: datetime) -> bool:
        del seller_id, key, now
        return False


class References:
    async def validate(self, **kwargs: object) -> None:
        return None


class Context:
    def __init__(self, *, stock: int) -> None:
        self.stock = stock

    async def load(self, *, seller_id: UUID, product_id: UUID, creative_id: UUID) -> object:
        return SimpleNamespace(
            seller_id=seller_id,
            product=SimpleNamespace(product_id=product_id, seller_id=seller_id),
            creative=SimpleNamespace(
                creative_id=creative_id, seller_id=seller_id, status="APPROVED"
            ),
            inventory=SimpleNamespace(
                product_id=product_id, seller_id=seller_id, available_units=self.stock
            ),
        )


class Connections:
    async def get_connected_for_ad_account(self, **kwargs: object) -> object:
        return SimpleNamespace(credential_reference="opaque-reference")


class Gateway:
    def __init__(self, result: MetaPausedCampaign | None = None) -> None:
        self.calls: list[MetaPausedCampaignRequest] = []
        self.result = result or MetaPausedCampaign(
            external_account_id="act_123",
            external_campaign_id="campaign_1",
            external_ad_set_id="adset_1",
            external_creative_id="creative_1",
            external_ad_id="ad_1",
            status="PAUSED",
        )

    async def create_paused_campaign(
        self, *, request: MetaPausedCampaignRequest, **kwargs: object
    ) -> MetaPausedCampaign:
        self.calls.append(request)
        return self.result


def approved_fixture(
    settings: Settings, *, stock: int = 20
) -> tuple[SimpleNamespace, ApprovalRequest]:
    now = datetime.now(UTC)
    seller_id, creative_id = uuid4(), uuid4()
    item = SimpleNamespace(
        draft_id=uuid4(),
        seller_id=seller_id,
        product_id=uuid4(),
        creative_id=creative_id,
        ad_account_id="act_123",
        goal="SALES",
        budget_centimes=settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
        instructions="",
        status="APPROVED",
        version=3,
        ai_proposal=proposal(creative_id, settings.money_centimes("MIN_DAILY_BUDGET_MAD")),
    )
    pending = ApprovalRequest(
        approval_id=uuid4(),
        seller_id=seller_id,
        campaign_id=item.draft_id,
        payload_hash=execution_payload_hash(material_execution_payload(item)),
        requested_at=now,
        expires_at=now + timedelta(minutes=settings.APPROVAL_PAYLOAD_TTL_MINUTES),
        requested_by=uuid4(),
        proposal_version=1,
    )
    approved = pending._decide(approver_id=uuid4(), approved=True, decided_at=now)
    return item, approved


def service(
    settings: Settings,
    item: SimpleNamespace,
    approval: ApprovalRequest,
    *,
    stock: int = 20,
    gateway: Gateway | None = None,
    context: Context | None = None,
    idempotency: Any | None = None,
) -> tuple[PublishCampaign, Executions, Gateway, Approvals]:
    drafts, approvals, executions = Drafts(item), Approvals(approval), Executions()
    current_gateway = Gateway() if gateway is None else gateway
    current_context = Context(stock=stock) if context is None else context
    policy = ProposalApprovalPolicy(
        proposals=cast(Any, drafts),
        references=References(),
        context_loader=current_context,
        config=config(settings),
    )
    return (
        PublishCampaign(
            drafts=cast(Any, drafts),
            approvals=cast(Any, approvals),
            executions=cast(Any, executions),
            idempotency=cast(Any, Idempotency() if idempotency is None else idempotency),
            connections=cast(Any, Connections()),
            policy=policy,
            gateway=cast(Any, current_gateway),
            idempotency_ttl_hours=settings.IDEMPOTENCY_KEY_TTL_HOURS,
            writes=AllowedWrites(),
        ),
        executions,
        current_gateway,
        approvals,
    )


@pytest.mark.anyio
async def test_publication_rechecks_stock_before_meta_write(settings: Settings) -> None:
    item, approval = approved_fixture(settings)
    publisher, executions, gateway, _ = service(settings, item, approval, stock=0)
    with pytest.raises(ApplicationError) as raised:
        await publisher.prepare(
            seller_id=item.seller_id,
            actor_id=uuid4(),
            draft_id=item.draft_id,
            idempotency_key="publish-key",
            now=datetime.now(UTC),
        )
    assert raised.value.code is ErrorCode.VALIDATION_FAILED
    assert not executions.items and not gateway.calls and item.status == "APPROVED"


@pytest.mark.anyio
async def test_publish_pauses_meta_campaign_and_consumes_exact_approval(settings: Settings) -> None:
    item, approval = approved_fixture(settings)
    publisher, _, gateway, approvals = service(settings, item, approval)
    now = datetime.now(UTC)
    prepared = await publisher.prepare(
        seller_id=item.seller_id,
        actor_id=uuid4(),
        draft_id=item.draft_id,
        idempotency_key="publish-key",
        now=now,
    )
    assert prepared.created and prepared.execution.status is ExecutionStatus.PENDING
    assert item.status == "EXECUTING"
    claimed = await publisher.claim(
        seller_id=item.seller_id, execution_id=prepared.execution.execution_id, now=now
    )
    result = await publisher.dispatch(
        seller_id=item.seller_id, execution_id=claimed.execution.execution_id, now=now
    )
    assert result.status is ExecutionStatus.PUBLISHED
    assert result.external_campaign_id == "campaign_1"
    assert item.status == "PUBLISHED" and approvals.item.status is ApprovalStatus.CONSUMED
    assert len(gateway.calls) == 1
    assert gateway.calls[0].idempotency_key == "publish-key"
    assert gateway.calls[0].daily_budget_centimes == item.budget_centimes


@pytest.mark.anyio
async def test_material_tampering_after_preparation_fails_closed_without_meta_write(
    settings: Settings,
) -> None:
    item, approval = approved_fixture(settings)
    publisher, _, gateway, approvals = service(settings, item, approval)
    now = datetime.now(UTC)
    prepared = await publisher.prepare(
        seller_id=item.seller_id,
        actor_id=uuid4(),
        draft_id=item.draft_id,
        idempotency_key="publish-key",
        now=now,
    )
    await publisher.claim(
        seller_id=item.seller_id, execution_id=prepared.execution.execution_id, now=now
    )
    item.ai_proposal = item.ai_proposal | {"headline": "Changed after approval"}
    result = await publisher.dispatch(
        seller_id=item.seller_id, execution_id=prepared.execution.execution_id, now=now
    )
    assert result.status is ExecutionStatus.FAILED
    assert result.failure_code == ErrorCode.STATE_CONFLICT.value
    assert not gateway.calls and item.status == "FAILED"
    assert approvals.item.status is ApprovalStatus.CONSUMED


@pytest.mark.anyio
async def test_partial_external_success_requires_reconciliation(settings: Settings) -> None:
    item, approval = approved_fixture(settings)
    partial = Gateway(
        MetaPausedCampaign(
            external_account_id="act_123",
            external_campaign_id="campaign_1",
            external_ad_set_id=None,
            external_creative_id=None,
            external_ad_id=None,
            status="PARTIAL",
        )
    )
    publisher, _, _, approvals = service(settings, item, approval, gateway=partial)
    now = datetime.now(UTC)
    prepared = await publisher.prepare(
        seller_id=item.seller_id,
        actor_id=uuid4(),
        draft_id=item.draft_id,
        idempotency_key="publish-key",
        now=now,
    )
    await publisher.claim(
        seller_id=item.seller_id, execution_id=prepared.execution.execution_id, now=now
    )
    result = await publisher.dispatch(
        seller_id=item.seller_id, execution_id=prepared.execution.execution_id, now=now
    )
    assert result.status is ExecutionStatus.RECONCILIATION_REQUIRED
    assert result.external_campaign_id == "campaign_1"
    assert result.failure_code == "PARTIAL_EXTERNAL_SUCCESS"
    assert item.status == "RECONCILIATION_REQUIRED"
    assert approvals.item.status is ApprovalStatus.CONSUMED


@pytest.mark.anyio
async def test_stock_change_after_preparation_blocks_meta_write(settings: Settings) -> None:
    item, approval = approved_fixture(settings)
    context = Context(stock=20)
    publisher, _, gateway, _ = service(settings, item, approval, context=context)
    now = datetime.now(UTC)
    prepared = await publisher.prepare(
        seller_id=item.seller_id,
        actor_id=uuid4(),
        draft_id=item.draft_id,
        idempotency_key="publish-key",
        now=now,
    )
    await publisher.claim(
        seller_id=item.seller_id, execution_id=prepared.execution.execution_id, now=now
    )
    context.stock = 0
    result = await publisher.dispatch(
        seller_id=item.seller_id, execution_id=prepared.execution.execution_id, now=now
    )
    assert result.status is ExecutionStatus.FAILED
    assert result.failure_code == ErrorCode.VALIDATION_FAILED.value
    assert not gateway.calls and item.status == "FAILED"


@pytest.mark.anyio
async def test_duplicate_preparation_returns_the_same_execution(settings: Settings) -> None:
    item, approval = approved_fixture(settings)
    publisher, executions, gateway, _ = service(settings, item, approval)
    now, actor_id = datetime.now(UTC), uuid4()
    first = await publisher.prepare(
        seller_id=item.seller_id,
        actor_id=actor_id,
        draft_id=item.draft_id,
        idempotency_key="publish-key",
        now=now,
    )
    repeated = await publisher.prepare(
        seller_id=item.seller_id,
        actor_id=actor_id,
        draft_id=item.draft_id,
        idempotency_key="publish-key",
        now=now + timedelta(seconds=1),
    )
    assert first.created and not repeated.created
    assert first.execution.execution_id == repeated.execution.execution_id
    assert len(executions.items) == 1 and item.status == "EXECUTING"
    assert not gateway.calls


@pytest.mark.anyio
async def test_concurrent_conflicting_idempotency_key_fails_closed(settings: Settings) -> None:
    item, approval = approved_fixture(settings)
    now, actor_id = datetime.now(UTC), uuid4()
    conflicting_payload = execution_payload_hash({"different": "payload"})
    existing_execution = CampaignExecution(
        execution_id=uuid4(),
        seller_id=item.seller_id,
        campaign_id=uuid4(),
        approval_id=uuid4(),
        idempotency_key="publish-key",
        payload_hash=conflicting_payload,
        requested_by=actor_id,
        requested_at=now,
        updated_at=now,
    )
    winning_record = IdempotencyRecord(
        seller_id=item.seller_id,
        key="publish-key",
        payload_hash=conflicting_payload,
        execution_id=existing_execution.execution_id,
        created_at=now,
        expires_at=now + timedelta(hours=settings.IDEMPOTENCY_KEY_TTL_HOURS),
    )
    publisher, executions, gateway, _ = service(
        settings,
        item,
        approval,
        idempotency=ConflictingIdempotencyRace(winning_record),
    )
    executions.items[existing_execution.execution_id] = existing_execution

    with pytest.raises(ApplicationError) as raised:
        await publisher.prepare(
            seller_id=item.seller_id,
            actor_id=actor_id,
            draft_id=item.draft_id,
            idempotency_key="publish-key",
            now=now,
        )

    assert raised.value.code is ErrorCode.STATE_CONFLICT
    assert executions.items == {existing_execution.execution_id: existing_execution}
    assert item.status == "APPROVED" and not gateway.calls


@pytest.mark.anyio
async def test_expired_approval_blocks_preparation_before_any_external_write(
    settings: Settings,
) -> None:
    item, approval = approved_fixture(settings)
    publisher, executions, gateway, _ = service(settings, item, approval)

    with pytest.raises(ApplicationError) as raised:
        await publisher.prepare(
            seller_id=item.seller_id,
            actor_id=uuid4(),
            draft_id=item.draft_id,
            idempotency_key="publish-key",
            now=approval.expires_at + timedelta(seconds=1),
        )

    assert raised.value.code is ErrorCode.STATE_CONFLICT
    assert not executions.items and not gateway.calls and item.status == "APPROVED"


@pytest.mark.anyio
@pytest.mark.parametrize("idempotency_key", ("", " ", "x" * 256))
async def test_prepare_rejects_invalid_idempotency_key_boundaries(
    settings: Settings, idempotency_key: str
) -> None:
    item, approval = approved_fixture(settings)
    publisher, executions, gateway, _ = service(settings, item, approval)

    with pytest.raises(ApplicationError) as raised:
        await publisher.prepare(
            seller_id=item.seller_id,
            actor_id=uuid4(),
            draft_id=item.draft_id,
            idempotency_key=idempotency_key,
            now=datetime.now(UTC),
        )

    assert raised.value.code is ErrorCode.VALIDATION_FAILED
    assert not executions.items and not gateway.calls and item.status == "APPROVED"


class TimeoutGateway(Gateway):
    async def create_paused_campaign(
        self, *, request: MetaPausedCampaignRequest, **kwargs: object
    ) -> MetaPausedCampaign:
        del request, kwargs
        raise ApplicationError(ErrorCode.UPSTREAM_TIMEOUT)


@pytest.mark.anyio
async def test_ambiguous_timeout_keeps_approval_for_reconciliation(settings: Settings) -> None:
    item, approval = approved_fixture(settings)
    publisher, _, gateway, approvals = service(settings, item, approval, gateway=TimeoutGateway())
    now = datetime.now(UTC)
    prepared = await publisher.prepare(
        seller_id=item.seller_id,
        actor_id=uuid4(),
        draft_id=item.draft_id,
        idempotency_key="publish-key",
        now=now,
    )
    await publisher.claim(
        seller_id=item.seller_id, execution_id=prepared.execution.execution_id, now=now
    )
    result = await publisher.dispatch(
        seller_id=item.seller_id, execution_id=prepared.execution.execution_id, now=now
    )

    assert result.status is ExecutionStatus.RECONCILIATION_REQUIRED
    assert result.failure_code == ErrorCode.UPSTREAM_TIMEOUT.value
    assert item.status == "RECONCILIATION_REQUIRED"
    assert approvals.item.status is ApprovalStatus.APPROVED
    assert not gateway.calls
