"""Bind direct reads to one approved operator and a live seller-owned vault reference."""

from dataclasses import dataclass
from datetime import UTC, date, datetime
from uuid import UUID

from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.meta_gateway import MetaAdAccount, MetaCampaignInsights
from marketing_ai.domain.identity.permissions import Permission
from marketing_ai.domain.identity.principal import Principal
from marketing_ai.infrastructure.database.repositories.meta_connections import (
    MetaConnectionRepository,
)
from marketing_ai.infrastructure.integrations.meta.graph_reads import GraphReads
from marketing_ai.infrastructure.integrations.meta.mcp_client import CredentialResolver


@dataclass(frozen=True)
class DirectReads:
    reader: GraphReads
    resolver: CredentialResolver
    seller_id: UUID
    user_id: UUID

    async def authorize(
        self, principal: Principal, connections: MetaConnectionRepository
    ) -> "AuthorizedReads":
        if (
            not principal.has_permission(Permission.ADS_READ)
            or principal.seller_id != self.seller_id
            or principal.user_id != self.user_id
        ):
            raise ApplicationError(ErrorCode.FORBIDDEN)
        connection = await connections.get_connected_for_ad_account(
            seller_id=self.seller_id,
            external_account_id=self.reader.target.account_id,
            now=datetime.now(UTC),
        )
        if (
            not connection
            or not connection.credential_reference
            or "ads_read" not in connection.scopes
        ):
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        return AuthorizedReads(self, connection.credential_reference)


@dataclass(frozen=True, repr=False)
class AuthorizedReads:
    binding: DirectReads
    reference: str

    def token(self, seller_id: UUID) -> str:
        if seller_id != self.binding.seller_id:
            raise ApplicationError(ErrorCode.FORBIDDEN)
        try:
            return self.binding.resolver.resolve(self.reference)
        except Exception:
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None


@dataclass(frozen=True)
class GraphAccounts:
    access: AuthorizedReads

    async def execute(self, *, seller_id: UUID) -> tuple[MetaAdAccount, ...]:
        return (await self.access.binding.reader.account(self.access.token(seller_id)),)


@dataclass(frozen=True)
class GraphInsights:
    access: AuthorizedReads

    async def execute(
        self,
        *,
        seller_id: UUID,
        external_account_id: str,
        external_campaign_id: str,
        date_start: date,
        date_end: date,
    ) -> MetaCampaignInsights:
        reader = self.access.binding.reader
        if external_account_id != reader.target.account_id:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        return await reader.insights(
            self.access.token(seller_id), external_campaign_id, date_start, date_end
        )
