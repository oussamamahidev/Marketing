"""Authorized diagnosis creation/replay and owned recommendation reads.

Routes parse/authorize, call application use cases and map safe advisory output.
Composition uses existing numeric config, P16 SQL and optional product readers;
no Meta/write gateway exists here. API and PostgreSQL tests cover it.
"""

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from fractions import Fraction
from typing import Annotated, cast
from uuid import UUID

import httpx2
from fastapi import APIRouter, Depends, Header, Query, Request, Response
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.ai.graphs.campaign_analysis import CampaignAnalysisGraph
from marketing_ai.ai.graphs.campaign_creation import GraphLimits
from marketing_ai.api.dependencies import (
    get_authenticated_principal,
    get_seller_context,
    get_session,
    get_settings,
    require_permission,
)
from marketing_ai.api.schemas.recommendations import (
    AnalysisRunOut,
    AnalyzeCampaignBody,
    RecommendationListOut,
    RecommendationQuery,
    analysis_output,
)
from marketing_ai.api.v1.analytics import limits as analytics_limits
from marketing_ai.application.analytics.metrics import AnalyticsWindow, GetCampaignAnalytics
from marketing_ai.application.recommendations.analyze_campaign import AnalyzeCampaign
from marketing_ai.application.recommendations.context import CampaignMetricsContext
from marketing_ai.application.recommendations.contracts import AnalysisContextReader, AnalysisLimits
from marketing_ai.application.recommendations.list_recommendations import ListRecommendations
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.diagnosis import DiagnosisPolicy
from marketing_ai.domain.identity.permissions import Permission
from marketing_ai.domain.identity.principal import Principal, SellerContext
from marketing_ai.infrastructure.database.repositories.analytics import CampaignAnalyticsRepository
from marketing_ai.infrastructure.database.repositories.recommendations import (
    CampaignRecommendationRepository,
)
from marketing_ai.infrastructure.integrations.catalog.client import CatalogClient
from marketing_ai.infrastructure.integrations.diagnosis import DiagnosisProductReader
from marketing_ai.infrastructure.integrations.inventory.client import InventoryClient
from marketing_ai.infrastructure.llm.provider import StructuredLlmProvider

router = APIRouter(
    prefix="/api/v1/campaigns",
    tags=["recommendations"],
    dependencies=[Depends(require_permission(Permission.ADS_READ))],
)


def analysis_policy(settings: Settings) -> DiagnosisPolicy:
    return DiagnosisPolicy(
        settings.MIN_DAYS_BEFORE_PERFORMANCE_JUDGEMENT,
        settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
        settings.money_centimes("MAX_DAILY_BUDGET_MAD"),
        settings.money_centimes("MAX_DAILY_BUDGET_PER_SELLER_MAD"),
        Fraction(settings.MAX_BUDGET_INCREASE_PCT_PER_ACTION),
        settings.MIN_HOURS_BETWEEN_BUDGET_CHANGES,
        settings.STOCK_FLOOR_TO_AUTO_PAUSE,
        settings.MIN_STOCK_UNITS_TO_ADVERTISE,
        Fraction(settings.MIN_GROSS_MARGIN_PCT),
        Fraction(settings.MAX_ACCEPTABLE_RETURN_RATE_PCT),
        Fraction(settings.MAX_ACCEPTABLE_CANCELLATION_RATE_PCT),
    )


def analysis_limits(settings: Settings) -> AnalysisLimits:
    return AnalysisLimits(
        settings.MAX_AI_PROPOSALS_PER_SELLER_PER_DAY,
        settings.money_centimes("MAX_LLM_COST_PER_SELLER_PER_DAY_MAD"),
        settings.IDEMPOTENCY_KEY_TTL_HOURS,
        settings.DEFAULT_PAGE_SIZE,
        settings.MAX_PAGE_SIZE,
    )


async def get_analysis_service(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AsyncIterator[AnalyzeCampaign]:
    repository, policy = CampaignRecommendationRepository(session), analysis_policy(settings)
    provider = getattr(request.app.state, "llm_provider", None)
    if not callable(getattr(provider, "generate", None)):
        provider = None
    graph = CampaignAnalysisGraph(
        provider=cast(StructuredLlmProvider | None, provider),
        policy=policy,
        limits=GraphLimits(
            settings.MAX_GRAPH_STEPS,
            settings.MAX_STRUCTURED_OUTPUT_RETRIES,
            settings.LLM_REQUEST_TIMEOUT_SECONDS,
            settings.MAX_INPUT_TOKENS_PER_RUN,
            settings.MAX_OUTPUT_TOKENS_PER_RUN,
        ),
    )
    async with httpx2.AsyncClient() as http:
        loader = getattr(request.app.state, "analysis_context_reader", None)
        if loader is None:
            loader = CampaignMetricsContext(
                recommendations=repository,
                analytics=GetCampaignAnalytics(
                    CampaignAnalyticsRepository(session), analytics_limits(settings)
                ),
                policy=policy,
                products=DiagnosisProductReader(
                    catalog=None
                    if settings.CATALOG_SERVICE_BASE_URL is None
                    else CatalogClient.from_settings(settings=settings, http_client=http),
                    inventory=None
                    if settings.INVENTORY_SERVICE_BASE_URL is None
                    else InventoryClient.from_settings(settings=settings, http_client=http),
                ),
            )
        if not callable(getattr(loader, "load", None)):
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)
        yield AnalyzeCampaign(
            repository=repository,
            context=cast(AnalysisContextReader, loader),
            transaction=session,
            graph=graph,
            limits=analysis_limits(settings),
            window_limits=analytics_limits(settings),
        )


async def get_recommendation_list_service(
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ListRecommendations:
    return ListRecommendations(CampaignRecommendationRepository(session), analysis_limits(settings))


@router.post("/{campaign_id}/analyze", response_model=AnalysisRunOut, status_code=201)
async def analyze(
    campaign_id: UUID,
    body: AnalyzeCampaignBody,
    response: Response,
    context: Annotated[SellerContext, Depends(get_seller_context)],
    principal: Annotated[Principal, Depends(get_authenticated_principal)],
    _: Annotated[object, Depends(require_permission(Permission.ADS_MANAGE))],
    service: Annotated[AnalyzeCampaign, Depends(get_analysis_service)],
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=255)],
) -> AnalysisRunOut:
    try:
        run, created = await service.execute(
            seller_id=context.seller_id,
            actor_id=principal.user_id,
            campaign_id=campaign_id,
            window=AnalyticsWindow(body.date_start, body.date_end),
            idempotency_key=idempotency_key,
            now=datetime.now(UTC),
        )
    except SQLAlchemyError:
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
    if run.status == "RUNNING":
        response.status_code = 202
    elif not created:
        response.status_code = 200
    return analysis_output(run)


@router.get("/{campaign_id}/recommendations", response_model=RecommendationListOut)
async def list_recommendations(
    campaign_id: UUID,
    context: Annotated[SellerContext, Depends(get_seller_context)],
    service: Annotated[ListRecommendations, Depends(get_recommendation_list_service)],
    query: Annotated[RecommendationQuery, Query()],
) -> RecommendationListOut:
    try:
        page = await service.execute(
            seller_id=context.seller_id,
            campaign_id=campaign_id,
            cursor=query.cursor,
            limit=query.limit,
        )
    except SQLAlchemyError:
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
    return RecommendationListOut(
        items=tuple(analysis_output(row) for row in page.items), next_cursor=page.next_cursor
    )
