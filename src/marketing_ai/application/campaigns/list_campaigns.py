"""List safe, seller-scoped campaign views with deterministic cursor pagination.

PURPOSE: expose a business-level campaign read model without leaking proposal or credential data.
RESPONSIBILITY: validate list inputs and turn persistence records into safe campaign views.
DEPENDENCIES: domain-independent dataclasses, application errors, and a narrow repository protocol.
USED BY: api.v1.campaigns.
TESTED BY: tests/api/test_campaigns.py and tests/security/test_campaign_idor.py.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Protocol
from uuid import UUID

from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.enums import ExecutionStatus


class CampaignBusinessStatus(StrEnum):
    DRAFT = "DRAFT"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    READY_TO_PUBLISH = "READY_TO_PUBLISH"
    PUBLISHING = "PUBLISHING"
    PUBLISHED = "PUBLISHED"
    PAUSED = "PAUSED"
    ACTIVE = "ACTIVE"
    RECONCILIATION_REQUIRED = "RECONCILIATION_REQUIRED"
    FAILED = "FAILED"


@dataclass(frozen=True)
class CampaignFilters:
    status: CampaignBusinessStatus | None = None
    product_id: UUID | None = None
    ad_account_id: str | None = None
    created_from: datetime | None = None
    created_to: datetime | None = None


@dataclass(frozen=True)
class CampaignReadRecord:
    campaign_id: UUID
    seller_id: UUID
    product_id: UUID
    ad_account_id: str
    draft_status: str
    created_at: datetime
    updated_at: datetime
    execution_id: UUID | None
    execution_status: ExecutionStatus | None
    external_campaign_id: str | None
    external_status: str | None
    failure_code: str | None


@dataclass(frozen=True)
class CampaignView:
    campaign_id: UUID
    product_id: UUID
    ad_account_id: str
    status: CampaignBusinessStatus
    created_at: datetime
    updated_at: datetime
    external_campaign_id: str | None
    external_status: str | None
    failure_code: str | None
    upstream_state_warning: str | None


@dataclass(frozen=True)
class CampaignPage:
    items: tuple[CampaignView, ...]
    next_cursor: UUID | None


@dataclass(frozen=True)
class CampaignPagination:
    default_page_size: int
    maximum_page_size: int

    def __post_init__(self) -> None:
        if (
            isinstance(self.default_page_size, bool)
            or isinstance(self.maximum_page_size, bool)
            or not isinstance(self.default_page_size, int)
            or not isinstance(self.maximum_page_size, int)
            or not 0 < self.default_page_size <= self.maximum_page_size
        ):
            raise ValueError("Campaign pagination limits must be positive and ordered")


class CampaignReadRepository(Protocol):
    async def get(self, *, seller_id: UUID, campaign_id: UUID) -> CampaignReadRecord | None: ...

    async def list(
        self,
        *,
        seller_id: UUID,
        filters: CampaignFilters,
        cursor: UUID | None,
        limit: int,
    ) -> tuple[CampaignReadRecord, ...]: ...


def campaign_view(record: CampaignReadRecord) -> CampaignView:
    status = _business_status(record)
    warning = (
        "UPSTREAM_STATE_UNCERTAIN"
        if status is CampaignBusinessStatus.RECONCILIATION_REQUIRED
        else None
    )
    return CampaignView(
        campaign_id=record.campaign_id,
        product_id=record.product_id,
        ad_account_id=record.ad_account_id,
        status=status,
        created_at=record.created_at,
        updated_at=record.updated_at,
        external_campaign_id=record.external_campaign_id,
        external_status=record.external_status,
        failure_code=record.failure_code,
        upstream_state_warning=warning,
    )


def _business_status(record: CampaignReadRecord) -> CampaignBusinessStatus:
    if record.failure_code is not None and record.failure_code.startswith(("PAUSE_", "RESUME_")):
        return CampaignBusinessStatus.RECONCILIATION_REQUIRED
    if record.execution_status is ExecutionStatus.RECONCILIATION_REQUIRED:
        return CampaignBusinessStatus.RECONCILIATION_REQUIRED
    if record.execution_status is ExecutionStatus.FAILED or record.draft_status == "FAILED":
        return CampaignBusinessStatus.FAILED
    if record.execution_status is ExecutionStatus.EXECUTING or record.draft_status == "EXECUTING":
        return CampaignBusinessStatus.PUBLISHING
    if record.draft_status == "DRAFT":
        return CampaignBusinessStatus.DRAFT
    if record.draft_status in {"VALIDATED", "PENDING_APPROVAL"}:
        return CampaignBusinessStatus.PENDING_APPROVAL
    if record.draft_status == "APPROVED":
        return CampaignBusinessStatus.READY_TO_PUBLISH
    if record.execution_status is ExecutionStatus.PUBLISHED:
        if record.external_status == "PAUSED":
            return CampaignBusinessStatus.PAUSED
        if record.external_status == "ACTIVE":
            return CampaignBusinessStatus.ACTIVE
    return CampaignBusinessStatus.PUBLISHED


class ListCampaigns:
    def __init__(self, repository: CampaignReadRepository, pagination: CampaignPagination) -> None:
        self._repository = repository
        self._pagination = pagination

    async def execute(
        self,
        *,
        seller_id: UUID,
        filters: CampaignFilters,
        cursor: UUID | None,
        limit: int | None,
    ) -> CampaignPage:
        self._validate(seller_id=seller_id, filters=filters, cursor=cursor, limit=limit)
        requested_limit = self._pagination.default_page_size if limit is None else limit
        records = await self._repository.list(
            seller_id=seller_id,
            filters=filters,
            cursor=cursor,
            limit=requested_limit + 1,
        )
        page_records = records[:requested_limit]
        return CampaignPage(
            items=tuple(campaign_view(record) for record in page_records),
            next_cursor=page_records[-1].campaign_id if len(records) > requested_limit else None,
        )

    def _validate(
        self,
        *,
        seller_id: UUID,
        filters: CampaignFilters,
        cursor: UUID | None,
        limit: int | None,
    ) -> None:
        requested_limit = self._pagination.default_page_size if limit is None else limit
        if (
            not isinstance(seller_id, UUID)
            or not isinstance(filters, CampaignFilters)
            or (
                filters.status is not None
                and not isinstance(filters.status, CampaignBusinessStatus)
            )
            or (filters.product_id is not None and not isinstance(filters.product_id, UUID))
            or (
                filters.ad_account_id is not None
                and (
                    not isinstance(filters.ad_account_id, str) or not filters.ad_account_id.strip()
                )
            )
            or (cursor is not None and not isinstance(cursor, UUID))
            or isinstance(requested_limit, bool)
            or not isinstance(requested_limit, int)
            or not 1 <= requested_limit <= self._pagination.maximum_page_size
            or not _is_aware(filters.created_from)
            or not _is_aware(filters.created_to)
            or (
                filters.created_from is not None
                and filters.created_to is not None
                and filters.created_from > filters.created_to
            )
        ):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)


def _is_aware(value: datetime | None) -> bool:
    return value is None or (
        isinstance(value, datetime) and value.tzinfo is not None and value.utcoffset() is not None
    )
