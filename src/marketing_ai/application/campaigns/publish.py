"""Prepare, claim, and record one idempotent paused Meta campaign publication."""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from typing import Protocol, cast
from uuid import UUID, uuid4

from marketing_ai.ai.schemas import CampaignProposal
from marketing_ai.application.admin.controls import WriteAuditContext, WriteControl, require_writes
from marketing_ai.application.proposals.request_approval import ProposalApprovalPolicy
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.core.telemetry import traced
from marketing_ai.domain.advertising.entities import (
    ApprovalRequest,
    CampaignExecution,
    IdempotencyRecord,
)
from marketing_ai.domain.advertising.enums import ApprovalStatus, ExecutionStatus
from marketing_ai.domain.advertising.meta_gateway import (
    MetaAdsGateway,
    MetaPausedCampaign,
    MetaPausedCampaignRequest,
)
from marketing_ai.domain.advertising.policies import validate_exact_payload_approval
from marketing_ai.domain.advertising.repositories import (
    ApprovalRequestRepository,
    CampaignExecutionRepository,
    CampaignProposalRecord,
    IdempotencyRecordRepository,
)
from marketing_ai.domain.advertising.value_objects import PayloadHash


class PublicationDraft(Protocol):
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
    ai_proposal: dict[str, object] | None


class PublicationDraftRepository(Protocol):
    async def get(
        self, *, seller_id: UUID, draft_id: UUID, lock_for_update: bool = False
    ) -> PublicationDraft | None: ...

    async def set_publication_status(
        self,
        *,
        seller_id: UUID,
        draft_id: UUID,
        expected_version: int,
        status: str,
        now: datetime,
    ) -> PublicationDraft: ...


class PublicationConnection(Protocol):
    credential_reference: str | None


class PublicationConnectionRepository(Protocol):
    async def get_connected_for_ad_account(
        self, *, seller_id: UUID, external_account_id: str, now: datetime
    ) -> PublicationConnection | None: ...


@dataclass(frozen=True)
class PublicationPreparation:
    execution: CampaignExecution
    created: bool


@dataclass(frozen=True)
class PublicationClaim:
    execution: CampaignExecution
    claimed: bool


class PublishCampaign:
    """Coordinates durable publication state; callers commit every phase before the write."""

    def __init__(
        self,
        *,
        drafts: PublicationDraftRepository,
        approvals: ApprovalRequestRepository,
        executions: CampaignExecutionRepository,
        idempotency: IdempotencyRecordRepository,
        connections: PublicationConnectionRepository,
        policy: ProposalApprovalPolicy,
        gateway: MetaAdsGateway,
        idempotency_ttl_hours: int,
        writes: WriteControl | None = None,
    ) -> None:
        if isinstance(idempotency_ttl_hours, bool) or idempotency_ttl_hours <= 0:
            raise ValueError("Publication idempotency TTL must be positive")
        self._drafts = drafts
        self._approvals = approvals
        self._executions = executions
        self._idempotency = idempotency
        self._connections = connections
        self._policy = policy
        self._gateway = gateway
        self._idempotency_ttl_hours = idempotency_ttl_hours
        self._writes = writes

    @traced("application.publish.prepare")
    async def prepare(
        self,
        *,
        seller_id: UUID,
        actor_id: UUID,
        draft_id: UUID,
        idempotency_key: str,
        now: datetime,
    ) -> PublicationPreparation:
        self._validate_input(seller_id, actor_id, draft_id, idempotency_key, now)
        draft = await self._drafts.get(seller_id=seller_id, draft_id=draft_id, lock_for_update=True)
        if draft is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        payload_hash = await self._policy.validate(
            seller_id=seller_id, draft=cast(CampaignProposalRecord, draft)
        )
        existing = await self._idempotency.get(seller_id=seller_id, key=idempotency_key)
        if existing is not None and existing.expires_at > now:
            if existing.payload_hash != payload_hash or existing.execution_id is None:
                raise ApplicationError(ErrorCode.STATE_CONFLICT)
            execution = await self._executions.get(
                seller_id=seller_id, execution_id=existing.execution_id
            )
            if execution is None or execution.campaign_id != draft_id:
                raise ApplicationError(ErrorCode.STATE_CONFLICT)
            return PublicationPreparation(execution=execution, created=False)
        if existing is not None:
            await self._idempotency.delete_if_expired(
                seller_id=seller_id, key=idempotency_key, now=now
            )
        approval = await self._approval_for_new_execution(
            seller_id=seller_id, draft=draft, payload_hash=payload_hash, now=now
        )
        execution = await self._executions.create(
            CampaignExecution(
                execution_id=uuid4(),
                seller_id=seller_id,
                campaign_id=draft_id,
                approval_id=approval.approval_id,
                idempotency_key=idempotency_key,
                payload_hash=payload_hash,
                requested_by=actor_id,
                requested_at=now,
                updated_at=now,
            )
        )
        record = await self._idempotency.create(
            IdempotencyRecord(
                seller_id=seller_id,
                key=idempotency_key,
                payload_hash=payload_hash,
                execution_id=execution.execution_id,
                created_at=now,
                expires_at=now + timedelta(hours=self._idempotency_ttl_hours),
            )
        )
        if record.execution_id is None:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        if record.execution_id != execution.execution_id:
            await self._executions.delete(seller_id=seller_id, execution_id=execution.execution_id)
            if record.payload_hash != payload_hash:
                raise ApplicationError(ErrorCode.STATE_CONFLICT)
            replay = await self._executions.get(
                seller_id=seller_id, execution_id=record.execution_id
            )
            if replay is None:
                raise ApplicationError(ErrorCode.STATE_CONFLICT)
            return PublicationPreparation(execution=replay, created=False)
        try:
            await self._drafts.set_publication_status(
                seller_id=seller_id,
                draft_id=draft_id,
                expected_version=draft.version,
                status="EXECUTING",
                now=now,
            )
        except LookupError:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND) from None
        except RuntimeError:
            raise ApplicationError(ErrorCode.STATE_CONFLICT) from None
        return PublicationPreparation(execution=execution, created=True)

    @traced("application.publish.claim")
    async def claim(
        self, *, seller_id: UUID, execution_id: UUID, now: datetime
    ) -> PublicationClaim:
        execution = await self._executions.get(
            seller_id=seller_id, execution_id=execution_id, lock_for_update=True
        )
        if execution is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if execution.status is not ExecutionStatus.PENDING:
            return PublicationClaim(execution=execution, claimed=False)
        claimed = await self._executions.save(
            replace(execution, status=ExecutionStatus.EXECUTING, updated_at=now)
        )
        return PublicationClaim(execution=claimed, claimed=True)

    @traced("application.publish.dispatch")
    async def dispatch(
        self, *, seller_id: UUID, execution_id: UUID, now: datetime
    ) -> CampaignExecution:
        execution = await self._executions.get(seller_id=seller_id, execution_id=execution_id)
        if execution is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if execution.status is not ExecutionStatus.EXECUTING:
            return execution
        draft = await self._drafts.get(seller_id=seller_id, draft_id=execution.campaign_id)
        if draft is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        try:
            payload_hash, approval, credential_reference = await self._revalidate_for_write(
                seller_id=seller_id, draft=draft, approval_id=execution.approval_id, now=now
            )
        except ApplicationError as error:
            return await self._finish_failure(
                execution=execution,
                draft=draft,
                error=error,
                now=now,
                ambiguity=False,
            )
        if payload_hash != execution.payload_hash:
            return await self._finish_failure(
                execution=execution,
                draft=draft,
                error=ApplicationError(ErrorCode.STATE_CONFLICT),
                now=now,
                ambiguity=False,
            )
        try:
            await require_writes(
                self._writes,
                context=WriteAuditContext(
                    "PUBLISH",
                    seller_id,
                    execution.requested_by,
                    execution.campaign_id,
                    execution.approval_id,
                    execution.execution_id,
                ),
            )
        except ApplicationError as error:
            if error.code is not ErrorCode.META_WRITES_DISABLED:
                raise
            return await self._finish_failure(
                execution=execution,
                draft=draft,
                error=error,
                now=now,
                ambiguity=False,
            )
        try:
            result = await self._gateway.create_paused_campaign(
                seller_id=seller_id,
                credential_reference=credential_reference,
                request=self._meta_request(draft=draft, execution=execution),
            )
        except ApplicationError as error:
            return await self._finish_failure(
                execution=execution,
                draft=draft,
                error=error,
                now=now,
                ambiguity=error.code
                in {
                    ErrorCode.UPSTREAM_TIMEOUT,
                    ErrorCode.DEPENDENCY_UNAVAILABLE,
                    ErrorCode.UPSTREAM_INVALID_RESPONSE,
                    ErrorCode.RATE_LIMITED,
                },
            )
        if not result.is_complete_paused:
            return await self._finish_partial(
                execution=execution, draft=draft, approval=approval, result=result, now=now
            )
        completed = await self._executions.save(
            replace(
                execution,
                status=ExecutionStatus.PUBLISHED,
                updated_at=now,
                external_campaign_id=result.external_campaign_id,
                external_ad_set_id=result.external_ad_set_id,
                external_creative_id=result.external_creative_id,
                external_ad_id=result.external_ad_id,
                external_status=result.status,
            )
        )
        await self._set_draft_status(draft=draft, status="PUBLISHED", now=now)
        await self._approvals.save(approval._consume())
        return completed

    async def _approval_for_new_execution(
        self, *, seller_id: UUID, draft: PublicationDraft, payload_hash: PayloadHash, now: datetime
    ) -> ApprovalRequest:
        if draft.status != "APPROVED":
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        candidate = await self._approvals.get_for_payload(
            seller_id=seller_id,
            draft_id=draft.draft_id,
            proposal_version=draft.version - 2,
            payload_hash=payload_hash,
        )
        if candidate is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        approval = await self._approvals.get(
            seller_id=seller_id, approval_id=candidate.approval_id, lock_for_update=True
        )
        if approval is None or draft.version != approval.proposal_version + 2:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        return self._validate_approval(
            draft=draft, approval=approval, payload_hash=payload_hash, now=now
        )

    async def _revalidate_for_write(
        self, *, seller_id: UUID, draft: PublicationDraft, approval_id: UUID, now: datetime
    ) -> tuple[PayloadHash, ApprovalRequest, str]:
        if draft.status != "EXECUTING":
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        approval = await self._approvals.get(seller_id=seller_id, approval_id=approval_id)
        if approval is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        payload_hash = await self._policy.validate(
            seller_id=seller_id, draft=cast(CampaignProposalRecord, draft)
        )
        approval = self._validate_approval(
            draft=draft, approval=approval, payload_hash=payload_hash, now=now
        )
        if draft.version != approval.proposal_version + 3:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        connection = await self._connections.get_connected_for_ad_account(
            seller_id=seller_id, external_account_id=draft.ad_account_id, now=now
        )
        credential_reference = None if connection is None else connection.credential_reference
        if not credential_reference:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        return payload_hash, approval, credential_reference

    @staticmethod
    def _validate_approval(
        *,
        draft: PublicationDraft,
        approval: ApprovalRequest,
        payload_hash: PayloadHash,
        now: datetime,
    ) -> ApprovalRequest:
        if approval.campaign_id != draft.draft_id or approval.status is not ApprovalStatus.APPROVED:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        decision = validate_exact_payload_approval(
            approval, draft.seller_id, draft.draft_id, payload_hash, now
        )
        if not decision.allowed:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        return approval

    @staticmethod
    def _meta_request(
        *, draft: PublicationDraft, execution: CampaignExecution
    ) -> MetaPausedCampaignRequest:
        try:
            proposal = CampaignProposal.model_validate_json(json.dumps(draft.ai_proposal))
        except TypeError, ValueError:
            raise ApplicationError(ErrorCode.STATE_CONFLICT) from None
        return MetaPausedCampaignRequest(
            external_account_id=draft.ad_account_id,
            objective=proposal.objective.value,
            daily_budget_centimes=proposal.daily_budget_centimes,
            creative_reference=str(draft.creative_id),
            headline=proposal.headline,
            primary_text=proposal.primary_text,
            call_to_action=proposal.call_to_action.value,
            locations=tuple(proposal.targeting.locations),
            idempotency_key=execution.idempotency_key,
        )

    async def _finish_partial(
        self,
        *,
        execution: CampaignExecution,
        draft: PublicationDraft,
        approval: ApprovalRequest,
        result: MetaPausedCampaign,
        now: datetime,
    ) -> CampaignExecution:
        partial = await self._executions.save(
            replace(
                execution,
                status=ExecutionStatus.RECONCILIATION_REQUIRED,
                updated_at=now,
                external_campaign_id=result.external_campaign_id,
                external_ad_set_id=result.external_ad_set_id,
                external_creative_id=result.external_creative_id,
                external_ad_id=result.external_ad_id,
                external_status=result.status,
                failure_code="PARTIAL_EXTERNAL_SUCCESS",
            )
        )
        await self._set_draft_status(draft=draft, status="RECONCILIATION_REQUIRED", now=now)
        await self._approvals.save(approval._consume())
        return partial

    async def _finish_failure(
        self,
        *,
        execution: CampaignExecution,
        draft: PublicationDraft,
        error: ApplicationError,
        now: datetime,
        ambiguity: bool,
    ) -> CampaignExecution:
        status = ExecutionStatus.RECONCILIATION_REQUIRED if ambiguity else ExecutionStatus.FAILED
        draft_status = "RECONCILIATION_REQUIRED" if ambiguity else "FAILED"
        saved = await self._executions.save(
            replace(
                execution,
                status=status,
                updated_at=now,
                failure_code=error.code.value,
            )
        )
        await self._set_draft_status(draft=draft, status=draft_status, now=now)
        approval = await self._approvals.get(
            seller_id=execution.seller_id, approval_id=execution.approval_id, lock_for_update=True
        )
        if not ambiguity and approval is not None and approval.status is ApprovalStatus.APPROVED:
            await self._approvals.save(approval._consume())
        return saved

    async def _set_draft_status(
        self, *, draft: PublicationDraft, status: str, now: datetime
    ) -> None:
        try:
            await self._drafts.set_publication_status(
                seller_id=draft.seller_id,
                draft_id=draft.draft_id,
                expected_version=draft.version,
                status=status,
                now=now,
            )
        except LookupError:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND) from None
        except RuntimeError:
            raise ApplicationError(ErrorCode.STATE_CONFLICT) from None

    @staticmethod
    def _validate_input(
        seller_id: UUID, actor_id: UUID, draft_id: UUID, idempotency_key: str, now: datetime
    ) -> None:
        if not all(isinstance(value, UUID) for value in (seller_id, actor_id, draft_id)):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        if (
            not isinstance(idempotency_key, str)
            or not idempotency_key.strip()
            or len(idempotency_key) > 255
            or not isinstance(now, datetime)
            or now.tzinfo is None
            or now.utcoffset() is None
        ):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
