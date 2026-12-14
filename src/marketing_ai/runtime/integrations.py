"""Wire configured real adapters into the normal app and clean up owned clients.

No QA simulator, in-memory vault, fabricated credentials, or default AI answers.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from importlib import import_module
from uuid import UUID

import httpx2
from fastapi import FastAPI

from marketing_ai.application.admin.controls import WriteAuditContext
from marketing_ai.application.context.product_context import (
    ProductAdvertisingContext,
    ProductAdvertisingContextService,
)
from marketing_ai.application.meta.linked_graph_reads import DirectReads
from marketing_ai.core.config import ConfigurationError, Settings
from marketing_ai.infrastructure.crypto.token_vault import EnvelopeTokenVault
from marketing_ai.infrastructure.database.repositories.audit import ControlRepository
from marketing_ai.infrastructure.database.session import Database
from marketing_ai.infrastructure.integrations.catalog.client import CatalogClient
from marketing_ai.infrastructure.integrations.content_hub.client import ContentHubClient
from marketing_ai.infrastructure.integrations.inventory.client import InventoryClient
from marketing_ai.infrastructure.integrations.meta.gateway import MetaMcpGateway
from marketing_ai.infrastructure.integrations.meta.graph_reads import GraphReads, GraphTarget
from marketing_ai.infrastructure.integrations.meta.mcp_client import (
    MetaMcpClient,
    MetaReadClientConfig,
)
from marketing_ai.infrastructure.integrations.meta.mutations import MetaMutationClient
from marketing_ai.infrastructure.integrations.meta.performance import (
    load_credential_resolver,
    load_read_resolver,
)
from marketing_ai.infrastructure.integrations.orders.client import OrdersClient
from marketing_ai.infrastructure.llm.client import LlmClient
from marketing_ai.infrastructure.llm.openai_transport import OpenAiTransport


class ProductContextLoader:
    def __init__(self, service: ProductAdvertisingContextService) -> None:
        self.service = service

    async def load(
        self, *, seller_id: UUID, product_id: UUID, creative_id: UUID
    ) -> ProductAdvertisingContext:
        return await self.service.get_context(
            seller_id=seller_id, product_id=product_id, creative_id=creative_id
        )


class SqlWriteControl:
    def __init__(self, database: Database, settings: Settings) -> None:
        self.database, self.settings = database, settings

    async def assert_allowed(self, *, context: WriteAuditContext | None = None) -> None:
        async with self.database.session() as session:
            await ControlRepository(
                session, self.settings.DATABASE_READINESS_TIMEOUT_SECONDS
            ).assert_allowed(context=context)
            await session.commit()


@asynccontextmanager
async def configured_integrations(
    app: FastAPI, settings: Settings, database: Database
) -> AsyncIterator[None]:
    installed: list[str] = []
    async with httpx2.AsyncClient(trust_env=False) as http:

        def install(name: str, value: object) -> None:
            # A caller-provided composition port remains caller owned.
            if getattr(app.state, name, None) is None:
                setattr(app.state, name, value)
                installed.append(name)

        try:
            if all(
                (
                    settings.CATALOG_SERVICE_BASE_URL,
                    settings.INVENTORY_SERVICE_BASE_URL,
                    settings.ORDERS_SERVICE_BASE_URL,
                    settings.CONTENT_HUB_SERVICE_BASE_URL,
                )
            ):
                service = ProductAdvertisingContextService(
                    catalog=CatalogClient.from_settings(settings=settings, http_client=http),
                    inventory=InventoryClient.from_settings(settings=settings, http_client=http),
                    orders=OrdersClient.from_settings(settings=settings, http_client=http),
                    content_hub=ContentHubClient.from_settings(settings=settings, http_client=http),
                )
                install("ai_context_loader", ProductContextLoader(service))
            if settings.OPENAI_ENABLED:
                install("llm_provider", LlmClient(OpenAiTransport(settings, http)))
            if settings.META_TOKEN_VAULT_FACTORY:
                try:
                    module, name = settings.META_TOKEN_VAULT_FACTORY.split(":")
                    vault = getattr(import_module(module), name)(settings)
                    if not isinstance(vault, EnvelopeTokenVault):
                        raise ValueError
                except Exception:
                    raise ConfigurationError(
                        "META_TOKEN_VAULT_FACTORY must supply a protected EnvelopeTokenVault"
                    ) from None
                install("meta_token_vault", vault)
            if settings.META_GRAPH_VERSION:
                assert (
                    settings.META_GRAPH_ACCOUNT_ID
                    and settings.META_GRAPH_SELLER_ID
                    and settings.META_GRAPH_USER_ID
                )
                target = GraphTarget(
                    version=settings.META_GRAPH_VERSION, account_id=settings.META_GRAPH_ACCOUNT_ID
                )
                install(
                    "meta_graph_reads",
                    DirectReads(
                        GraphReads(target, http, settings.META_WRITE_TIMEOUT_SECONDS),
                        load_read_resolver(settings),
                        settings.META_GRAPH_SELLER_ID,
                        settings.META_GRAPH_USER_ID,
                    ),
                )
            if settings.META_MCP_BASE_URL and settings.META_CREDENTIAL_RESOLVER_FACTORY:
                resolver = load_credential_resolver(settings)
                config = MetaReadClientConfig(
                    settings.META_MCP_BASE_URL,
                    settings.META_WRITE_TIMEOUT_SECONDS,
                    settings.MAX_RETRIES_META_WRITE,
                )
                # The gateway defaults to reads. Explicit writes also pass the SQL barrier.
                mutation = None
                if settings.META_LIVE_WRITES_ENABLED:
                    mutation = MetaMutationClient(
                        config=config,
                        http_client=http,
                        credential_resolver=resolver,
                        writes=SqlWriteControl(database, settings),
                    )
                install(
                    "meta_ads_gateway",
                    MetaMcpGateway(
                        MetaMcpClient(
                            config=config, http_client=http, credential_resolver=resolver
                        ),
                        mutation,
                    ),
                )
            yield
        finally:
            for name in installed:
                delattr(app.state, name)
