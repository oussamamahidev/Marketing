"""Map validated, allowlisted MCP responses into the Meta domain gateway."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from pydantic import ValidationError

from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.core.telemetry import traced
from marketing_ai.domain.advertising.meta_gateway import (
    MetaAdAccount,
    MetaCampaignInsights,
    MetaCampaignStatus,
    MetaPausedCampaign,
    MetaPausedCampaignRequest,
)
from marketing_ai.infrastructure.integrations.meta.mcp_client import MetaMcpClient
from marketing_ai.infrastructure.integrations.meta.mutations import MetaMutationClient
from marketing_ai.infrastructure.integrations.meta.schemas import (
    AdAccountsResponse,
    CampaignInsightsResponse,
    CampaignStatusResponse,
    PausedCampaignResponse,
    ReconciliationPublicationResponse,
)


class MetaMcpGateway:
    def __init__(
        self, client: MetaMcpClient, mutation_client: MetaMutationClient | None = None
    ) -> None:
        self._client = client
        self._mutation_client = mutation_client

    @traced("meta.accounts")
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

    @traced("meta.insights")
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
            purchase_value_centimes=payload.purchase_value_centimes,
            purchases=payload.purchases,
            reporting_timezone=payload.reporting_timezone,
        )

    @traced("meta.reconcile")
    async def find_paused_campaign(
        self,
        *,
        seller_id: UUID,
        credential_reference: str,
        external_account_id: str,
        idempotency_key: str,
    ) -> MetaPausedCampaign | None:
        del seller_id
        try:
            publication = ReconciliationPublicationResponse.model_validate(
                await self._client.find_paused_campaign(
                    credential_reference=credential_reference,
                    account_id=external_account_id,
                    idempotency_key=idempotency_key,
                )
            ).publication
        except ValidationError:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE) from None
        if publication is None:
            return None
        if publication.account_id != external_account_id:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        return MetaPausedCampaign(
            external_account_id=publication.account_id,
            external_campaign_id=publication.campaign_id,
            external_ad_set_id=publication.ad_set_id,
            external_creative_id=publication.creative_id,
            external_ad_id=publication.ad_id,
            status=publication.status,
        )

    @traced("meta.pause")
    async def pause_campaign(
        self,
        *,
        seller_id: UUID,
        credential_reference: str,
        external_account_id: str,
        external_campaign_id: str,
        idempotency_key: str,
    ) -> MetaCampaignStatus:
        return await self._change_campaign_status(
            seller_id=seller_id,
            credential_reference=credential_reference,
            external_account_id=external_account_id,
            external_campaign_id=external_campaign_id,
            idempotency_key=idempotency_key,
            desired_status="PAUSED",
        )

    @traced("meta.resume")
    async def resume_campaign(
        self,
        *,
        seller_id: UUID,
        credential_reference: str,
        external_account_id: str,
        external_campaign_id: str,
        idempotency_key: str,
    ) -> MetaCampaignStatus:
        return await self._change_campaign_status(
            seller_id=seller_id,
            credential_reference=credential_reference,
            external_account_id=external_account_id,
            external_campaign_id=external_campaign_id,
            idempotency_key=idempotency_key,
            desired_status="ACTIVE",
        )

    async def _change_campaign_status(
        self,
        *,
        seller_id: UUID,
        credential_reference: str,
        external_account_id: str,
        external_campaign_id: str,
        idempotency_key: str,
        desired_status: str,
    ) -> MetaCampaignStatus:
        del seller_id
        if self._mutation_client is None:
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)
        try:
            raw = (
                await self._mutation_client.pause_campaign(
                    credential_reference=credential_reference,
                    external_account_id=external_account_id,
                    external_campaign_id=external_campaign_id,
                    idempotency_key=idempotency_key,
                )
                if desired_status == "PAUSED"
                else await self._mutation_client.resume_campaign(
                    credential_reference=credential_reference,
                    external_account_id=external_account_id,
                    external_campaign_id=external_campaign_id,
                    idempotency_key=idempotency_key,
                )
            )
            campaign = CampaignStatusResponse.model_validate(raw).campaign
        except ValidationError:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE) from None
        if (
            campaign.account_id != external_account_id
            or campaign.campaign_id != external_campaign_id
            or campaign.status != desired_status
        ):
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        return MetaCampaignStatus(
            external_account_id=campaign.account_id,
            external_campaign_id=campaign.campaign_id,
            status=campaign.status,
        )

    @traced("meta.publish")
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
