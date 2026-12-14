"""Read-only minimal product supplement using existing Catalog/Inventory clients.

Selects numeric stock/margin only and verifies scope; no titles, PII or writes.
API context composition uses it. Contract/no-PII and AI evaluation tests cover it.
"""

from fractions import Fraction
from uuid import UUID

from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.diagnosis import ProductDiagnosisFacts
from marketing_ai.infrastructure.integrations.catalog.client import CatalogClient
from marketing_ai.infrastructure.integrations.inventory.client import InventoryClient


class DiagnosisProductReader:
    def __init__(self, *, catalog: CatalogClient | None, inventory: InventoryClient | None) -> None:
        self.catalog, self.inventory = catalog, inventory

    async def read(self, *, seller_id: UUID, product_id: UUID) -> ProductDiagnosisFacts:
        stock, margin = None, None
        if self.catalog is not None:
            product = await self.catalog.get_product(seller_id=seller_id, product_id=product_id)
            if product.seller_id != seller_id or product.product_id != product_id:
                raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
            margin = Fraction(product.gross_margin_pct)
        if self.inventory is not None:
            inventory = await self.inventory.get_summary(seller_id=seller_id, product_id=product_id)
            if inventory.seller_id != seller_id or inventory.product_id != product_id:
                raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
            stock = inventory.available_units
        return ProductDiagnosisFacts(seller_id, product_id, stock, margin)
