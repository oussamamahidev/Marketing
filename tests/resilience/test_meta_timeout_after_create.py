"""P13 recovery tests for outcomes that are uncertain at the Meta write boundary."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any, cast
from uuid import UUID, uuid4

import pytest

from marketing_ai.ai.schemas import CampaignProposal
from marketing_ai.application.campaigns.reconcile import ReconcileCampaign, ReconciliationResult
from marketing_ai.application.proposals.request_approval import (
    ProposalApprovalPolicy,
    material_execution_payload,
)
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.entities import ApprovalRequest, CampaignExecution
from marketing_ai.domain.advertising.enums import (
    ApprovalStatus,
    CallToAction,
    CampaignObjective,
    ExecutionStatus,
    ExternalFailureCategory,
)
from marketing_ai.domain.advertising.meta_gateway import (
    MetaPausedCampaign,
    MetaPausedCampaignRequest,
)
from marketing_ai.domain.advertising.policies import AdvertisingPolicyConfig, execution_payload_hash
from marketing_ai.domain.advertising.value_objects import Money
from tests.support.controls import AllowedWrites


@dataclass
class Draft:
    draft_id: UUID
    seller_id: UUID
    product_id: UUID
    creative_id: UUID
    ad_account_id: str
    goal: str
    budget_centimes: int
    instructions: str
    status: str
    version: int
    ai_proposal: dict[str, object]


def policy_config(settings: Settings) -> AdvertisingPolicyConfig:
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


def ai_proposal(creative_id: UUID, budget_centimes: int) -> dict[str, object]:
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
            "explanation": "Catalog evidence.",
            "evidence": ["catalog"],
            "prompt_version": "p10",
            "model_version": "test",
        }
    ).model_dump(mode="json")


class Drafts:
    def __init__(self, draft: Draft) -> None:
        self.draft = draft

    async def get(self, *, seller_id: UUID, draft_id: UUID, **_: object) -> Draft | None:
        if seller_id == self.draft.seller_id and draft_id == self.draft.draft_id:
            return self.draft
        return None

    async def set_publication_status(
        self,
        *,
        seller_id: UUID,
        draft_id: UUID,
        expected_version: int,
        status: str,
        now: datetime,
    ) -> Draft:
        del now
        if (
            seller_id != self.draft.seller_id
            or draft_id != self.draft.draft_id
            or expected_version != self.draft.version
        ):
            raise RuntimeError("concurrent draft update")
        self.draft.status = status
        self.draft.version += 1
        return self.draft

    async def reserved_budget_centimes(
        self, *, seller_id: UUID, excluding_draft_id: UUID | None = None
    ) -> int:
        del seller_id, excluding_draft_id
        return 0


class Executions:
    def __init__(self, execution: CampaignExecution) -> None:
        self.execution = execution

    async def get(
        self, *, seller_id: UUID, execution_id: UUID, **_: object
    ) -> CampaignExecution | None:
        if seller_id == self.execution.seller_id and execution_id == self.execution.execution_id:
            return self.execution
        return None

    async def save(self, execution: CampaignExecution) -> CampaignExecution:
        self.execution = execution
        return execution


class Approvals:
    def __init__(self, approval: ApprovalRequest) -> None:
        self.approval = approval

    async def get(
        self, *, seller_id: UUID, approval_id: UUID, **_: object
    ) -> ApprovalRequest | None:
        if seller_id == self.approval.seller_id and approval_id == self.approval.approval_id:
            return self.approval
        return None

    async def save(self, approval: ApprovalRequest) -> ApprovalRequest:
        self.approval = approval
        return approval


class References:
    async def validate(self, **_: object) -> None:
        return None


class Context:
    async def load(self, *, seller_id: UUID, product_id: UUID, creative_id: UUID) -> object:
        return SimpleNamespace(
            seller_id=seller_id,
            product=SimpleNamespace(product_id=product_id, seller_id=seller_id),
            creative=SimpleNamespace(
                creative_id=creative_id, seller_id=seller_id, status="APPROVED"
            ),
            inventory=SimpleNamespace(
                product_id=product_id, seller_id=seller_id, available_units=20
            ),
        )


class Connections:
    async def get_connected_for_ad_account(self, **_: object) -> object:
        return SimpleNamespace(credential_reference="opaque-reference")


class Gateway:
    def __init__(
        self,
        *,
        observed: MetaPausedCampaign | None = None,
        lookup_error: ApplicationError | None = None,
    ) -> None:
        self.observed = observed
        self.lookup_error = lookup_error
        self.find_calls = 0
        self.create_calls: list[MetaPausedCampaignRequest] = []

    async def find_paused_campaign(self, **_: object) -> MetaPausedCampaign | None:
        self.find_calls += 1
        if self.lookup_error is not None:
            raise self.lookup_error
        return self.observed

    async def create_paused_campaign(
        self, *, request: MetaPausedCampaignRequest, **_: object
    ) -> MetaPausedCampaign:
        self.create_calls.append(request)
        return MetaPausedCampaign(
            external_account_id=request.external_account_id,
            external_campaign_id="campaign_1",
            external_ad_set_id="adset_1",
            external_creative_id="creative_1",
            external_ad_id="ad_1",
            status="PAUSED",
        )


def complete_campaign() -> MetaPausedCampaign:
    return MetaPausedCampaign(
        external_account_id="act_123",
        external_campaign_id="campaign_1",
        external_ad_set_id="adset_1",
        external_creative_id="creative_1",
        external_ad_id="ad_1",
        status="PAUSED",
    )


def build_service(
    settings: Settings, *, gateway: Gateway
) -> tuple[ReconcileCampaign, Draft, Executions, Approvals, Gateway]:
    now = datetime.now(UTC)
    seller_id, creative_id = uuid4(), uuid4()
    draft = Draft(
        draft_id=uuid4(),
        seller_id=seller_id,
        product_id=uuid4(),
        creative_id=creative_id,
        ad_account_id="act_123",
        goal="SALES",
        budget_centimes=settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
        instructions="",
        status="RECONCILIATION_REQUIRED",
        version=5,
        ai_proposal=ai_proposal(creative_id, settings.money_centimes("MIN_DAILY_BUDGET_MAD")),
    )
    pending = ApprovalRequest(
        approval_id=uuid4(),
        seller_id=seller_id,
        campaign_id=draft.draft_id,
        payload_hash=execution_payload_hash(material_execution_payload(cast(Any, draft))),
        requested_at=now,
        expires_at=now + timedelta(minutes=settings.APPROVAL_PAYLOAD_TTL_MINUTES),
        requested_by=uuid4(),
        proposal_version=1,
    )
    approval = pending._decide(approver_id=uuid4(), approved=True, decided_at=now)
    execution = CampaignExecution(
        execution_id=uuid4(),
        seller_id=seller_id,
        campaign_id=draft.draft_id,
        approval_id=approval.approval_id,
        idempotency_key="publish-key",
        payload_hash=approval.payload_hash,
        requested_by=uuid4(),
        requested_at=now,
        status=ExecutionStatus.RECONCILIATION_REQUIRED,
        updated_at=now,
        failure_code=ErrorCode.UPSTREAM_TIMEOUT.value,
    )
    drafts, executions, approvals = Drafts(draft), Executions(execution), Approvals(approval)
    policy = ProposalApprovalPolicy(
        proposals=cast(Any, drafts),
        references=References(),
        context_loader=Context(),
        config=policy_config(settings),
    )
    return (
        ReconcileCampaign(
            executions=cast(Any, executions),
            drafts=cast(Any, drafts),
            approvals=cast(Any, approvals),
            connections=cast(Any, Connections()),
            policy=policy,
            gateway=cast(Any, gateway),
            writes=AllowedWrites(),
        ),
        draft,
        executions,
        approvals,
        gateway,
    )


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("seller_id", "execution_id", "now"),
    (
        (cast(Any, "not-a-uuid"), uuid4(), datetime.now(UTC)),
        (uuid4(), cast(Any, "not-a-uuid"), datetime.now(UTC)),
        (uuid4(), uuid4(), datetime.now()),
    ),
)
async def test_reconciliation_rejects_invalid_identifiers_or_naive_time(
    settings: Settings, seller_id: UUID, execution_id: UUID, now: datetime
) -> None:
    service, _, _, _, gateway = build_service(settings, gateway=Gateway())

    with pytest.raises(ApplicationError) as raised:
        await service.execute(seller_id=seller_id, execution_id=execution_id, now=now)

    assert raised.value.code is ErrorCode.VALIDATION_FAILED
    assert gateway.find_calls == 0 and not gateway.create_calls


@pytest.mark.anyio
async def test_reconciliation_does_not_mutate_terminal_execution(settings: Settings) -> None:
    service, draft, executions, approvals, gateway = build_service(settings, gateway=Gateway())
    executions.execution = replace(executions.execution, status=ExecutionStatus.PUBLISHED)

    result = await service.execute(
        seller_id=draft.seller_id,
        execution_id=executions.execution.execution_id,
        now=datetime.now(UTC),
    )

    assert result.execution.status is ExecutionStatus.PUBLISHED and result.category is None
    assert approvals.approval.status is ApprovalStatus.APPROVED
    assert gateway.find_calls == 0 and not gateway.create_calls


@pytest.mark.anyio
async def test_reconciliation_keeps_approval_for_safe_lookup_failures(
    settings: Settings,
) -> None:
    for code, category in (
        (ErrorCode.DEPENDENCY_UNAVAILABLE, ExternalFailureCategory.SAFE_TO_RETRY_READ),
        (ErrorCode.RATE_LIMITED, ExternalFailureCategory.RATE_LIMITED),
    ):
        service, draft, executions, approvals, gateway = build_service(
            settings, gateway=Gateway(lookup_error=ApplicationError(code))
        )

        result = await service.execute(
            seller_id=draft.seller_id,
            execution_id=executions.execution.execution_id,
            now=datetime.now(UTC),
        )

        assert result.category is category
        assert result.execution.status is ExecutionStatus.RECONCILIATION_REQUIRED
        assert result.execution.failure_code == code.value
        assert approvals.approval.status is ApprovalStatus.APPROVED
        assert gateway.find_calls == 1 and not gateway.create_calls


@pytest.mark.anyio
async def test_reconciliation_hides_another_sellers_execution(settings: Settings) -> None:
    service, _, executions, _, gateway = build_service(settings, gateway=Gateway())

    with pytest.raises(ApplicationError) as raised:
        await service.execute(
            seller_id=uuid4(),
            execution_id=executions.execution.execution_id,
            now=datetime.now(UTC),
        )

    assert raised.value.code is ErrorCode.RESOURCE_NOT_FOUND
    assert gateway.find_calls == 0 and not gateway.create_calls


@pytest.mark.anyio
async def test_timeout_after_external_create_reconciles_one_existing_campaign(
    settings: Settings,
) -> None:
    service, draft, executions, approvals, gateway = build_service(
        settings, gateway=Gateway(observed=complete_campaign())
    )

    result = await service.execute(
        seller_id=draft.seller_id,
        execution_id=executions.execution.execution_id,
        now=datetime.now(UTC),
    )

    assert isinstance(result, ReconciliationResult)
    assert result.category is None and result.execution.status is ExecutionStatus.PUBLISHED
    assert result.execution.external_campaign_id == "campaign_1"
    assert draft.status == "PUBLISHED" and approvals.approval.status is ApprovalStatus.CONSUMED
    assert gateway.find_calls == 1 and not gateway.create_calls


@pytest.mark.anyio
async def test_absent_fingerprint_is_revalidated_then_retried_with_same_key(
    settings: Settings,
) -> None:
    service, draft, executions, approvals, gateway = build_service(settings, gateway=Gateway())

    result = await service.execute(
        seller_id=draft.seller_id,
        execution_id=executions.execution.execution_id,
        now=datetime.now(UTC),
    )

    assert result.category is None and result.execution.status is ExecutionStatus.PUBLISHED
    assert gateway.find_calls == 1 and len(gateway.create_calls) == 1
    assert gateway.create_calls[0].idempotency_key == "publish-key"
    assert draft.status == "PUBLISHED" and approvals.approval.status is ApprovalStatus.CONSUMED


@pytest.mark.anyio
async def test_expired_or_forbidden_meta_credential_never_retries_a_mutation(
    settings: Settings,
) -> None:
    service, draft, executions, approvals, gateway = build_service(
        settings, gateway=Gateway(lookup_error=ApplicationError(ErrorCode.FORBIDDEN))
    )

    result = await service.execute(
        seller_id=draft.seller_id,
        execution_id=executions.execution.execution_id,
        now=datetime.now(UTC),
    )

    assert result.category is ExternalFailureCategory.PERMANENT_AUTHORIZATION
    assert result.execution.status is ExecutionStatus.FAILED
    assert draft.status == "FAILED" and approvals.approval.status is ApprovalStatus.CONSUMED
    assert gateway.find_calls == 1 and not gateway.create_calls


@pytest.mark.anyio
async def test_recovery_refuses_payload_changed_after_human_approval(settings: Settings) -> None:
    service, draft, executions, approvals, gateway = build_service(settings, gateway=Gateway())
    draft.ai_proposal = draft.ai_proposal | {"headline": "Changed after approval"}

    result = await service.execute(
        seller_id=draft.seller_id,
        execution_id=executions.execution.execution_id,
        now=datetime.now(UTC),
    )

    assert result.category is ExternalFailureCategory.PERMANENT_VALIDATION
    assert result.execution.status is ExecutionStatus.FAILED
    assert draft.status == "FAILED" and approvals.approval.status is ApprovalStatus.CONSUMED
    assert gateway.find_calls == 1 and not gateway.create_calls


@pytest.mark.anyio
async def test_partial_lookup_preserves_external_evidence_already_recorded(
    settings: Settings,
) -> None:
    partial = MetaPausedCampaign(
        external_account_id="act_123",
        external_campaign_id=None,
        external_ad_set_id="adset_2",
        external_creative_id=None,
        external_ad_id=None,
        status="PARTIAL",
    )
    service, draft, executions, approvals, _ = build_service(
        settings, gateway=Gateway(observed=partial)
    )
    executions.execution = replace(
        executions.execution,
        external_campaign_id="campaign_1",
        external_ad_set_id="adset_1",
        external_creative_id="creative_1",
        external_ad_id="ad_1",
        external_status="PARTIAL",
    )

    result = await service.execute(
        seller_id=draft.seller_id,
        execution_id=executions.execution.execution_id,
        now=datetime.now(UTC),
    )

    assert result.execution.status is ExecutionStatus.RECONCILIATION_REQUIRED
    assert result.execution.external_campaign_id == "campaign_1"
    assert result.execution.external_ad_set_id == "adset_2"
    assert result.execution.external_creative_id == "creative_1"
    assert result.execution.external_ad_id == "ad_1"
    assert approvals.approval.status is ApprovalStatus.CONSUMED


@pytest.mark.anyio
async def test_concrete_gateway_rejects_malformed_reconciliation_response() -> None:
    from marketing_ai.infrastructure.integrations.meta.gateway import MetaMcpGateway

    class LookupClient:
        async def find_paused_campaign(self, **_: object) -> dict[str, object]:
            return {
                "publication": {
                    "account_id": "act_123",
                    "campaign_id": "campaign_1",
                    "ad_set_id": "adset_1",
                    "creative_id": "creative_1",
                    "status": "PAUSED",
                }
            }

    with pytest.raises(ApplicationError) as raised:
        await MetaMcpGateway(cast(Any, LookupClient())).find_paused_campaign(
            seller_id=uuid4(),
            credential_reference="opaque-reference",
            external_account_id="act_123",
            idempotency_key="publish-key",
        )

    assert raised.value.code is ErrorCode.UPSTREAM_INVALID_RESPONSE


@pytest.mark.anyio
async def test_concrete_gateway_rejects_cross_account_reconciliation_lookup() -> None:
    from marketing_ai.infrastructure.integrations.meta.gateway import MetaMcpGateway

    class LookupClient:
        async def find_paused_campaign(self, **_: object) -> dict[str, object]:
            return {
                "publication": {
                    "account_id": "act_other",
                    "campaign_id": "campaign_1",
                    "ad_set_id": "adset_1",
                    "creative_id": "creative_1",
                    "ad_id": "ad_1",
                    "status": "PAUSED",
                }
            }

    with pytest.raises(ApplicationError) as raised:
        await MetaMcpGateway(cast(Any, LookupClient())).find_paused_campaign(
            seller_id=uuid4(),
            credential_reference="opaque-reference",
            external_account_id="act_123",
            idempotency_key="publish-key",
        )

    assert raised.value.code is ErrorCode.UPSTREAM_INVALID_RESPONSE
