"""Typed, allowlisted Meta Ads gateway operations."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True)
class MetaAdAccount:
    external_account_id: str
    name: str
    currency: str
    is_active: bool


@dataclass(frozen=True)
class MetaCampaignInsights:
    external_campaign_id: str
    external_account_id: str
    date_start: date
    date_end: date
    spend_centimes: int
    impressions: int
    clicks: int
    purchase_value_centimes: int | None = None
    purchases: int | None = None
    reporting_timezone: str | None = None


@dataclass(frozen=True)
class MetaPausedCampaignRequest:
    """The complete immutable payload for one allowed paused publication operation."""

    external_account_id: str
    objective: str
    daily_budget_centimes: int
    creative_reference: str
    headline: str
    primary_text: str
    call_to_action: str
    locations: tuple[str, ...]
    idempotency_key: str


@dataclass(frozen=True)
class MetaPausedCampaign:
    external_account_id: str
    external_campaign_id: str | None
    external_ad_set_id: str | None
    external_creative_id: str | None
    external_ad_id: str | None
    status: str

    @property
    def is_complete_paused(self) -> bool:
        return self.status == "PAUSED" and all(
            (
                self.external_campaign_id,
                self.external_ad_set_id,
                self.external_creative_id,
                self.external_ad_id,
            )
        )


@dataclass(frozen=True)
class MetaCampaignStatus:
    """Safe result of a deterministic campaign status mutation."""

    external_account_id: str
    external_campaign_id: str
    status: str


class MetaAdsGateway(Protocol):
    """Expose seller-authorized reads and one paused composite write."""

    async def list_ad_accounts(
        self, *, seller_id: UUID, credential_reference: str
    ) -> tuple[MetaAdAccount, ...]: ...

    async def get_campaign_insights(
        self,
        *,
        seller_id: UUID,
        credential_reference: str,
        external_account_id: str,
        external_campaign_id: str,
        date_start: date,
        date_end: date,
    ) -> MetaCampaignInsights: ...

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

    async def pause_campaign(
        self,
        *,
        seller_id: UUID,
        credential_reference: str,
        external_account_id: str,
        external_campaign_id: str,
        idempotency_key: str,
    ) -> MetaCampaignStatus: ...

    async def resume_campaign(
        self,
        *,
        seller_id: UUID,
        credential_reference: str,
        external_account_id: str,
        external_campaign_id: str,
        idempotency_key: str,
    ) -> MetaCampaignStatus: ...
