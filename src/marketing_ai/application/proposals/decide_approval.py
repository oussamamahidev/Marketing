"""Revalidate exact payload and record one idempotent human approval decision."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from marketing_ai.application.audit.service import AuditService, SafeState
from marketing_ai.application.proposals.request_approval import (
    ApprovalProposalRepository,
    ProposalApprovalPolicy,
)
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.entities import ApprovalRequest
from marketing_ai.domain.advertising.enums import ApprovalStatus, DomainError
from marketing_ai.domain.advertising.repositories import ApprovalRequestRepository
from marketing_ai.domain.advertising.services import decide_approval_request


@dataclass(frozen=True)
class ApprovalDecisionResult:
    approval: ApprovalRequest
    changed: bool


class DecideApproval:
    def __init__(
        self,
        *,
        proposals: ApprovalProposalRepository,
        approvals: ApprovalRequestRepository,
        policy: ProposalApprovalPolicy,
        audit: AuditService | None = None,
        request_id: UUID | None = None,
    ) -> None:
        self._proposals = proposals
        self._approvals = approvals
        self._policy = policy
        self._audit, self._request_id = audit, request_id

    async def execute(
        self,
        *,
        seller_id: UUID,
        actor_id: UUID,
        draft_id: UUID,
        approval_id: UUID,
        approved: bool,
        now: datetime,
    ) -> ApprovalDecisionResult:
        if not all(
            isinstance(value, UUID) for value in (seller_id, actor_id, draft_id, approval_id)
        ):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        if not isinstance(approved, bool) or not isinstance(now, datetime) or now.tzinfo is None:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        draft = await self._proposals.get(seller_id=seller_id, draft_id=draft_id)
        if draft is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        request = await self._approvals.get(
            seller_id=seller_id, approval_id=approval_id, lock_for_update=True
        )
        if request is None or request.campaign_id != draft_id:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        desired = ApprovalStatus.APPROVED if approved else ApprovalStatus.REJECTED
        if request.status is not ApprovalStatus.PENDING:
            if request.status is desired:
                # A duplicate decision is safe to replay only while it still refers to
                # the exact approved snapshot.  This also prevents a stale approval
                # from being treated as valid after a material draft edit.
                if draft.version != request.proposal_version + 2:
                    raise ApplicationError(ErrorCode.STATE_CONFLICT)
                current_payload_hash = await self._policy.validate(seller_id=seller_id, draft=draft)
                if current_payload_hash != request.payload_hash:
                    raise ApplicationError(ErrorCode.STATE_CONFLICT)
                return ApprovalDecisionResult(request, changed=False)
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        if (
            draft.status != "PENDING_APPROVAL"
            or draft.version != request.proposal_version + 1
            or now >= request.expires_at
        ):
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        current_payload_hash = await self._policy.validate(seller_id=seller_id, draft=draft)
        if current_payload_hash != request.payload_hash:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        try:
            decided = decide_approval_request(
                request, approver_id=actor_id, approved=approved, decided_at=now
            )
        except DomainError:
            raise ApplicationError(ErrorCode.STATE_CONFLICT) from None
        saved = await self._approvals.save(decided)
        try:
            await self._proposals.set_approval_status(
                seller_id=seller_id,
                draft_id=draft_id,
                expected_version=draft.version,
                status="APPROVED" if approved else "REJECTED",
                now=now,
            )
        except LookupError:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND) from None
        except RuntimeError:
            raise ApplicationError(ErrorCode.STATE_CONFLICT) from None
        if self._audit is not None:
            await self._audit.record(
                action="APPROVAL_APPROVED" if approved else "APPROVAL_REJECTED",
                object_type="approvals",
                object_id=approval_id,
                seller_id=seller_id,
                actor_id=actor_id,
                before=SafeState(status=ApprovalStatus.PENDING.value),
                after=SafeState(status=desired.value, payload_hash=request.payload_hash.digest),
                request_id=self._request_id,
                now=now,
                approval_id=approval_id,
            )
        return ApprovalDecisionResult(saved, changed=True)
