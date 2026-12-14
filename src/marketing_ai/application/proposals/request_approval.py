"""Validate a proposal deterministically and persist an exact-payload approval request."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Mapping, Protocol
from uuid import UUID, uuid4

from marketing_ai.ai.schemas import CampaignProposal
from marketing_ai.application.proposals.create_draft import DraftReferenceValidator
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.entities import ApprovalRequest
from marketing_ai.domain.advertising.enums import (
    ApprovalStatus,
    CallToAction,
    CampaignObjective,
    DomainError,
)
from marketing_ai.domain.advertising.policies import (
    AdvertisingPolicyConfig,
    execution_payload_hash,
    validate_daily_budget,
    validate_objective_cta,
    validate_stock_before_publish,
)
from marketing_ai.domain.advertising.repositories import (
    ApprovalRequestCreation,
    ApprovalRequestRepository,
    CampaignProposalRecord,
)
from marketing_ai.domain.advertising.value_objects import DailyBudget, Money, PayloadHash


class ApprovalContextLoader(Protocol):
    async def load(self, *, seller_id: UUID, product_id: UUID, creative_id: UUID) -> object: ...


class ApprovalProposalRepository(Protocol):
    async def get(self, *, seller_id: UUID, draft_id: UUID) -> CampaignProposalRecord | None: ...

    async def reserved_budget_centimes(
        self, *, seller_id: UUID, excluding_draft_id: UUID | None = None
    ) -> int: ...

    async def set_approval_status(
        self,
        *,
        seller_id: UUID,
        draft_id: UUID,
        expected_version: int,
        status: str,
        now: datetime,
    ) -> CampaignProposalRecord: ...


_ALLOWED_CTA: Mapping[CampaignObjective, frozenset[CallToAction]] = {
    CampaignObjective.SALES: frozenset({CallToAction.SHOP_NOW}),
    CampaignObjective.TRAFFIC: frozenset({CallToAction.LEARN_MORE}),
    CampaignObjective.LEADS: frozenset({CallToAction.CONTACT_US}),
}


def material_execution_payload(draft: CampaignProposalRecord) -> dict[str, object]:
    """Return all fields whose change requires a new human decision."""
    return {
        "payload_version": 1,
        "draft_id": draft.draft_id,
        "product_id": draft.product_id,
        "creative_id": draft.creative_id,
        "ad_account_id": draft.ad_account_id,
        "objective": draft.goal,
        "daily_budget_centimes": draft.budget_centimes,
        "instructions": draft.instructions,
        "ai_proposal": draft.ai_proposal,
    }


class ProposalApprovalPolicy:
    """Recheck seller-scoped facts so an approval cannot authorize stale material state."""

    def __init__(
        self,
        *,
        proposals: ApprovalProposalRepository,
        references: DraftReferenceValidator,
        context_loader: ApprovalContextLoader,
        config: AdvertisingPolicyConfig,
    ) -> None:
        self._proposals = proposals
        self._references = references
        self._context_loader = context_loader
        self._config = config

    def expires_at(self, requested_at: datetime) -> datetime:
        return requested_at + timedelta(minutes=self._config.APPROVAL_PAYLOAD_TTL_MINUTES)

    async def validate(self, *, seller_id: UUID, draft: CampaignProposalRecord) -> PayloadHash:
        if draft.seller_id != seller_id:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if draft.ai_proposal is None:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        try:
            proposal = CampaignProposal.model_validate_json(json.dumps(draft.ai_proposal))
        except ValueError:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED) from None
        if (
            proposal.objective.value != draft.goal
            or proposal.daily_budget_centimes != draft.budget_centimes
            or proposal.creative_id != draft.creative_id
        ):
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        cta = validate_objective_cta(proposal.objective, proposal.call_to_action, _ALLOWED_CTA)
        if not cta.allowed:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        await self._references.validate(
            seller_id=seller_id,
            product_id=draft.product_id,
            creative_id=draft.creative_id,
            ad_account_id=draft.ad_account_id,
        )
        context = await self._context_loader.load(
            seller_id=seller_id, product_id=draft.product_id, creative_id=draft.creative_id
        )
        try:
            context_matches = (
                getattr(context, "seller_id") == seller_id
                and getattr(getattr(context, "product"), "product_id") == draft.product_id
                and getattr(getattr(context, "creative"), "creative_id") == draft.creative_id
                and getattr(getattr(context, "product"), "seller_id") == seller_id
                and getattr(getattr(context, "creative"), "seller_id") == seller_id
                and getattr(getattr(context, "inventory"), "seller_id") == seller_id
            )
            stock = getattr(getattr(context, "inventory"), "available_units")
            creative_status = getattr(getattr(context, "creative"), "status")
        except AttributeError:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE) from None
        if not context_matches:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if not isinstance(creative_status, str) or creative_status not in {"ACTIVE", "APPROVED"}:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        try:
            stock_decision = validate_stock_before_publish(stock, self._config)
            reserved = await self._proposals.reserved_budget_centimes(
                seller_id=seller_id, excluding_draft_id=draft.draft_id
            )
            budget_decision = validate_daily_budget(
                DailyBudget(Money(draft.budget_centimes, self._config.PLATFORM_CURRENCY)),
                Money(reserved, self._config.PLATFORM_CURRENCY),
                self._config,
            )
        except DomainError:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED) from None
        if not stock_decision.allowed or not budget_decision.allowed:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        return execution_payload_hash(material_execution_payload(draft))


@dataclass(frozen=True)
class ApprovalRequestResult:
    approval: ApprovalRequest
    created: bool


class RequestApproval:
    def __init__(
        self,
        *,
        proposals: ApprovalProposalRepository,
        approvals: ApprovalRequestRepository,
        policy: ProposalApprovalPolicy,
    ) -> None:
        self._proposals = proposals
        self._approvals = approvals
        self._policy = policy

    async def execute(
        self, *, seller_id: UUID, actor_id: UUID, draft_id: UUID, now: datetime
    ) -> ApprovalRequestResult:
        if not all(isinstance(value, UUID) for value in (seller_id, actor_id, draft_id)):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        draft = await self._proposals.get(seller_id=seller_id, draft_id=draft_id)
        if draft is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if draft.status not in {"DRAFT", "PENDING_APPROVAL"}:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        payload_hash = await self._policy.validate(seller_id=seller_id, draft=draft)
        if draft.status == "PENDING_APPROVAL":
            # The request snapshot was taken immediately before the DRAFT ->
            # PENDING_APPROVAL version increment.  A matching pending record is a
            # safe retry, not a second approval request.
            existing = await self._approvals.get_for_payload(
                seller_id=seller_id,
                draft_id=draft_id,
                proposal_version=draft.version - 1,
                payload_hash=payload_hash,
            )
            if existing is not None and existing.status is ApprovalStatus.PENDING:
                return ApprovalRequestResult(existing, created=False)
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        request = ApprovalRequest(
            approval_id=uuid4(),
            seller_id=seller_id,
            campaign_id=draft_id,
            payload_hash=payload_hash,
            requested_at=now,
            expires_at=self._policy.expires_at(now),
            requested_by=actor_id,
            proposal_version=draft.version,
        )
        created: ApprovalRequestCreation = await self._approvals.create(request)
        if not created.created:
            return ApprovalRequestResult(created.approval, created=False)
        try:
            await self._proposals.set_approval_status(
                seller_id=seller_id,
                draft_id=draft_id,
                expected_version=draft.version,
                status="PENDING_APPROVAL",
                now=now,
            )
        except LookupError:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND) from None
        except RuntimeError:
            raise ApplicationError(ErrorCode.STATE_CONFLICT) from None
        return ApprovalRequestResult(created.approval, created=True)
