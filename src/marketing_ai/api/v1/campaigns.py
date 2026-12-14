"""Thin authenticated seller campaign list/detail/action HTTP handlers.

PURPOSE: expose safe campaign visibility and deterministic user-triggered status actions.
RESPONSIBILITY: parse and authorize HTTP requests, invoke application use cases, and commit transactions.
DEPENDENCIES: API dependencies, campaign application services, database adapters, and typed schemas.
USED BY: api.v1.router.
TESTED BY: tests/api/test_campaigns.py and tests/security/test_campaign_idor.py.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Annotated, Protocol, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.api.dependencies import (
    get_authenticated_principal,
    get_seller_context,
    get_session,
    get_settings,
    require_permission,
)
from marketing_ai.api.schemas.campaigns import CampaignActionOut, CampaignListOut, CampaignOut
from marketing_ai.application.audit.service import AuditService, SafeState
from marketing_ai.application.campaigns.get_campaign import GetCampaign
from marketing_ai.application.campaigns.list_campaigns import (
    CampaignBusinessStatus,
    CampaignFilters,
    CampaignPage,
    CampaignPagination,
    CampaignView,
    ListCampaigns,
)
from marketing_ai.application.campaigns.pause import (
    CampaignActionAuditHook,
    CampaignActionResult,
    PauseCampaign,
)
from marketing_ai.application.campaigns.resume import ResumeCampaign
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.meta_gateway import MetaAdsGateway
from marketing_ai.domain.identity.permissions import Permission
from marketing_ai.domain.identity.principal import Principal, SellerContext
from marketing_ai.infrastructure.database.repositories.audit import (
    AuditRepository,
    ControlRepository,
)
from marketing_ai.infrastructure.database.repositories.campaign_drafts import (
    CampaignDraftRepository,
)
from marketing_ai.infrastructure.database.repositories.campaigns import CampaignReadModelRepository
from marketing_ai.infrastructure.database.repositories.executions import ExecutionRepository
from marketing_ai.infrastructure.database.repositories.meta_connections import (
    MetaConnectionRepository,
)

router = APIRouter(prefix="/api/v1/campaigns", tags=["campaigns"])
logger = logging.getLogger(__name__)


class CampaignActionRateLimitHook(Protocol):
    async def check(self, *, seller_id: UUID) -> None: ...


class _AdmittedCampaignActionRateLimit:
    def __init__(self, request: Request) -> None:
        self.request = request

    async def check(self, *, seller_id: UUID) -> None:
        if getattr(self.request.state, "rate_limit_checked", None) != seller_id:
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)


class _SqlCampaignActionAudit:
    def __init__(self, session: AsyncSession) -> None:
        self.service = AuditService(AuditRepository(session))

    async def record(
        self,
        *,
        seller_id: UUID,
        actor_id: UUID,
        campaign_id: UUID,
        action: str,
        outcome: str,
        now: datetime,
    ) -> None:
        from marketing_ai.core.logging import request_id_context

        request_id = request_id_context.get()
        await self.service.record(
            action=f"CAMPAIGN_{action}_{outcome.upper()}",
            object_type="campaign_drafts",
            object_id=campaign_id,
            actor_id=actor_id,
            seller_id=seller_id,
            before=SafeState(),
            after=SafeState(status=outcome),
            request_id=UUID(request_id) if request_id else None,
            now=now,
        )


def _pagination(settings: Settings) -> CampaignPagination:
    return CampaignPagination(
        default_page_size=settings.DEFAULT_PAGE_SIZE,
        maximum_page_size=settings.MAX_PAGE_SIZE,
    )


async def get_list_campaigns_service(
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ListCampaigns:
    return ListCampaigns(CampaignReadModelRepository(session), _pagination(settings))


async def get_campaign_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> GetCampaign:
    return GetCampaign(CampaignReadModelRepository(session))


async def get_campaign_action_gateway(request: Request) -> MetaAdsGateway:
    gateway = getattr(request.app.state, "meta_ads_gateway", None)
    if not callable(getattr(gateway, "pause_campaign", None)) or not callable(
        getattr(gateway, "resume_campaign", None)
    ):
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)
    return cast(MetaAdsGateway, gateway)


async def get_campaign_action_audit(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> CampaignActionAuditHook:
    return _SqlCampaignActionAudit(session)


async def get_campaign_action_rate_limiter(request: Request) -> CampaignActionRateLimitHook:
    limiter = getattr(request.app.state, "campaign_action_rate_limiter", None)
    if callable(getattr(limiter, "check", None)):
        return cast(CampaignActionRateLimitHook, limiter)
    return _AdmittedCampaignActionRateLimit(request)


async def get_pause_campaign_service(
    session: Annotated[AsyncSession, Depends(get_session)],
    gateway: Annotated[MetaAdsGateway, Depends(get_campaign_action_gateway)],
    audit: Annotated[CampaignActionAuditHook, Depends(get_campaign_action_audit)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> PauseCampaign:
    return PauseCampaign(
        drafts=CampaignDraftRepository(session),
        executions=ExecutionRepository(session),
        connections=MetaConnectionRepository(session),
        gateway=gateway,
        audit=audit,
        writes=ControlRepository(session, settings.DATABASE_READINESS_TIMEOUT_SECONDS),
    )


async def get_resume_campaign_service(
    session: Annotated[AsyncSession, Depends(get_session)],
    gateway: Annotated[MetaAdsGateway, Depends(get_campaign_action_gateway)],
    audit: Annotated[CampaignActionAuditHook, Depends(get_campaign_action_audit)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ResumeCampaign:
    return ResumeCampaign(
        drafts=CampaignDraftRepository(session),
        executions=ExecutionRepository(session),
        connections=MetaConnectionRepository(session),
        gateway=gateway,
        audit=audit,
        writes=ControlRepository(session, settings.DATABASE_READINESS_TIMEOUT_SECONDS),
    )


def _campaign_output(view: CampaignView) -> CampaignOut:
    return CampaignOut.model_validate(view, from_attributes=True)


def _list_output(page: CampaignPage) -> CampaignListOut:
    return CampaignListOut(
        items=tuple(_campaign_output(item) for item in page.items), next_cursor=page.next_cursor
    )


def _action_output(result: CampaignActionResult) -> CampaignActionOut:
    return CampaignActionOut(
        action=result.action,
        changed=result.changed,
        campaign=_campaign_output(result.campaign),
    )


@router.get("", response_model=CampaignListOut)
async def list_campaigns(
    context: Annotated[SellerContext, Depends(get_seller_context)],
    _: Annotated[object, Depends(require_permission(Permission.ADS_READ))],
    service: Annotated[ListCampaigns, Depends(get_list_campaigns_service)],
    status_filter: Annotated[CampaignBusinessStatus | None, Query(alias="status")] = None,
    product_id: UUID | None = None,
    ad_account_id: Annotated[str | None, Query(min_length=1, max_length=255)] = None,
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    cursor: UUID | None = None,
    limit: int | None = None,
) -> CampaignListOut:
    return _list_output(
        await service.execute(
            seller_id=context.seller_id,
            filters=CampaignFilters(
                status=status_filter,
                product_id=product_id,
                ad_account_id=ad_account_id,
                created_from=created_from,
                created_to=created_to,
            ),
            cursor=cursor,
            limit=limit,
        )
    )


@router.get("/{campaign_id}", response_model=CampaignOut)
async def get_campaign(
    campaign_id: UUID,
    context: Annotated[SellerContext, Depends(get_seller_context)],
    _: Annotated[object, Depends(require_permission(Permission.ADS_READ))],
    service: Annotated[GetCampaign, Depends(get_campaign_service)],
) -> CampaignOut:
    return _campaign_output(
        await service.execute(seller_id=context.seller_id, campaign_id=campaign_id)
    )


async def _run_action(
    *,
    service: PauseCampaign | ResumeCampaign,
    session: AsyncSession,
    context: SellerContext,
    principal: Principal,
    limiter: CampaignActionRateLimitHook,
    campaign_id: UUID,
    idempotency_key: str,
    response: Response,
) -> CampaignActionOut:
    await limiter.check(seller_id=context.seller_id)
    result = await service.execute(
        seller_id=context.seller_id,
        actor_id=principal.user_id,
        campaign_id=campaign_id,
        idempotency_key=idempotency_key,
        now=datetime.now(UTC),
    )
    await session.commit()
    if result.is_uncertain:
        response.status_code = status.HTTP_202_ACCEPTED
    return _action_output(result)


@router.post("/{campaign_id}/pause", response_model=CampaignActionOut)
async def pause_campaign(
    campaign_id: UUID,
    context: Annotated[SellerContext, Depends(get_seller_context)],
    principal: Annotated[Principal, Depends(get_authenticated_principal)],
    _: Annotated[object, Depends(require_permission(Permission.ADS_MANAGE))],
    service: Annotated[PauseCampaign, Depends(get_pause_campaign_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
    limiter: Annotated[CampaignActionRateLimitHook, Depends(get_campaign_action_rate_limiter)],
    response: Response,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=255)],
) -> CampaignActionOut:
    return await _run_action(
        service=service,
        session=session,
        context=context,
        principal=principal,
        limiter=limiter,
        campaign_id=campaign_id,
        idempotency_key=idempotency_key,
        response=response,
    )


@router.post("/{campaign_id}/resume", response_model=CampaignActionOut)
async def resume_campaign(
    campaign_id: UUID,
    context: Annotated[SellerContext, Depends(get_seller_context)],
    principal: Annotated[Principal, Depends(get_authenticated_principal)],
    _: Annotated[object, Depends(require_permission(Permission.ADS_MANAGE))],
    service: Annotated[ResumeCampaign, Depends(get_resume_campaign_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
    limiter: Annotated[CampaignActionRateLimitHook, Depends(get_campaign_action_rate_limiter)],
    response: Response,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=255)],
) -> CampaignActionOut:
    return await _run_action(
        service=service,
        session=session,
        context=context,
        principal=principal,
        limiter=limiter,
        campaign_id=campaign_id,
        idempotency_key=idempotency_key,
        response=response,
    )
