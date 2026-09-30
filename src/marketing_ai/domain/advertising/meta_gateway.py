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


class MetaAdsGateway(Protocol):
    """Expose only seller-authorized reads and one paused composite write."""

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

    async def create_paused_campaign(
        self,
        *,
        seller_id: UUID,
        credential_reference: str,
        request: MetaPausedCampaignRequest,
    ) -> MetaPausedCampaign: ...
