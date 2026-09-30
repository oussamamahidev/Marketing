"""Read campaign insights only through a seller's connected account."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from marketing_ai.application.meta.list_ad_accounts import ConnectionReader, credential_references
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.meta_gateway import MetaAdsGateway, MetaCampaignInsights


class GetCampaignInsights:
    def __init__(self, *, connections: ConnectionReader, gateway: MetaAdsGateway) -> None:
        self._connections = connections
        self._gateway = gateway

    async def execute(
        self,
        *,
        seller_id: UUID,
        external_account_id: str,
        external_campaign_id: str,
        date_start: date,
        date_end: date,
    ) -> MetaCampaignInsights:
        if not external_account_id or not external_campaign_id or date_end < date_start:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        references = credential_references(await self._connections.list(seller_id=seller_id))
        if not references:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        for reference in references:
            accounts = await self._gateway.list_ad_accounts(
                seller_id=seller_id, credential_reference=reference
            )
            if external_account_id in {account.external_account_id for account in accounts}:
                return await self._gateway.get_campaign_insights(
                    seller_id=seller_id,
                    credential_reference=reference,
                    external_account_id=external_account_id,
                    external_campaign_id=external_campaign_id,
                    date_start=date_start,
                    date_end=date_end,
                )
        raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
