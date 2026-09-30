"""List accounts accessible through every connected seller Meta credential."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.meta_gateway import MetaAdAccount, MetaAdsGateway


class ConnectionReader(Protocol):
    async def list(self, *, seller_id: UUID) -> tuple[object, ...]: ...


def credential_references(connections: tuple[object, ...]) -> tuple[str, ...]:
    """Return unique usable references without exposing connection model details."""
    references = tuple(
        value
        for connection in connections
        if getattr(connection, "status", None) == "CONNECTED"
        and isinstance((value := getattr(connection, "credential_reference", None)), str)
        and value
    )
    return tuple(dict.fromkeys(references))


class ListAdAccounts:
    def __init__(self, *, connections: ConnectionReader, gateway: MetaAdsGateway) -> None:
        self._connections = connections
        self._gateway = gateway

    async def execute(self, *, seller_id: UUID) -> tuple[MetaAdAccount, ...]:
        references = credential_references(await self._connections.list(seller_id=seller_id))
        if not references:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        accounts: dict[str, MetaAdAccount] = {}
        for reference in references:
            for account in await self._gateway.list_ad_accounts(
                seller_id=seller_id, credential_reference=reference
            ):
                accounts.setdefault(account.external_account_id, account)
        return tuple(accounts.values())
