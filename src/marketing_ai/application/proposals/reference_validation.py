"""Compose seller-scoped read ports to validate draft references before persistence."""

from __future__ import annotations

import asyncio
from typing import Protocol
from uuid import UUID

from marketing_ai.application.context.product_context import (
    CatalogProductReader,
    CreativeReader,
)
from marketing_ai.core.errors import ApplicationError, ErrorCode


class AdAccountLink(Protocol):
    seller_id: UUID
    external_account_id: str
    currency: str


class AdAccountLinkReader(Protocol):
    async def get_active_ad_account(
        self, *, seller_id: UUID, external_account_id: str
    ) -> AdAccountLink | None: ...


class DraftReferences:
    """Require every input to resolve in the same seller boundary."""

    def __init__(
        self,
        *,
        catalog: CatalogProductReader,
        content_hub: CreativeReader,
        ad_accounts: AdAccountLinkReader,
        platform_currency: str,
    ) -> None:
        self._catalog = catalog
        self._content_hub = content_hub
        self._ad_accounts = ad_accounts
        self._platform_currency = platform_currency

    async def validate(
        self, *, seller_id: UUID, product_id: UUID, creative_id: UUID, ad_account_id: str
    ) -> None:
        product, creative, ad_account = await asyncio.gather(
            self._catalog.get_product(seller_id=seller_id, product_id=product_id),
            self._content_hub.get_creative(seller_id=seller_id, creative_id=creative_id),
            self._ad_accounts.get_active_ad_account(
                seller_id=seller_id, external_account_id=ad_account_id
            ),
        )
        if ad_account is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if (
            product.seller_id != seller_id
            or product.product_id != product_id
            or creative.seller_id != seller_id
            or creative.creative_id != creative_id
            or ad_account.seller_id != seller_id
            or ad_account.external_account_id != ad_account_id
        ):
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if ad_account.currency != self._platform_currency:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
