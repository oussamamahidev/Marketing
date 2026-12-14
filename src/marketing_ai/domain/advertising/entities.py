"""Immutable seller-scoped advertising entities.

PURPOSE: model advertising facts without persistence or provider dependencies.
RESPONSIBILITY: protect local identity and value invariants; no state transition policy.
DEPENDENCIES: Python standard library and advertising value/enumeration types.
USED BY: application use cases, policies, services, and repository adapters.
TESTED BY: tests/unit/domain/test_campaign_states.py and test_policies.py.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime
from uuid import UUID

from marketing_ai.domain.advertising.enums import (
    ApprovalStatus,
    CallToAction,
    CampaignObjective,
    CampaignState,
    DomainError,
    DomainErrorCode,
    ExecutionStatus,
)
from marketing_ai.domain.advertising.value_objects import DailyBudget, Money, PayloadHash

INITIAL_CAMPAIGN_VERSION = 1


def _require_uuid(value: UUID, field_name: str) -> None:
    if not isinstance(value, UUID):
        raise DomainError(DomainErrorCode.INVALID_VALUE_OBJECT, f"{field_name} must be a UUID")


def _require_aware_datetime(value: datetime, field_name: str) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise DomainError(
            DomainErrorCode.INVALID_VALUE_OBJECT, f"{field_name} must be timezone-aware"
        )


def _require_text(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise DomainError(DomainErrorCode.INVALID_VALUE_OBJECT, f"{field_name} must be non-empty")


@dataclass(frozen=True)
class MetaConnection:
    connection_id: UUID
    seller_id: UUID
    identity_reference: str
    expires_at: datetime

    def __post_init__(self) -> None:
        _require_uuid(self.connection_id, "connection_id")
        _require_uuid(self.seller_id, "seller_id")
        _require_text(self.identity_reference, "identity_reference")
        _require_aware_datetime(self.expires_at, "expires_at")


@dataclass(frozen=True)
class AdAccountLink:
    link_id: UUID
    seller_id: UUID
    connection_id: UUID
    external_account_reference: str
    currency: str

    def __post_init__(self) -> None:
        _require_uuid(self.link_id, "link_id")
        _require_uuid(self.seller_id, "seller_id")
        _require_uuid(self.connection_id, "connection_id")
        _require_text(self.external_account_reference, "external_account_reference")
        _require_text(self.currency, "currency")


@dataclass(frozen=True)
class SellerMarketingProfile:
    seller_id: UUID
    meta_connection: MetaConnection | None
    ad_account_links: tuple[AdAccountLink, ...]

    def __post_init__(self) -> None:
        _require_uuid(self.seller_id, "seller_id")
        if self.meta_connection is not None and self.meta_connection.seller_id != self.seller_id:
            raise DomainError(
                DomainErrorCode.OWNERSHIP_VIOLATION, "Meta connection belongs to another seller"
            )
        if any(link.seller_id != self.seller_id for link in self.ad_account_links):
            raise DomainError(
                DomainErrorCode.OWNERSHIP_VIOLATION, "Ad account link belongs to another seller"
            )


@dataclass(frozen=True)
class CampaignDraft:
    campaign_id: UUID
    seller_id: UUID
    ad_account_link_id: UUID
    product_reference: str
    objective: CampaignObjective
    call_to_action: CallToAction
    daily_budget: DailyBudget
    payload_hash: PayloadHash
    state: CampaignState = field(default=CampaignState.DRAFT, init=False)
    version: int = field(default=INITIAL_CAMPAIGN_VERSION, init=False)

    def __post_init__(self) -> None:
        _require_uuid(self.campaign_id, "campaign_id")
        _require_uuid(self.seller_id, "seller_id")
        _require_uuid(self.ad_account_link_id, "ad_account_link_id")
        _require_text(self.product_reference, "product_reference")
        if not isinstance(self.objective, CampaignObjective) or not isinstance(
            self.call_to_action, CallToAction
        ):
            raise DomainError(
                DomainErrorCode.INVALID_VALUE_OBJECT, "Campaign objective and CTA are required"
            )
        if not isinstance(self.daily_budget, DailyBudget) or not isinstance(
            self.payload_hash, PayloadHash
        ):
            raise DomainError(
                DomainErrorCode.INVALID_VALUE_OBJECT, "Campaign requires budget and payload hash"
            )

    def _with_transition(self, state: CampaignState) -> "CampaignDraft":
        transitioned = replace(self)
        object.__setattr__(transitioned, "state", state)
        object.__setattr__(transitioned, "version", self.version + 1)
        return transitioned


@dataclass(frozen=True)
class ApprovalRequest:
    """Immutable, actor-attributed decision over one exact proposal payload."""

    approval_id: UUID
    seller_id: UUID
    campaign_id: UUID
    payload_hash: PayloadHash
    requested_at: datetime
    expires_at: datetime
    requested_by: UUID | None = None
    proposal_version: int = INITIAL_CAMPAIGN_VERSION
    status: ApprovalStatus = field(default=ApprovalStatus.PENDING, init=False)
    approved_by: UUID | None = field(default=None, init=False)
    decided_by: UUID | None = field(default=None, init=False)
    decided_at: datetime | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        _require_uuid(self.approval_id, "approval_id")
        _require_uuid(self.seller_id, "seller_id")
        _require_uuid(self.campaign_id, "campaign_id")
        if self.requested_by is not None:
            _require_uuid(self.requested_by, "requested_by")
        if (
            isinstance(self.proposal_version, bool)
            or not isinstance(self.proposal_version, int)
            or self.proposal_version <= 0
        ):
            raise DomainError(DomainErrorCode.INVALID_APPROVAL, "Proposal version must be positive")
        _require_aware_datetime(self.requested_at, "requested_at")
        _require_aware_datetime(self.expires_at, "expires_at")
        if self.expires_at <= self.requested_at:
            raise DomainError(
                DomainErrorCode.INVALID_APPROVAL, "Approval must expire after it is requested"
            )

    @classmethod
    def from_persistence(
        cls,
        *,
        approval_id: UUID,
        seller_id: UUID,
        campaign_id: UUID,
        payload_hash: PayloadHash,
        requested_at: datetime,
        expires_at: datetime,
        requested_by: UUID,
        proposal_version: int,
        status: ApprovalStatus,
        decided_by: UUID | None,
        decided_at: datetime | None,
    ) -> "ApprovalRequest":
        request = cls(
            approval_id=approval_id,
            seller_id=seller_id,
            campaign_id=campaign_id,
            payload_hash=payload_hash,
            requested_at=requested_at,
            expires_at=expires_at,
            requested_by=requested_by,
            proposal_version=proposal_version,
        )
        if not isinstance(status, ApprovalStatus):
            raise DomainError(DomainErrorCode.INVALID_APPROVAL, "Approval status is invalid")
        if status is ApprovalStatus.PENDING and (decided_by is not None or decided_at is not None):
            raise DomainError(
                DomainErrorCode.INVALID_APPROVAL, "Pending approval cannot be decided"
            )
        if status is not ApprovalStatus.PENDING:
            if decided_by is None or decided_at is None:
                raise DomainError(DomainErrorCode.INVALID_APPROVAL, "Decision metadata is required")
            _require_uuid(decided_by, "decided_by")
            _require_aware_datetime(decided_at, "decided_at")
        approved_by = decided_by if status is ApprovalStatus.APPROVED else None
        object.__setattr__(request, "status", status)
        object.__setattr__(request, "approved_by", approved_by)
        object.__setattr__(request, "decided_by", decided_by)
        object.__setattr__(request, "decided_at", decided_at)
        return request

    def _decide(
        self, *, approver_id: UUID, approved: bool, decided_at: datetime
    ) -> "ApprovalRequest":
        if self.status is not ApprovalStatus.PENDING:
            raise DomainError(
                DomainErrorCode.INVALID_APPROVAL, "Only pending approvals may be decided"
            )
        _require_uuid(approver_id, "approver_id")
        _require_aware_datetime(decided_at, "decided_at")
        decided = replace(self)
        object.__setattr__(
            decided, "status", ApprovalStatus.APPROVED if approved else ApprovalStatus.REJECTED
        )
        object.__setattr__(decided, "approved_by", approver_id if approved else None)
        object.__setattr__(decided, "decided_by", approver_id)
        object.__setattr__(decided, "decided_at", decided_at)
        return decided

    def _approved_by(self, approver_id: UUID) -> "ApprovalRequest":
        return self._decide(approver_id=approver_id, approved=True, decided_at=self.requested_at)

    def _consume(self) -> "ApprovalRequest":
        if self.status is not ApprovalStatus.APPROVED:
            raise DomainError(
                DomainErrorCode.INVALID_APPROVAL, "Only granted approvals may be consumed"
            )
        consumed = replace(self)
        # dataclasses.replace rebuilds init=False fields from their defaults.
        # The durable consumed decision must retain its original actor and time.
        object.__setattr__(consumed, "status", ApprovalStatus.CONSUMED)
        object.__setattr__(consumed, "decided_by", self.decided_by)
        object.__setattr__(consumed, "decided_at", self.decided_at)
        return consumed


@dataclass(frozen=True)
class CampaignExecution:
    """One seller-scoped, externally idempotent publication attempt."""

    execution_id: UUID
    seller_id: UUID
    campaign_id: UUID
    approval_id: UUID
    idempotency_key: str
    payload_hash: PayloadHash
    requested_by: UUID
    requested_at: datetime
    status: ExecutionStatus = ExecutionStatus.PENDING
    updated_at: datetime | None = None
    external_campaign_id: str | None = None
    external_ad_set_id: str | None = None
    external_creative_id: str | None = None
    external_ad_id: str | None = None
    external_status: str | None = None
    failure_code: str | None = None

    def __post_init__(self) -> None:
        _require_uuid(self.execution_id, "execution_id")
        _require_uuid(self.seller_id, "seller_id")
        _require_uuid(self.campaign_id, "campaign_id")
        _require_uuid(self.approval_id, "approval_id")
        _require_uuid(self.requested_by, "requested_by")
        _require_text(self.idempotency_key, "idempotency_key")
        if not isinstance(self.payload_hash, PayloadHash):
            raise DomainError(
                DomainErrorCode.INVALID_VALUE_OBJECT, "Execution requires payload hash"
            )
        _require_aware_datetime(self.requested_at, "requested_at")
        if self.updated_at is not None:
            _require_aware_datetime(self.updated_at, "updated_at")
        if not isinstance(self.status, ExecutionStatus):
            raise DomainError(DomainErrorCode.INVALID_VALUE_OBJECT, "Execution status is invalid")
        for value, field_name in (
            (self.external_campaign_id, "external_campaign_id"),
            (self.external_ad_set_id, "external_ad_set_id"),
            (self.external_creative_id, "external_creative_id"),
            (self.external_ad_id, "external_ad_id"),
            (self.external_status, "external_status"),
            (self.failure_code, "failure_code"),
        ):
            if value is not None:
                _require_text(value, field_name)


@dataclass(frozen=True)
class PerformanceSnapshot:
    snapshot_id: UUID
    seller_id: UUID
    campaign_id: UUID
    observed_at: datetime
    spend: Money
    orders: int

    def __post_init__(self) -> None:
        _require_uuid(self.snapshot_id, "snapshot_id")
        _require_uuid(self.seller_id, "seller_id")
        _require_uuid(self.campaign_id, "campaign_id")
        _require_aware_datetime(self.observed_at, "observed_at")
        if (
            not isinstance(self.spend, Money)
            or isinstance(self.orders, bool)
            or not isinstance(self.orders, int)
            or self.orders < 0
        ):
            raise DomainError(
                DomainErrorCode.INVALID_VALUE_OBJECT, "Snapshot requires valid spend and orders"
            )


@dataclass(frozen=True)
class Recommendation:
    recommendation_id: UUID
    seller_id: UUID
    campaign_id: UUID
    reason_code: str
    created_at: datetime

    def __post_init__(self) -> None:
        _require_uuid(self.recommendation_id, "recommendation_id")
        _require_uuid(self.seller_id, "seller_id")
        _require_uuid(self.campaign_id, "campaign_id")
        _require_text(self.reason_code, "reason_code")
        _require_aware_datetime(self.created_at, "created_at")


@dataclass(frozen=True)
class IdempotencyRecord:
    seller_id: UUID
    key: str
    payload_hash: PayloadHash
    created_at: datetime
    expires_at: datetime
    execution_id: UUID | None = None

    def __post_init__(self) -> None:
        _require_uuid(self.seller_id, "seller_id")
        _require_text(self.key, "key")
        if not isinstance(self.payload_hash, PayloadHash):
            raise DomainError(
                DomainErrorCode.INVALID_VALUE_OBJECT, "Idempotency record needs payload hash"
            )
        _require_aware_datetime(self.created_at, "created_at")
        _require_aware_datetime(self.expires_at, "expires_at")
        if self.expires_at <= self.created_at:
            raise DomainError(
                DomainErrorCode.INVALID_VALUE_OBJECT, "Idempotency record must expire later"
            )
        if self.execution_id is not None:
            _require_uuid(self.execution_id, "execution_id")


@dataclass(frozen=True)
class AuditEvent:
    event_id: UUID
    seller_id: UUID
    actor_id: UUID
    action: str
    resource_id: UUID
    occurred_at: datetime
    payload_hash: PayloadHash | None = None

    def __post_init__(self) -> None:
        _require_uuid(self.event_id, "event_id")
        _require_uuid(self.seller_id, "seller_id")
        _require_uuid(self.actor_id, "actor_id")
        _require_uuid(self.resource_id, "resource_id")
        _require_text(self.action, "action")
        _require_aware_datetime(self.occurred_at, "occurred_at")
