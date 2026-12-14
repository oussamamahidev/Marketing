"""Perform a seller-authorized, reconcilable Meta campaign status action.

PURPOSE: safely pause a published campaign while preserving external ambiguity.
RESPONSIBILITY: lock local state, invoke one typed Meta action, and persist a safe outcome.
DEPENDENCIES: domain execution/gateway types, narrow repository protocols, application errors.
USED BY: api.v1.campaigns and resume.py.
TESTED BY: tests/api/test_campaigns.py and tests/security/test_campaign_idor.py.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime
from typing import Protocol
from uuid import UUID

from marketing_ai.application.admin.controls import WriteAuditContext, WriteControl, require_writes
from marketing_ai.application.campaigns.list_campaigns import (
    CampaignReadRecord,
    CampaignView,
    campaign_view,
)
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.entities import CampaignExecution
from marketing_ai.domain.advertising.enums import ExecutionStatus
from marketing_ai.domain.advertising.meta_gateway import MetaAdsGateway, MetaCampaignStatus


class CampaignActionDraft(Protocol):
    draft_id: UUID
    seller_id: UUID
    product_id: UUID
    ad_account_id: str
    status: str
    version: int
    created_at: datetime
    updated_at: datetime


class CampaignActionDraftRepository(Protocol):
    async def get(
        self, *, seller_id: UUID, draft_id: UUID, lock_for_update: bool = False
    ) -> CampaignActionDraft | None: ...

    async def set_publication_status(
        self,
        *,
        seller_id: UUID,
        draft_id: UUID,
        expected_version: int,
        status: str,
        now: datetime,
    ) -> CampaignActionDraft: ...


class CampaignActionExecutionRepository(Protocol):
    async def get_latest_for_campaign(
        self, *, seller_id: UUID, campaign_id: UUID, lock_for_update: bool = False
    ) -> CampaignExecution | None: ...

    async def save(self, execution: CampaignExecution) -> CampaignExecution: ...


class CampaignActionConnection(Protocol):
    credential_reference: str | None


class CampaignActionConnectionRepository(Protocol):
    async def get_connected_for_ad_account(
        self, *, seller_id: UUID, external_account_id: str, now: datetime
    ) -> CampaignActionConnection | None: ...


class CampaignActionAuditHook(Protocol):
    async def record(
        self,
        *,
        seller_id: UUID,
        actor_id: UUID,
        campaign_id: UUID,
        action: str,
        outcome: str,
        now: datetime,
    ) -> None: ...


@dataclass(frozen=True)
class CampaignActionResult:
    action: str
    changed: bool
    campaign: CampaignView

    @property
    def is_uncertain(self) -> bool:
        return self.campaign.upstream_state_warning is not None


class CampaignStatusAction:
    """Shared application core for explicit pause/resume operations."""

    action: str
    desired_external_status: str

    def __init__(
        self,
        *,
        drafts: CampaignActionDraftRepository,
        executions: CampaignActionExecutionRepository,
        connections: CampaignActionConnectionRepository,
        gateway: MetaAdsGateway,
        audit: CampaignActionAuditHook | None = None,
        writes: WriteControl | None = None,
    ) -> None:
        self._drafts = drafts
        self._executions = executions
        self._connections = connections
        self._gateway = gateway
        self._audit = audit
        self._writes = writes

    async def execute(
        self,
        *,
        seller_id: UUID,
        actor_id: UUID,
        campaign_id: UUID,
        idempotency_key: str,
        now: datetime,
    ) -> CampaignActionResult:
        self._validate(
            seller_id=seller_id,
            actor_id=actor_id,
            campaign_id=campaign_id,
            idempotency_key=idempotency_key,
            now=now,
        )
        execution = await self._executions.get_latest_for_campaign(
            seller_id=seller_id, campaign_id=campaign_id, lock_for_update=True
        )
        draft = await self._drafts.get(
            seller_id=seller_id, draft_id=campaign_id, lock_for_update=True
        )
        if draft is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if execution is None:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        if execution.status is ExecutionStatus.RECONCILIATION_REQUIRED:
            return CampaignActionResult(self.action, False, _view(draft, execution))
        if draft.status != "PUBLISHED":
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        if execution.status is not ExecutionStatus.PUBLISHED or not execution.external_campaign_id:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        if execution.external_status == self.desired_external_status:
            await self._audit_outcome(
                seller_id=seller_id,
                actor_id=actor_id,
                campaign_id=campaign_id,
                outcome="replayed",
                now=now,
            )
            return CampaignActionResult(self.action, False, _view(draft, execution))
        connection = await self._connections.get_connected_for_ad_account(
            seller_id=seller_id, external_account_id=draft.ad_account_id, now=now
        )
        credential_reference = None if connection is None else connection.credential_reference
        if not credential_reference:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        # The authoritative barrier is outside the gateway ambiguity handler:
        # a denied pre-write check must never be mistaken for attempted Meta work.
        await require_writes(
            self._writes,
            context=WriteAuditContext(
                self.action,
                seller_id,
                actor_id,
                campaign_id,
                execution.approval_id,
                execution.execution_id,
            ),
        )
        try:
            result = await self._call_gateway(
                seller_id=seller_id,
                credential_reference=credential_reference,
                external_account_id=draft.ad_account_id,
                external_campaign_id=execution.external_campaign_id,
                idempotency_key=idempotency_key,
            )
            self._validate_gateway_result(
                result=result,
                external_account_id=draft.ad_account_id,
                external_campaign_id=execution.external_campaign_id,
            )
        except ApplicationError as error:
            if error.code not in {
                ErrorCode.UPSTREAM_TIMEOUT,
                ErrorCode.DEPENDENCY_UNAVAILABLE,
                ErrorCode.UPSTREAM_INVALID_RESPONSE,
            }:
                raise
            reconciled_draft, reconciled_execution = await self._mark_action_uncertain(
                draft=draft, execution=execution, failure_code=error.code.value, now=now
            )
            await self._audit_outcome(
                seller_id=seller_id,
                actor_id=actor_id,
                campaign_id=campaign_id,
                outcome="reconciliation_required",
                now=now,
            )
            return CampaignActionResult(
                self.action, False, _view(reconciled_draft, reconciled_execution)
            )
        updated = await self._executions.save(
            replace(
                execution,
                updated_at=now,
                external_status=self.desired_external_status,
                failure_code=None,
            )
        )
        await self._audit_outcome(
            seller_id=seller_id,
            actor_id=actor_id,
            campaign_id=campaign_id,
            outcome="changed",
            now=now,
        )
        return CampaignActionResult(self.action, True, _view(draft, updated))

    async def _call_gateway(
        self,
        *,
        seller_id: UUID,
        credential_reference: str,
        external_account_id: str,
        external_campaign_id: str,
        idempotency_key: str,
    ) -> MetaCampaignStatus:
        if self.desired_external_status == "PAUSED":
            return await self._gateway.pause_campaign(
                seller_id=seller_id,
                credential_reference=credential_reference,
                external_account_id=external_account_id,
                external_campaign_id=external_campaign_id,
                idempotency_key=idempotency_key,
            )
        return await self._gateway.resume_campaign(
            seller_id=seller_id,
            credential_reference=credential_reference,
            external_account_id=external_account_id,
            external_campaign_id=external_campaign_id,
            idempotency_key=idempotency_key,
        )

    def _validate_gateway_result(
        self,
        *,
        result: MetaCampaignStatus,
        external_account_id: str,
        external_campaign_id: str,
    ) -> None:
        if (
            result.external_account_id != external_account_id
            or result.external_campaign_id != external_campaign_id
            or result.status != self.desired_external_status
        ):
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)

    async def _mark_action_uncertain(
        self,
        *,
        draft: CampaignActionDraft,
        execution: CampaignExecution,
        failure_code: str,
        now: datetime,
    ) -> tuple[CampaignActionDraft, CampaignExecution]:
        saved = await self._executions.save(
            replace(
                execution,
                updated_at=now,
                failure_code=f"{self.action}_{failure_code}",
            )
        )
        return draft, saved

    async def _audit_outcome(
        self,
        *,
        seller_id: UUID,
        actor_id: UUID,
        campaign_id: UUID,
        outcome: str,
        now: datetime,
    ) -> None:
        if self._audit is not None:
            await self._audit.record(
                seller_id=seller_id,
                actor_id=actor_id,
                campaign_id=campaign_id,
                action=self.action,
                outcome=outcome,
                now=now,
            )

    @staticmethod
    def _validate(
        *, seller_id: UUID, actor_id: UUID, campaign_id: UUID, idempotency_key: str, now: datetime
    ) -> None:
        if (
            not isinstance(seller_id, UUID)
            or not isinstance(actor_id, UUID)
            or not isinstance(campaign_id, UUID)
            or not isinstance(idempotency_key, str)
            or not idempotency_key.strip()
            or len(idempotency_key) > 255
            or not isinstance(now, datetime)
            or now.tzinfo is None
            or now.utcoffset() is None
        ):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)


class PauseCampaign(CampaignStatusAction):
    action = "PAUSE"
    desired_external_status = "PAUSED"


def _view(draft: CampaignActionDraft, execution: CampaignExecution) -> CampaignView:
    return campaign_view(
        CampaignReadRecord(
            campaign_id=draft.draft_id,
            seller_id=draft.seller_id,
            product_id=draft.product_id,
            ad_account_id=draft.ad_account_id,
            draft_status=draft.status,
            created_at=draft.created_at,
            updated_at=max(draft.updated_at, execution.updated_at or draft.updated_at),
            execution_id=execution.execution_id,
            execution_status=execution.status,
            external_campaign_id=execution.external_campaign_id,
            external_status=execution.external_status,
            failure_code=execution.failure_code,
        )
    )
