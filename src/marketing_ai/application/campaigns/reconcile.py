"""Reconcile uncertain Meta campaign writes before any safe retry.

PURPOSE: recover durable P12 executions whose external write outcome is unknown.
RESPONSIBILITY: own seller-scoped state recovery and safe retry decisions; never queue work.
DEPENDENCIES: application policy, domain ports, and repository protocols.
USED BY: workers.reconciliation.
TESTED BY: tests/resilience and tests/integration/campaigns/test_reconciliation.py.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Protocol, cast
from uuid import UUID

from marketing_ai.ai.schemas import CampaignProposal
from marketing_ai.application.admin.controls import WriteAuditContext, WriteControl, require_writes
from marketing_ai.application.proposals.request_approval import ProposalApprovalPolicy
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.entities import ApprovalRequest, CampaignExecution
from marketing_ai.domain.advertising.enums import (
    ApprovalStatus,
    ExecutionStatus,
    ExternalFailureCategory,
)
from marketing_ai.domain.advertising.meta_gateway import (
    MetaPausedCampaign,
    MetaPausedCampaignRequest,
)
from marketing_ai.domain.advertising.policies import validate_exact_payload_approval
from marketing_ai.domain.advertising.repositories import (
    ApprovalRequestRepository,
    CampaignProposalRecord,
)
from marketing_ai.domain.advertising.value_objects import PayloadHash


class ReconciliationDraft(Protocol):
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


class ReconciliationDraftRepository(Protocol):
    async def get(
        self, *, seller_id: UUID, draft_id: UUID, lock_for_update: bool = False
    ) -> ReconciliationDraft | None: ...

    async def set_publication_status(
        self,
        *,
        seller_id: UUID,
        draft_id: UUID,
        expected_version: int,
        status: str,
        now: datetime,
    ) -> ReconciliationDraft: ...


class ReconciliationExecutionRepository(Protocol):
    async def get(
        self, *, seller_id: UUID, execution_id: UUID, lock_for_update: bool = False
    ) -> CampaignExecution | None: ...

    async def save(self, execution: CampaignExecution) -> CampaignExecution: ...


class ReconciliationConnection(Protocol):
    credential_reference: str | None


class ReconciliationConnectionRepository(Protocol):
    async def get_connected_for_ad_account(
        self, *, seller_id: UUID, external_account_id: str, now: datetime
    ) -> ReconciliationConnection | None: ...


class ReconciliationGateway(Protocol):
    async def find_paused_campaign(
        self,
        *,
        seller_id: UUID,
        credential_reference: str,
        external_account_id: str,
        idempotency_key: str,
    ) -> MetaPausedCampaign | None: ...

    async def create_paused_campaign(
        self,
        *,
        seller_id: UUID,
        credential_reference: str,
        request: MetaPausedCampaignRequest,
    ) -> MetaPausedCampaign: ...


@dataclass(frozen=True)
class ReconciliationResult:
    execution: CampaignExecution
    category: ExternalFailureCategory | None

    @property
    def should_retry_now(self) -> bool:
        return self.category in {
            ExternalFailureCategory.SAFE_TO_RETRY_READ,
            ExternalFailureCategory.SAFE_TO_RETRY_PRE_WRITE,
            ExternalFailureCategory.RATE_LIMITED,
        }


class ReconcileCampaign:
    """Use a row lock and fingerprint lookup to recover one seller execution."""

    def __init__(
        self,
        *,
        executions: ReconciliationExecutionRepository,
        drafts: ReconciliationDraftRepository,
        approvals: ApprovalRequestRepository,
        connections: ReconciliationConnectionRepository,
        policy: ProposalApprovalPolicy,
        gateway: ReconciliationGateway,
        writes: WriteControl | None = None,
    ) -> None:
        self._executions = executions
        self._drafts = drafts
        self._approvals = approvals
        self._connections = connections
        self._policy = policy
        self._gateway = gateway
        self._writes = writes

    async def execute(
        self, *, seller_id: UUID, execution_id: UUID, now: datetime
    ) -> ReconciliationResult:
        self._validate_input(seller_id=seller_id, execution_id=execution_id, now=now)
        execution = await self._executions.get(
            seller_id=seller_id, execution_id=execution_id, lock_for_update=True
        )
        if execution is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if execution.status not in {
            ExecutionStatus.EXECUTING,
            ExecutionStatus.RECONCILIATION_REQUIRED,
        }:
            return ReconciliationResult(execution=execution, category=None)
        draft = await self._drafts.get(
            seller_id=seller_id, draft_id=execution.campaign_id, lock_for_update=True
        )
        if draft is None:
            return ReconciliationResult(
                execution=await self._finish_failed(
                    execution=execution,
                    draft=None,
                    error=ApplicationError(ErrorCode.RESOURCE_NOT_FOUND),
                    now=now,
                ),
                category=ExternalFailureCategory.PERMANENT_VALIDATION,
            )
        if draft.status not in {"EXECUTING", "RECONCILIATION_REQUIRED"}:
            return ReconciliationResult(
                execution=await self._finish_failed(
                    execution=execution,
                    draft=draft,
                    error=ApplicationError(ErrorCode.STATE_CONFLICT),
                    now=now,
                ),
                category=ExternalFailureCategory.PERMANENT_VALIDATION,
            )
        execution, draft = await self._mark_reconciliation_required(
            execution=execution, draft=draft, failure_code=execution.failure_code, now=now
        )
        connection = await self._connections.get_connected_for_ad_account(
            seller_id=seller_id, external_account_id=draft.ad_account_id, now=now
        )
        credential_reference = None if connection is None else connection.credential_reference
        if not credential_reference:
            return ReconciliationResult(
                execution=await self._finish_failed(
                    execution=execution,
                    draft=draft,
                    error=ApplicationError(ErrorCode.RESOURCE_NOT_FOUND),
                    now=now,
                ),
                category=ExternalFailureCategory.PERMANENT_AUTHORIZATION,
            )
        try:
            observed = await self._gateway.find_paused_campaign(
                seller_id=seller_id,
                credential_reference=credential_reference,
                external_account_id=draft.ad_account_id,
                idempotency_key=execution.idempotency_key,
            )
        except ApplicationError as error:
            category = self._classify_read_failure(error)
            if category in {
                ExternalFailureCategory.SAFE_TO_RETRY_READ,
                ExternalFailureCategory.RATE_LIMITED,
            }:
                execution, _ = await self._mark_reconciliation_required(
                    execution=execution, draft=draft, failure_code=error.code.value, now=now
                )
                return ReconciliationResult(execution=execution, category=category)
            return ReconciliationResult(
                execution=await self._finish_failed(
                    execution=execution, draft=draft, error=error, now=now
                ),
                category=category,
            )
        if observed is not None:
            return ReconciliationResult(
                execution=await self._apply_observed_publication(
                    execution=execution, draft=draft, observed=observed, now=now
                ),
                category=None,
            )
        return await self._retry_after_absence(
            execution=execution,
            draft=draft,
            credential_reference=credential_reference,
            now=now,
        )

    async def _retry_after_absence(
        self,
        *,
        execution: CampaignExecution,
        draft: ReconciliationDraft,
        credential_reference: str,
        now: datetime,
    ) -> ReconciliationResult:
        try:
            payload_hash = await self._policy.validate(
                seller_id=execution.seller_id, draft=cast(CampaignProposalRecord, draft)
            )
            await self._approved_exact_payload(
                execution=execution, draft=draft, payload_hash=payload_hash, now=now
            )
        except ApplicationError as error:
            category = self._classify_read_failure(error)
            if category is ExternalFailureCategory.SAFE_TO_RETRY_READ:
                saved, _ = await self._mark_reconciliation_required(
                    execution=execution, draft=draft, failure_code=error.code.value, now=now
                )
                return ReconciliationResult(execution=saved, category=category)
            return ReconciliationResult(
                execution=await self._finish_failed(
                    execution=execution, draft=draft, error=error, now=now
                ),
                category=category,
            )
        if payload_hash != execution.payload_hash:
            conflict_error = ApplicationError(ErrorCode.STATE_CONFLICT)
            return ReconciliationResult(
                execution=await self._finish_failed(
                    execution=execution, draft=draft, error=conflict_error, now=now
                ),
                category=ExternalFailureCategory.PERMANENT_VALIDATION,
            )
        # Reads and observed-state repair still work while emergency writes are disabled.
        # Check before changing retry state; denied work remains reconcilable.
        await require_writes(
            self._writes,
            context=WriteAuditContext(
                "RECONCILE",
                execution.seller_id,
                None,
                execution.campaign_id,
                execution.approval_id,
                execution.execution_id,
            ),
        )
        try:
            executing_draft = await self._set_draft_status(draft=draft, status="EXECUTING", now=now)
        except ApplicationError as error:
            return ReconciliationResult(
                execution=await self._finish_failed(
                    execution=execution, draft=draft, error=error, now=now
                ),
                category=ExternalFailureCategory.PERMANENT_VALIDATION,
            )
        executing = await self._executions.save(
            replace(
                execution,
                status=ExecutionStatus.EXECUTING,
                updated_at=now,
                failure_code=None,
            )
        )
        try:
            created = await self._gateway.create_paused_campaign(
                seller_id=execution.seller_id,
                credential_reference=credential_reference,
                request=self._meta_request(draft=executing_draft, execution=executing),
            )
        except ApplicationError as error:
            category = self._classify_write_failure(error)
            if category in {
                ExternalFailureCategory.AMBIGUOUS_WRITE,
                ExternalFailureCategory.SAFE_TO_RETRY_PRE_WRITE,
                ExternalFailureCategory.RATE_LIMITED,
            }:
                saved, _ = await self._mark_reconciliation_required(
                    execution=executing,
                    draft=executing_draft,
                    failure_code=error.code.value,
                    now=now,
                )
                return ReconciliationResult(execution=saved, category=category)
            return ReconciliationResult(
                execution=await self._finish_failed(
                    execution=executing, draft=executing_draft, error=error, now=now
                ),
                category=category,
            )
        return ReconciliationResult(
            execution=await self._apply_observed_publication(
                execution=executing, draft=executing_draft, observed=created, now=now
            ),
            category=None,
        )

    async def _apply_observed_publication(
        self,
        *,
        execution: CampaignExecution,
        draft: ReconciliationDraft,
        observed: MetaPausedCampaign,
        now: datetime,
    ) -> CampaignExecution:
        if observed.external_account_id != draft.ad_account_id:
            return await self._finish_failed(
                execution=execution,
                draft=draft,
                error=ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE),
                now=now,
            )
        if not observed.is_complete_paused:
            partial, _ = await self._mark_reconciliation_required(
                execution=execution,
                draft=draft,
                failure_code="PARTIAL_EXTERNAL_SUCCESS",
                now=now,
                observed=observed,
            )
            await self._consume_approval_if_approved(execution=execution)
            return partial
        published = await self._executions.save(
            replace(
                execution,
                status=ExecutionStatus.PUBLISHED,
                updated_at=now,
                external_campaign_id=observed.external_campaign_id,
                external_ad_set_id=observed.external_ad_set_id,
                external_creative_id=observed.external_creative_id,
                external_ad_id=observed.external_ad_id,
                external_status=observed.status,
                failure_code=None,
            )
        )
        await self._set_draft_status(draft=draft, status="PUBLISHED", now=now)
        await self._consume_approval_if_approved(execution=execution)
        return published

    async def _mark_reconciliation_required(
        self,
        *,
        execution: CampaignExecution,
        draft: ReconciliationDraft,
        failure_code: str | None,
        now: datetime,
        observed: MetaPausedCampaign | None = None,
    ) -> tuple[CampaignExecution, ReconciliationDraft]:
        saved = await self._executions.save(
            replace(
                execution,
                status=ExecutionStatus.RECONCILIATION_REQUIRED,
                updated_at=now,
                external_campaign_id=(
                    observed.external_campaign_id or execution.external_campaign_id
                    if observed is not None
                    else execution.external_campaign_id
                ),
                external_ad_set_id=(
                    observed.external_ad_set_id or execution.external_ad_set_id
                    if observed is not None
                    else execution.external_ad_set_id
                ),
                external_creative_id=(
                    observed.external_creative_id or execution.external_creative_id
                    if observed is not None
                    else execution.external_creative_id
                ),
                external_ad_id=(
                    observed.external_ad_id or execution.external_ad_id
                    if observed is not None
                    else execution.external_ad_id
                ),
                external_status=(
                    observed.status if observed is not None else execution.external_status
                ),
                failure_code=failure_code,
            )
        )
        reconciled_draft = draft
        if draft.status != "RECONCILIATION_REQUIRED":
            reconciled_draft = await self._set_draft_status(
                draft=draft, status="RECONCILIATION_REQUIRED", now=now
            )
        return saved, reconciled_draft

    async def _finish_failed(
        self,
        *,
        execution: CampaignExecution,
        draft: ReconciliationDraft | None,
        error: ApplicationError,
        now: datetime,
    ) -> CampaignExecution:
        failed = await self._executions.save(
            replace(
                execution,
                status=ExecutionStatus.FAILED,
                updated_at=now,
                failure_code=error.code.value,
            )
        )
        if draft is not None and draft.status != "FAILED":
            await self._set_draft_status(draft=draft, status="FAILED", now=now)
        await self._consume_approval_if_approved(execution=execution)
        return failed

    async def _approved_exact_payload(
        self,
        *,
        execution: CampaignExecution,
        draft: ReconciliationDraft,
        payload_hash: PayloadHash,
        now: datetime,
    ) -> ApprovalRequest:
        approval = await self._approvals.get(
            seller_id=execution.seller_id,
            approval_id=execution.approval_id,
            lock_for_update=True,
        )
        if approval is None or approval.status is not ApprovalStatus.APPROVED:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        if approval.campaign_id != draft.draft_id:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        decision = validate_exact_payload_approval(
            approval, execution.seller_id, draft.draft_id, payload_hash, now
        )
        if not decision.allowed:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        return approval

    async def _consume_approval_if_approved(self, *, execution: CampaignExecution) -> None:
        approval = await self._approvals.get(
            seller_id=execution.seller_id,
            approval_id=execution.approval_id,
            lock_for_update=True,
        )
        if approval is not None and approval.status is ApprovalStatus.APPROVED:
            await self._approvals.save(approval._consume())

    async def _set_draft_status(
        self, *, draft: ReconciliationDraft, status: str, now: datetime
    ) -> ReconciliationDraft:
        try:
            return await self._drafts.set_publication_status(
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
    def _meta_request(
        *, draft: ReconciliationDraft, execution: CampaignExecution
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

    @staticmethod
    def _classify_read_failure(error: ApplicationError) -> ExternalFailureCategory:
        if error.code in {ErrorCode.UPSTREAM_TIMEOUT, ErrorCode.DEPENDENCY_UNAVAILABLE}:
            return ExternalFailureCategory.SAFE_TO_RETRY_READ
        if error.code is ErrorCode.RATE_LIMITED:
            return ExternalFailureCategory.RATE_LIMITED
        if error.code is ErrorCode.FORBIDDEN:
            return ExternalFailureCategory.PERMANENT_AUTHORIZATION
        return ExternalFailureCategory.PERMANENT_VALIDATION

    @staticmethod
    def _classify_write_failure(error: ApplicationError) -> ExternalFailureCategory:
        if error.code in {
            ErrorCode.UPSTREAM_TIMEOUT,
            ErrorCode.DEPENDENCY_UNAVAILABLE,
            ErrorCode.UPSTREAM_INVALID_RESPONSE,
        }:
            return ExternalFailureCategory.AMBIGUOUS_WRITE
        if error.code is ErrorCode.RATE_LIMITED:
            return ExternalFailureCategory.RATE_LIMITED
        if error.code is ErrorCode.FORBIDDEN:
            return ExternalFailureCategory.PERMANENT_AUTHORIZATION
        return ExternalFailureCategory.PERMANENT_VALIDATION

    @staticmethod
    def _validate_input(*, seller_id: UUID, execution_id: UUID, now: datetime) -> None:
        if not isinstance(seller_id, UUID) or not isinstance(execution_id, UUID):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
