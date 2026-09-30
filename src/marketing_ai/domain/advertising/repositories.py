"""Seller-scoped persistence ports for advertising aggregates.

PURPOSE: let application code depend on narrow domain interfaces.
RESPONSIBILITY: declare tenant-scoped operations; no database implementation or transaction handling.
DEPENDENCIES: Python typing and advertising domain entities.
USED BY: application use cases and later infrastructure adapters.
TESTED BY: architecture/import checks; concrete adapters are tested when introduced.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from marketing_ai.domain.advertising.entities import (
    ApprovalRequest,
    AuditEvent,
    CampaignDraft,
    CampaignExecution,
    IdempotencyRecord,
    PerformanceSnapshot,
    Recommendation,
    SellerMarketingProfile,
)
from marketing_ai.domain.advertising.value_objects import PayloadHash


class SellerMarketingProfileRepository(Protocol):
    async def get(self, seller_id: UUID) -> SellerMarketingProfile | None: ...


class CampaignDraftRepository(Protocol):
    async def get(self, seller_id: UUID, campaign_id: UUID) -> CampaignDraft | None: ...

    async def save(self, campaign: CampaignDraft, expected_version: int) -> CampaignDraft: ...


@dataclass(frozen=True)
class ApprovalRequestCreation:
    approval: ApprovalRequest
    created: bool


class ApprovalRequestRepository(Protocol):
    async def get(
        self, *, seller_id: UUID, approval_id: UUID, lock_for_update: bool = False
    ) -> ApprovalRequest | None: ...

    async def get_for_payload(
        self,
        *,
        seller_id: UUID,
        draft_id: UUID,
        proposal_version: int,
        payload_hash: PayloadHash,
    ) -> ApprovalRequest | None: ...

    async def create(self, request: ApprovalRequest) -> ApprovalRequestCreation: ...

    async def save(self, request: ApprovalRequest) -> ApprovalRequest: ...


class CampaignExecutionRepository(Protocol):
    async def get(
        self, *, seller_id: UUID, execution_id: UUID, lock_for_update: bool = False
    ) -> CampaignExecution | None: ...

    async def create(self, execution: CampaignExecution) -> CampaignExecution: ...

    async def delete(self, *, seller_id: UUID, execution_id: UUID) -> None: ...

    async def save(self, execution: CampaignExecution) -> CampaignExecution: ...


class PerformanceSnapshotRepository(Protocol):
    async def append(self, snapshot: PerformanceSnapshot) -> None: ...

    async def list_for_campaign(
        self, seller_id: UUID, campaign_id: UUID, observed_after: datetime
    ) -> tuple[PerformanceSnapshot, ...]: ...


class RecommendationRepository(Protocol):
    async def save(self, recommendation: Recommendation) -> Recommendation: ...


class IdempotencyRecordRepository(Protocol):
    async def get(self, *, seller_id: UUID, key: str) -> IdempotencyRecord | None: ...

    async def create(self, record: IdempotencyRecord) -> IdempotencyRecord: ...

    async def delete_if_expired(self, *, seller_id: UUID, key: str, now: datetime) -> bool: ...


class AuditEventRepository(Protocol):
    async def append(self, event: AuditEvent) -> None: ...


@dataclass(frozen=True)
class NewCampaignProposal:
    """Persistence-neutral contents of a new seller-scoped campaign proposal."""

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
    payload_digest: str
    idempotency_key: str | None
    created_at: datetime
    updated_at: datetime
    ai_proposal: dict[str, object] | None = None
    ai_prompt_version: str | None = None
    ai_model_version: str | None = None
    ai_input_tokens: int | None = None
    ai_output_tokens: int | None = None
    ai_estimated_cost_centimes: int | None = None
    ai_generated_at: datetime | None = None


class CampaignProposalRecord(Protocol):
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
    payload_digest: str
    idempotency_key: str | None
    created_at: datetime
    updated_at: datetime
    ai_proposal: dict[str, object] | None
    ai_prompt_version: str | None
    ai_model_version: str | None
    ai_input_tokens: int | None
    ai_output_tokens: int | None
    ai_estimated_cost_centimes: int | None
    ai_generated_at: datetime | None


@dataclass(frozen=True)
class CampaignProposalCreation:
    draft: CampaignProposalRecord
    created: bool


class CampaignProposalRepository(Protocol):
    async def create(self, proposal: NewCampaignProposal) -> CampaignProposalCreation: ...

    async def get(self, *, seller_id: UUID, draft_id: UUID) -> CampaignProposalRecord | None: ...

    async def list(
        self, *, seller_id: UUID, after: UUID | None, limit: int
    ) -> tuple[CampaignProposalRecord, ...]: ...

    async def by_idempotency_key(
        self, *, seller_id: UUID, key: str
    ) -> CampaignProposalRecord | None: ...
