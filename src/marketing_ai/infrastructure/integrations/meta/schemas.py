"""Validate untrusted MCP read responses before Meta gateway mapping."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator


class AdAccountPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=255)
    name: str = Field(min_length=1, max_length=255)
    currency: str = Field(min_length=1, max_length=8)
    status: str = Field(min_length=1, max_length=32)


class AdAccountsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    accounts: tuple[AdAccountPayload, ...]


class CampaignInsightsPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    campaign_id: str = Field(min_length=1, max_length=255)
    account_id: str = Field(min_length=1, max_length=255)
    date_start: date
    date_end: date
    spend_centimes: StrictInt = Field(ge=0)
    impressions: StrictInt = Field(ge=0)
    clicks: StrictInt = Field(ge=0)
    purchase_value_centimes: StrictInt | None = Field(default=None, ge=0, lt=1 << 63)
    purchases: StrictInt | None = Field(default=None, ge=0, lt=1 << 63)
    reporting_timezone: str | None = Field(default=None, min_length=1, max_length=64)


class CampaignInsightsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    insights: CampaignInsightsPayload


class PausedCampaignPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    account_id: str = Field(min_length=1, max_length=255)
    campaign_id: str | None = Field(default=None, min_length=1, max_length=255)
    ad_set_id: str | None = Field(default=None, min_length=1, max_length=255)
    creative_id: str | None = Field(default=None, min_length=1, max_length=255)
    ad_id: str | None = Field(default=None, min_length=1, max_length=255)
    status: str = Field(pattern="^(PAUSED|PARTIAL)$")

    @model_validator(mode="after")
    def require_ids_for_paused(self) -> "PausedCampaignPayload":
        if self.status == "PAUSED" and not all(
            (self.campaign_id, self.ad_set_id, self.creative_id, self.ad_id)
        ):
            raise ValueError("Paused publication requires all external identifiers")
        return self


class PausedCampaignResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    publication: PausedCampaignPayload


class ReconciliationPublicationResponse(BaseModel):
    """An allowlisted lookup result keyed by the original external idempotency key."""

    model_config = ConfigDict(extra="forbid")

    publication: PausedCampaignPayload | None


class CampaignStatusPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    account_id: str = Field(min_length=1, max_length=255)
    campaign_id: str = Field(min_length=1, max_length=255)
    status: str = Field(pattern="^(PAUSED|ACTIVE)$")


class CampaignStatusResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    campaign: CampaignStatusPayload
