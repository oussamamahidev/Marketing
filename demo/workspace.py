"""Loopback-only isolated seller workspace. Never imported by the normal service."""

import base64
import hmac
import json
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import httpx2
from fastapi import Depends, HTTPException, Request
from fixtures import (
    ACCOUNT,
    CREATIVES,
    PRODUCTS,
    SAMPLE,
    SELLER,
    SESSION,
    USER,
    SimulatedModel,
    resolver,
)
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.engine import make_url

from marketing_ai.api.dependencies import get_session, require_permission
from marketing_ai.api.v1.meta_connections import get_state_signer
from marketing_ai.application.campaigns.sync_performance import performance_bucket
from marketing_ai.application.meta.connect import ConnectMeta
from marketing_ai.application.proposals.request_approval import material_execution_payload
from marketing_ai.core.config import load_settings
from marketing_ai.domain.advertising.policies import execution_payload_hash
from marketing_ai.domain.identity.permissions import Permission
from marketing_ai.infrastructure.database.models import (
    ApprovalModel,
    CampaignDraftModel,
    CampaignExecutionModel,
    MetaAdAccountLinkModel,
)
from marketing_ai.infrastructure.database.repositories.meta_connections import (
    MetaConnectionRepository,
)
from marketing_ai.infrastructure.integrations.meta.gateway import MetaMcpGateway
from marketing_ai.infrastructure.integrations.meta.mcp_client import (
    MetaMcpClient,
    MetaReadClientConfig,
)
from marketing_ai.infrastructure.integrations.meta.mutations import MetaMutationClient
from marketing_ai.main import create_app
from marketing_ai.runtime.integrations import SqlWriteControl
from marketing_ai.workers.campaign_sync import run_campaign_sync


def encode(obj):
    raw = json.dumps(obj).encode() if isinstance(obj, dict) else obj
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def session_token(s):
    payload = dict(
        iss=s.IDENTITY_JWT_ISSUER,
        aud=s.IDENTITY_JWT_AUDIENCE,
        sub=str(USER),
        seller_id=str(SELLER),
        roles=["ads_manager", "ads_approver"],
        exp=int(time.time()) + 3600,
    )
    signed = encode({"alg": "HS256", "typ": "JWT"}) + "." + encode(payload)
    return (
        signed
        + "."
        + encode(
            hmac.digest(
                s.IDENTITY_JWT_HS256_SECRET.get_secret_value().encode(), signed.encode(), "sha256"
            )
        )
    )


def lifecycle(db, s):
    return ConnectMeta(
        repository=MetaConnectionRepository(db),
        vault=resolver(s),
        state_signer=get_state_signer(s),
        platform_currency=s.PLATFORM_CURRENCY,
    )


async def connect(db, s, state, connection_id):
    now = datetime.now(UTC)
    try:
        parsed = get_state_signer(s).verify(state, now=now)
    except ValueError:
        raise HTTPException(409) from None
    if (parsed.connection_id, parsed.seller_id, parsed.session_id) != (
        connection_id,
        SELLER,
        SESSION,
    ):
        raise HTTPException(409)
    # Reconnection reuses the demo account's unique link, never a live binding.
    link = await db.scalar(
        select(MetaAdAccountLinkModel)
        .where(
            MetaAdAccountLinkModel.seller_id == SELLER,
            MetaAdAccountLinkModel.external_account_id == ACCOUNT,
        )
        .with_for_update()
    )
    if link:
        if link.is_active:
            raise HTTPException(409, "Demo account already connected")
        await db.delete(link)
        await db.flush()
    await lifecycle(db, s).complete(
        seller_id=SELLER,
        state=state,
        access_token="simulated",
        external_user_id="simulation",
        expires_at=now + timedelta(days=365),
        account_id=ACCOUNT,
        account_currency="MAD",
        now=now,
    )


async def history(database, s):
    now = datetime.now(UTC)
    async with database.session() as db:
        connections = await MetaConnectionRepository(db).list(seller_id=SELLER)
        if not connections:
            started = await lifecycle(db, s).start(
                seller_id=SELLER, session_id=SESSION, scopes=("ads_read", "ads_management"), now=now
            )
            await connect(db, s, started.state, started.connection_id)
        elif not any(c.status == "CONNECTED" and c.expires_at > now for c in connections):
            return
        if not await db.get(CampaignDraftModel, SAMPLE):
            created = now - timedelta(days=s.PROFITABILITY_ATTRIBUTION_WINDOW_DAYS + 1)
            draft = CampaignDraftModel(
                draft_id=SAMPLE,
                seller_id=SELLER,
                product_id=UUID(PRODUCTS[0]["productId"]),
                creative_id=UUID(CREATIVES[0]["creativeId"]),
                ad_account_id=ACCOUNT,
                goal="SALES",
                budget_centimes=s.money_centimes("MAX_DAILY_BUDGET_MAD"),
                instructions="Synthetic history",
                version=5,
                status="PUBLISHED",
                created_at=created,
                updated_at=created,
            )
            digest = execution_payload_hash(material_execution_payload(draft)).digest
            draft.payload_digest = digest
            db.add(draft)
            await db.flush()
            approval = uuid4()
            db.add(
                ApprovalModel(
                    approval_id=approval,
                    seller_id=SELLER,
                    draft_id=SAMPLE,
                    requested_by=USER,
                    proposal_version=1,
                    payload_hash=digest,
                    status="CONSUMED",
                    requested_at=created,
                    decided_at=created,
                    decided_by=USER,
                    expires_at=created + timedelta(minutes=s.APPROVAL_PAYLOAD_TTL_MINUTES),
                )
            )
            await db.flush()
            db.add(
                CampaignExecutionModel(
                    seller_id=SELLER,
                    draft_id=SAMPLE,
                    approval_id=approval,
                    requested_by=USER,
                    idempotency_key="sim-history",
                    payload_hash=digest,
                    status="PUBLISHED",
                    requested_at=created,
                    updated_at=created,
                    external_campaign_id="sim_history",
                    external_status="ACTIVE",
                )
            )
        await db.commit()
    # Reuse the actual sync, including Redis coordination, idempotency and Orders validation.
    for age in reversed(
        range(min(s.SYNC_BACKFILL_MAX_DAYS, s.PROFITABILITY_ATTRIBUTION_WINDOW_DAYS))
    ):
        bucket = performance_bucket(now - timedelta(days=age), s.PERFORMANCE_SYNC_INTERVAL_MINUTES)
        await run_campaign_sync(
            s,
            seller_id=SELLER,
            campaign_id=SAMPLE,
            bucket=bucket,
            now=min(now, bucket + timedelta(days=1)),
        )


class Completion(BaseModel):
    state: str
    connection_id: UUID


def create_demo():
    s = load_settings()
    url = make_url(s.DATABASE_URL.get_secret_value())
    if (
        s.ENVIRONMENT != "local"
        or s.IDENTITY_JWT_AUDIENCE != "atlas-simulation"
        or s.IDENTITY_JWT_ISSUER != "https://identity.demo.invalid"
        or s.OPENAI_ENABLED
        or s.OPENAI_API_KEY
        or s.META_LIVE_WRITES_ENABLED
        or s.META_TOKEN_VAULT_FACTORY
        or (url.host, url.database) != ("demo-db", "atlas_demo")
        or s.REDIS_URL.get_secret_value() != "redis://demo-redis:6379/0"
        or s.META_CREDENTIAL_RESOLVER_FACTORY != "fixtures:resolver"
        or {
            s.CATALOG_SERVICE_BASE_URL,
            s.INVENTORY_SERVICE_BASE_URL,
            s.ORDERS_SERVICE_BASE_URL,
            s.CONTENT_HUB_SERVICE_BASE_URL,
            s.META_MCP_BASE_URL,
        }
        != {"http://providers:9000"}
    ):
        raise RuntimeError("Demo requires its own private stack")
    app = create_app(s)
    app.title = "SIMULATED workspace"
    lifespan = app.router.lifespan_context

    @asynccontextmanager
    async def demo_lifespan(application):
        async with lifespan(application), httpx2.AsyncClient(trust_env=False) as http:
            db = app.state.database
            app.state.llm_provider = SimulatedModel()
            app.state.meta_token_vault = resolver(s)
            config = MetaReadClientConfig(s.META_MCP_BASE_URL, s.META_WRITE_TIMEOUT_SECONDS, 0)
            args = dict(config=config, http_client=http, credential_resolver=resolver(s))
            app.state.meta_ads_gateway = MetaMcpGateway(
                MetaMcpClient(**args), MetaMutationClient(**args, writes=SqlWriteControl(db, s))
            )
            await history(db, s)
            yield

    app.router.lifespan_context = demo_lifespan

    @app.post("/demo/session")
    async def session(request: Request):
        if (
            request.headers.get("origin") != "http://127.0.0.1:5174"
            or request.headers.get("X-Atlas-Demo") != "1"
        ):
            raise HTTPException(403)
        return dict(
            session=dict(
                sellerId=str(SELLER),
                principalId=str(USER),
                sessionId=str(SESSION),
                roles=["ads_manager", "ads_approver"],
                displayName="Demo seller",
                sellerName="Atlas · Simulation",
            ),
            token=session_token(s),
            products=PRODUCTS,
            creatives=CREATIVES,
        )

    @app.post("/demo/complete")
    async def complete(
        body: Completion,
        principal=Depends(require_permission(Permission.ADS_MANAGE)),
        db=Depends(get_session),
    ):
        if principal.seller_id != SELLER or principal.user_id != USER:
            raise HTTPException(403)
        await connect(db, s, body.state, body.connection_id)
        await db.commit()
        return {"status": "simulated"}

    return app
