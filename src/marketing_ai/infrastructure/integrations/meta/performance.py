"""Compose one read against an active, unexpired seller/account vault binding.

The scheduler supplies no credential references. Resolver factories are trusted
deployment configuration, never task payload. Tested through worker integration.
"""

from datetime import datetime
from importlib import import_module
from typing import cast

from marketing_ai.application.campaigns.sync_performance import SyncTarget
from marketing_ai.core.config import ConfigurationError, Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.meta_gateway import MetaAdsGateway, MetaCampaignInsights
from marketing_ai.infrastructure.database.repositories.meta_connections import (
    MetaConnectionRepository,
)
from marketing_ai.infrastructure.integrations.meta.mcp_client import CredentialResolver


def load_credential_resolver(settings: Settings) -> CredentialResolver:
    if not settings.META_MCP_BASE_URL:
        raise ConfigurationError(
            "Performance sync requires Meta endpoint and protected-vault resolver factory"
        )
    return load_read_resolver(settings)


def load_read_resolver(settings: Settings) -> CredentialResolver:
    name = settings.META_CREDENTIAL_RESOLVER_FACTORY
    if not name or not (settings.META_MCP_BASE_URL or settings.META_GRAPH_VERSION):
        raise ConfigurationError(
            "Meta reads require a configured transport and protected-vault resolver factory"
        )
    try:
        module, attribute = name.split(":")
        factory = getattr(import_module(module), attribute)
        resolver = factory(settings)
        if not callable(getattr(resolver, "resolve", None)):
            raise ValueError
    except Exception:
        raise ConfigurationError("Invalid protected-vault resolver factory") from None
    return cast(CredentialResolver, resolver)


class ConnectedPerformanceReader:
    def __init__(self, connections: MetaConnectionRepository, gateway: MetaAdsGateway) -> None:
        self.connections = connections
        self.gateway = gateway

    async def read(
        self, *, target: SyncTarget, bucket: datetime, now: datetime
    ) -> MetaCampaignInsights:
        connection = await self.connections.get_connected_for_ad_account(
            seller_id=target.seller_id, external_account_id=target.external_account_id, now=now
        )
        if (
            connection is None
            or not connection.credential_reference
            or not {"ads_read", "ads_management"}.intersection(connection.scopes)
        ):
            raise ApplicationError(ErrorCode.FORBIDDEN)
        return await self.gateway.get_campaign_insights(
            seller_id=target.seller_id,
            credential_reference=connection.credential_reference,
            external_account_id=target.external_account_id,
            external_campaign_id=target.external_campaign_id,
            date_start=bucket.date(),
            date_end=bucket.date(),
        )
