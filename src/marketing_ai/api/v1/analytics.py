"""Thin ads.read analytics routes over durable seller-owned aggregate evidence.

Owns parsing, permission dependencies and safe response mapping, not arithmetic
or live Orders/Meta calls. Uses application read services and SQL adapter; tested
by tests/api/test_analytics.py and integration analytics tests.
"""

from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.api.dependencies import (
    get_seller_context,
    get_session,
    get_settings,
    require_permission,
)
from marketing_ai.api.schemas.analytics import (
    AnalyticsDailyOut,
    AnalyticsDailyQuery,
    AnalyticsListOut,
    AnalyticsListQuery,
    AnalyticsOut,
    AnalyticsRangeQuery,
    analytics_output,
)
from marketing_ai.application.analytics.metrics import (
    AnalyticsLimits,
    AnalyticsWindow,
    GetCampaignAnalytics,
    GetCampaignDailyAnalytics,
    ListCampaignAnalytics,
)
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.identity.permissions import Permission
from marketing_ai.domain.identity.principal import SellerContext
from marketing_ai.infrastructure.database.repositories.analytics import CampaignAnalyticsRepository

router = APIRouter(
    prefix="/api/v1/analytics/campaigns",
    tags=["analytics"],
    dependencies=[Depends(require_permission(Permission.ADS_READ))],
)


def limits(settings: Settings) -> AnalyticsLimits:
    return AnalyticsLimits(
        settings.SYNC_BACKFILL_MAX_DAYS,
        settings.PERFORMANCE_SNAPSHOT_RETENTION_DAYS,
        settings.DEFAULT_PAGE_SIZE,
        settings.MAX_PAGE_SIZE,
        settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
    )


async def get_analytics_service(
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> GetCampaignAnalytics:
    return GetCampaignAnalytics(CampaignAnalyticsRepository(session), limits(settings))


async def get_analytics_list_service(
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ListCampaignAnalytics:
    return ListCampaignAnalytics(CampaignAnalyticsRepository(session), limits(settings))


async def get_analytics_daily_service(
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> GetCampaignDailyAnalytics:
    return GetCampaignDailyAnalytics(CampaignAnalyticsRepository(session), limits(settings))


@router.get("", response_model=AnalyticsListOut)
async def list_analytics(
    context: Annotated[SellerContext, Depends(get_seller_context)],
    service: Annotated[ListCampaignAnalytics, Depends(get_analytics_list_service)],
    query: Annotated[AnalyticsListQuery, Query()],
) -> AnalyticsListOut:
    try:
        page = await service.execute(
            seller_id=context.seller_id,
            window=AnalyticsWindow(query.date_start, query.date_end),
            cursor=query.cursor,
            limit=query.limit,
            now=datetime.now(UTC),
        )
    except SQLAlchemyError:
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
    return AnalyticsListOut(
        items=tuple(analytics_output(row) for row in page.items), next_cursor=page.next_cursor
    )


@router.get("/{campaign_id}", response_model=AnalyticsOut)
async def get_analytics(
    campaign_id: UUID,
    context: Annotated[SellerContext, Depends(get_seller_context)],
    service: Annotated[GetCampaignAnalytics, Depends(get_analytics_service)],
    query: Annotated[AnalyticsRangeQuery, Query()],
) -> AnalyticsOut:
    try:
        result = await service.execute(
            seller_id=context.seller_id,
            campaign_id=campaign_id,
            window=AnalyticsWindow(query.date_start, query.date_end),
            now=datetime.now(UTC),
        )
    except SQLAlchemyError:
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
    return analytics_output(result)


@router.get("/{campaign_id}/daily", response_model=AnalyticsDailyOut)
async def get_daily_analytics(
    campaign_id: UUID,
    context: Annotated[SellerContext, Depends(get_seller_context)],
    service: Annotated[GetCampaignDailyAnalytics, Depends(get_analytics_daily_service)],
    query: Annotated[AnalyticsDailyQuery, Query()],
) -> AnalyticsDailyOut:
    try:
        page = await service.execute(
            seller_id=context.seller_id,
            campaign_id=campaign_id,
            window=AnalyticsWindow(query.date_start, query.date_end),
            cursor=query.cursor,
            limit=query.limit,
            now=datetime.now(UTC),
        )
    except SQLAlchemyError:
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
    return AnalyticsDailyOut(
        items=tuple(analytics_output(row) for row in page.items), next_cursor=page.next_cursor
    )
