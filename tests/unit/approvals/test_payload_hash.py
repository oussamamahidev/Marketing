"""P11 deterministic material-payload hashing and approval decision tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any, cast
from uuid import UUID, uuid4

import pytest

from marketing_ai.ai.schemas import CampaignProposal
from marketing_ai.application.proposals.decide_approval import DecideApproval
from marketing_ai.application.proposals.request_approval import (
    ProposalApprovalPolicy,
    RequestApproval,
    material_execution_payload,
)
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.entities import ApprovalRequest
from marketing_ai.domain.advertising.enums import (
    ApprovalStatus,
    CallToAction,
    CampaignObjective,
)
from marketing_ai.domain.advertising.policies import (
    AdvertisingPolicyConfig,
    execution_payload_hash,
)
from marketing_ai.domain.advertising.repositories import ApprovalRequestCreation
from marketing_ai.domain.advertising.value_objects import Money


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


def ai_proposal(creative_id: UUID, budget: int) -> dict[str, object]:
    return CampaignProposal.model_validate(
        {
            "objective": CampaignObjective.SALES,
            "daily_budget_centimes": budget,
            "currency": "MAD",
            "targeting": {"locations": ["MA"]},
            "creative_id": creative_id,
            "headline": "Practical value",
            "primary_text": "Discover the product.",
            "call_to_action": CallToAction.SHOP_NOW,
            "explanation": "Catalog evidence.",
            "evidence": ["catalog"],
            "prompt_version": "p10",
            "model_version": "test",
        }
    ).model_dump(mode="json")


def draft(settings: Settings, seller_id: UUID) -> SimpleNamespace:
    creative_id = uuid4()
    return SimpleNamespace(
        draft_id=uuid4(),
        seller_id=seller_id,
        product_id=uuid4(),
        creative_id=creative_id,
        ad_account_id="act_123",
        goal="SALES",
        budget_centimes=settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
        instructions="safe",
        status="DRAFT",
        version=1,
        ai_proposal=ai_proposal(creative_id, settings.money_centimes("MIN_DAILY_BUDGET_MAD")),
    )


class Proposals:
    def __init__(self, item: SimpleNamespace) -> None:
        self.item = item

    async def get(self, *, seller_id: UUID, draft_id: UUID) -> object | None:
        return (
            self.item
            if seller_id == self.item.seller_id and draft_id == self.item.draft_id
            else None
        )

    async def reserved_budget_centimes(
        self, *, seller_id: UUID, excluding_draft_id: UUID | None = None
    ) -> int:
        return 0

    async def set_approval_status(
        self,
        *,
        seller_id: UUID,
        draft_id: UUID,
        expected_version: int,
        status: str,
        now: datetime,
    ) -> object:
        if seller_id != self.item.seller_id or draft_id != self.item.draft_id:
            raise LookupError
        if expected_version != self.item.version:
            raise RuntimeError
        self.item.status, self.item.version = status, self.item.version + 1
        return self.item


class Approvals:
    def __init__(self) -> None:
        self.items: dict[UUID, ApprovalRequest] = {}

    async def get(
        self, *, seller_id: UUID, approval_id: UUID, **kwargs: object
    ) -> ApprovalRequest | None:
        item = self.items.get(approval_id)
        return item if item is not None and item.seller_id == seller_id else None

    async def get_for_payload(self, **kwargs: object) -> ApprovalRequest | None:
        for item in self.items.values():
            if (
                item.seller_id == kwargs["seller_id"]
                and item.campaign_id == kwargs["draft_id"]
                and item.proposal_version == kwargs["proposal_version"]
                and item.payload_hash == kwargs["payload_hash"]
            ):
                return item
        return None

    async def create(self, request: ApprovalRequest) -> ApprovalRequestCreation:
        existing = await self.get_for_payload(
            seller_id=request.seller_id,
            draft_id=request.campaign_id,
            proposal_version=request.proposal_version,
            payload_hash=request.payload_hash,
        )
        if existing is not None:
            return ApprovalRequestCreation(existing, created=False)
        self.items[request.approval_id] = request
        return ApprovalRequestCreation(request, created=True)

    async def save(self, request: ApprovalRequest) -> ApprovalRequest:
        self.items[request.approval_id] = request
        return request


class References:
    async def validate(self, **kwargs: object) -> None:
        return None


class ContextLoader:
    def __init__(self, *, stock: int, creative_status: str = "APPROVED") -> None:
        self.stock = stock
        self.creative_status = creative_status

    async def load(self, *, seller_id: UUID, product_id: UUID, creative_id: UUID) -> object:
        return SimpleNamespace(
            seller_id=seller_id,
            product=SimpleNamespace(product_id=product_id, seller_id=seller_id),
            creative=SimpleNamespace(
                creative_id=creative_id, seller_id=seller_id, status=self.creative_status
            ),
            inventory=SimpleNamespace(
                product_id=product_id, seller_id=seller_id, available_units=self.stock
            ),
        )


def approval_policy(
    settings: Settings, proposals: Proposals, *, context_loader: object | None = None
) -> ProposalApprovalPolicy:
    return ProposalApprovalPolicy(
        proposals=cast(Any, proposals),
        references=References(),
        context_loader=cast(
            Any,
            ContextLoader(stock=settings.MIN_STOCK_UNITS_TO_ADVERTISE)
            if context_loader is None
            else context_loader,
        ),
        config=policy_config(settings),
    )


def test_material_payload_hash_is_canonical_and_changes_for_one_material_field(
    settings: Settings,
) -> None:
    item = draft(settings, uuid4())
    first = material_execution_payload(item)
    reordered = dict(reversed(tuple(first.items())))
    assert execution_payload_hash(first) == execution_payload_hash(reordered)
    changed = first | {"daily_budget_centimes": item.budget_centimes + 1}
    assert execution_payload_hash(first) != execution_payload_hash(changed)


@pytest.mark.anyio
async def test_decision_is_idempotent_but_tampering_blocks_approval(settings: Settings) -> None:
    seller_id, actor_id, now = uuid4(), uuid4(), datetime.now(UTC)
    item = draft(settings, seller_id)
    proposals, approvals = Proposals(item), Approvals()
    policy = approval_policy(settings, proposals)
    requested = await RequestApproval(
        proposals=cast(Any, proposals), approvals=cast(Any, approvals), policy=policy
    ).execute(seller_id=seller_id, actor_id=actor_id, draft_id=item.draft_id, now=now)
    assert requested.created and item.status == "PENDING_APPROVAL"
    replayed_request = await RequestApproval(
        proposals=cast(Any, proposals), approvals=cast(Any, approvals), policy=policy
    ).execute(
        seller_id=seller_id,
        actor_id=actor_id,
        draft_id=item.draft_id,
        now=now + timedelta(seconds=1),
    )
    assert not replayed_request.created
    assert replayed_request.approval.approval_id == requested.approval.approval_id

    decide = DecideApproval(
        proposals=cast(Any, proposals), approvals=cast(Any, approvals), policy=policy
    )
    approved = await decide.execute(
        seller_id=seller_id,
        actor_id=actor_id,
        draft_id=item.draft_id,
        approval_id=requested.approval.approval_id,
        approved=True,
        now=now + timedelta(seconds=1),
    )
    repeated = await decide.execute(
        seller_id=seller_id,
        actor_id=actor_id,
        draft_id=item.draft_id,
        approval_id=requested.approval.approval_id,
        approved=True,
        now=now + timedelta(seconds=2),
    )
    assert approved.changed and not repeated.changed
    assert repeated.approval.status is ApprovalStatus.APPROVED and item.status == "APPROVED"

    item.ai_proposal = item.ai_proposal | {"headline": "Changed after review"}
    with pytest.raises(ApplicationError) as tampered:
        await decide.execute(
            seller_id=seller_id,
            actor_id=actor_id,
            draft_id=item.draft_id,
            approval_id=requested.approval.approval_id,
            approved=True,
            now=now + timedelta(seconds=3),
        )
    assert tampered.value.code == ErrorCode.STATE_CONFLICT


@pytest.mark.anyio
async def test_rejected_approval_cannot_be_changed_to_approved(settings: Settings) -> None:
    seller_id, actor_id, now = uuid4(), uuid4(), datetime.now(UTC)
    item = draft(settings, seller_id)
    proposals, approvals = Proposals(item), Approvals()
    policy = approval_policy(settings, proposals)
    request = await RequestApproval(
        proposals=cast(Any, proposals), approvals=cast(Any, approvals), policy=policy
    ).execute(seller_id=seller_id, actor_id=actor_id, draft_id=item.draft_id, now=now)
    decide = DecideApproval(
        proposals=cast(Any, proposals), approvals=cast(Any, approvals), policy=policy
    )
    rejected = await decide.execute(
        seller_id=seller_id,
        actor_id=actor_id,
        draft_id=item.draft_id,
        approval_id=request.approval.approval_id,
        approved=False,
        now=now + timedelta(seconds=1),
    )
    assert rejected.approval.status is ApprovalStatus.REJECTED and item.status == "REJECTED"
    with pytest.raises(ApplicationError) as changed:
        await decide.execute(
            seller_id=seller_id,
            actor_id=actor_id,
            draft_id=item.draft_id,
            approval_id=request.approval.approval_id,
            approved=True,
            now=now + timedelta(seconds=2),
        )
    assert changed.value.code == ErrorCode.STATE_CONFLICT


class FailingContextLoader:
    def __init__(self, error: ApplicationError) -> None:
        self.error = error

    async def load(self, **kwargs: object) -> object:
        raise self.error


class MalformedContextLoader:
    async def load(self, *, seller_id: UUID, product_id: UUID, creative_id: UUID) -> object:
        return SimpleNamespace(
            seller_id=seller_id,
            product=SimpleNamespace(product_id=product_id, seller_id=seller_id),
            creative=SimpleNamespace(creative_id=creative_id, seller_id=seller_id),
            inventory=SimpleNamespace(product_id=product_id, seller_id=seller_id),
        )


@pytest.mark.anyio
@pytest.mark.parametrize(
    "code",
    [
        ErrorCode.UPSTREAM_TIMEOUT,
        ErrorCode.DEPENDENCY_UNAVAILABLE,
        ErrorCode.RATE_LIMITED,
    ],
)
async def test_context_dependency_failures_do_not_create_or_transition_approval(
    settings: Settings, code: ErrorCode
) -> None:
    seller_id, actor_id = uuid4(), uuid4()
    item = draft(settings, seller_id)
    proposals, approvals = Proposals(item), Approvals()
    policy = approval_policy(
        settings,
        proposals,
        context_loader=FailingContextLoader(ApplicationError(code)),
    )
    with pytest.raises(ApplicationError) as raised:
        await RequestApproval(
            proposals=cast(Any, proposals), approvals=cast(Any, approvals), policy=policy
        ).execute(
            seller_id=seller_id,
            actor_id=actor_id,
            draft_id=item.draft_id,
            now=datetime.now(UTC),
        )
    assert raised.value.code is code
    assert item.status == "DRAFT"
    assert not approvals.items


@pytest.mark.anyio
async def test_malformed_context_response_fails_closed_without_approval(settings: Settings) -> None:
    seller_id, actor_id = uuid4(), uuid4()
    item = draft(settings, seller_id)
    proposals, approvals = Proposals(item), Approvals()
    policy = approval_policy(settings, proposals, context_loader=MalformedContextLoader())
    with pytest.raises(ApplicationError) as raised:
        await RequestApproval(
            proposals=cast(Any, proposals), approvals=cast(Any, approvals), policy=policy
        ).execute(
            seller_id=seller_id,
            actor_id=actor_id,
            draft_id=item.draft_id,
            now=datetime.now(UTC),
        )
    assert raised.value.code is ErrorCode.UPSTREAM_INVALID_RESPONSE
    assert item.status == "DRAFT"
    assert not approvals.items


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("stock", "creative_status"),
    [(0, "APPROVED"), (1, "ARCHIVED")],
)
async def test_empty_stock_or_inactive_creative_cannot_request_approval(
    settings: Settings, stock: int, creative_status: str
) -> None:
    seller_id, actor_id = uuid4(), uuid4()
    item = draft(settings, seller_id)
    proposals, approvals = Proposals(item), Approvals()
    policy = approval_policy(
        settings,
        proposals,
        context_loader=ContextLoader(stock=stock, creative_status=creative_status),
    )
    with pytest.raises(ApplicationError) as raised:
        await RequestApproval(
            proposals=cast(Any, proposals), approvals=cast(Any, approvals), policy=policy
        ).execute(
            seller_id=seller_id,
            actor_id=actor_id,
            draft_id=item.draft_id,
            now=datetime.now(UTC),
        )
    assert raised.value.code is ErrorCode.VALIDATION_FAILED
    assert item.status == "DRAFT"
    assert not approvals.items


@pytest.mark.anyio
async def test_request_approval_enforces_configured_daily_budget_ceiling(
    settings: Settings,
) -> None:
    seller_id, actor_id = uuid4(), uuid4()
    maximum = settings.money_centimes("MAX_DAILY_BUDGET_MAD")
    item = draft(settings, seller_id)
    item.budget_centimes = maximum
    item.ai_proposal = ai_proposal(item.creative_id, maximum)
    proposals, approvals = Proposals(item), Approvals()
    policy = approval_policy(settings, proposals)
    allowed = await RequestApproval(
        proposals=cast(Any, proposals), approvals=cast(Any, approvals), policy=policy
    ).execute(
        seller_id=seller_id,
        actor_id=actor_id,
        draft_id=item.draft_id,
        now=datetime.now(UTC),
    )
    assert allowed.created

    item = draft(settings, seller_id)
    item.budget_centimes = maximum + 1
    item.ai_proposal = ai_proposal(item.creative_id, maximum + 1)
    proposals, approvals = Proposals(item), Approvals()
    policy = approval_policy(settings, proposals)
    with pytest.raises(ApplicationError) as raised:
        await RequestApproval(
            proposals=cast(Any, proposals), approvals=cast(Any, approvals), policy=policy
        ).execute(
            seller_id=seller_id,
            actor_id=actor_id,
            draft_id=item.draft_id,
            now=datetime.now(UTC),
        )
    assert raised.value.code is ErrorCode.VALIDATION_FAILED
    assert item.status == "DRAFT"
    assert not approvals.items


@pytest.mark.anyio
async def test_expired_approval_cannot_be_decided(settings: Settings) -> None:
    seller_id, actor_id, now = uuid4(), uuid4(), datetime.now(UTC)
    item = draft(settings, seller_id)
    proposals, approvals = Proposals(item), Approvals()
    policy = approval_policy(settings, proposals)
    requested = await RequestApproval(
        proposals=cast(Any, proposals), approvals=cast(Any, approvals), policy=policy
    ).execute(seller_id=seller_id, actor_id=actor_id, draft_id=item.draft_id, now=now)
    with pytest.raises(ApplicationError) as raised:
        await DecideApproval(
            proposals=cast(Any, proposals), approvals=cast(Any, approvals), policy=policy
        ).execute(
            seller_id=seller_id,
            actor_id=actor_id,
            draft_id=item.draft_id,
            approval_id=requested.approval.approval_id,
            approved=True,
            now=requested.approval.expires_at,
        )
    assert raised.value.code is ErrorCode.STATE_CONFLICT
    assert item.status == "PENDING_APPROVAL"
    assert requested.approval.status is ApprovalStatus.PENDING
