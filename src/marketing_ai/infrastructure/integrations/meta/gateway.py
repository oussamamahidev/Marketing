"""Map validated, allowlisted MCP responses into the Meta domain gateway."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from pydantic import ValidationError

from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.meta_gateway import (
    MetaAdAccount,
    MetaCampaignInsights,
    MetaPausedCampaign,
    MetaPausedCampaignRequest,
)
from marketing_ai.infrastructure.integrations.meta.mcp_client import MetaMcpClient
from marketing_ai.infrastructure.integrations.meta.mutations import MetaMutationClient
from marketing_ai.infrastructure.integrations.meta.schemas import (
    AdAccountsResponse,
    CampaignInsightsResponse,
    PausedCampaignResponse,
)


class MetaMcpGateway:
    def __init__(
        self, client: MetaMcpClient, mutation_client: MetaMutationClient | None = None
    ) -> None:
        self._client = client
        self._mutation_client = mutation_client

    async def list_ad_accounts(
        self, *, seller_id: UUID, credential_reference: str
    ) -> tuple[MetaAdAccount, ...]:
        del seller_id
        try:
            payload = AdAccountsResponse.model_validate(
                await self._client.list_ad_accounts(credential_reference=credential_reference)
            )
        except ValidationError:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE) from None
        return tuple(
            MetaAdAccount(
                external_account_id=item.id,
                name=item.name,
                currency=item.currency,
                is_active=item.status == "ACTIVE",
            )
            for item in payload.accounts
        )

    async def get_campaign_insights(
        self,
        *,
        seller_id: UUID,
        credential_reference: str,
        external_account_id: str,
        external_campaign_id: str,
        date_start: date,
        date_end: date,
    ) -> MetaCampaignInsights:
        del seller_id
        try:
            payload = CampaignInsightsResponse.model_validate(
                await self._client.get_campaign_insights(
                    credential_reference=credential_reference,
                    account_id=external_account_id,
                    campaign_id=external_campaign_id,
                    date_start=date_start.isoformat(),
                    date_end=date_end.isoformat(),
                )
            ).insights
        except ValidationError:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE) from None
        if payload.account_id != external_account_id or payload.campaign_id != external_campaign_id:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        if (
            payload.date_start != date_start
            or payload.date_end != date_end
            or date_end < date_start
        ):
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        return MetaCampaignInsights(
            external_campaign_id=payload.campaign_id,
            external_account_id=payload.account_id,
            date_start=payload.date_start,
            date_end=payload.date_end,
            spend_centimes=payload.spend_centimes,
            impressions=payload.impressions,
            clicks=payload.clicks,
        )

    async def create_paused_campaign(
        self,
        *,
        seller_id: UUID,
        credential_reference: str,
        request: MetaPausedCampaignRequest,
    ) -> MetaPausedCampaign:
        del seller_id
        if self._mutation_client is None:
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)
        try:
            payload = PausedCampaignResponse.model_validate(
                await self._mutation_client.create_paused_campaign(
                    credential_reference=credential_reference, request=request
                )
            ).publication
        except ValidationError:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE) from None
        if payload.account_id != request.external_account_id:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        return MetaPausedCampaign(
            external_account_id=payload.account_id,
            external_campaign_id=payload.campaign_id,
            external_ad_set_id=payload.ad_set_id,
            external_creative_id=payload.creative_id,
            external_ad_id=payload.ad_id,
            status=payload.status,
        )
