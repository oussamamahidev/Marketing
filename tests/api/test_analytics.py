"""Real application read services through authenticated HTTP, with owned evidence."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from httpx2 import AsyncClient

from marketing_ai.api.v1.analytics import (
    get_analytics_daily_service,
    get_analytics_list_service,
    get_analytics_service,
    limits,
)
from marketing_ai.application.analytics.metrics import (
    AnalyticsWindow,
    GetCampaignAnalytics,
    GetCampaignDailyAnalytics,
    ListCampaignAnalytics,
)
from marketing_ai.core.config import Settings
from tests.api.test_authentication import signed_identity
from tests.support.analytics import MemoryAnalytics, campaign, evidence

pytestmark = pytest.mark.anyio


async def test_owned_analytics_are_exact_safe_and_meta_labelled(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    target = campaign()
    end = datetime.now(UTC).date()
    window = AnalyticsWindow(end - timedelta(days=1), end)
    repository = MemoryAnalytics(target, evidence(settings, target, window))
    app.dependency_overrides[get_analytics_service] = lambda: GetCampaignAnalytics(
        repository, limits(settings)
    )
    try:
        route = f"/api/v1/analytics/campaigns/{target.campaign_id}?date_start={window.date_start}&date_end={window.date_end}"
        assert (await client.get(route)).status_code == 401
        token = signed_identity(settings, seller_id=str(target.seller_id), roles=["ads_viewer"])
        response = await client.get(route, headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        body = response.json()
        assert body["metrics"]["meta_roas"]["value"] == "90.000000"
        assert body["metrics"]["delivered_order_roas"]["value"] == "9.000000"
        assert body["commerce"]["delivered"] == settings.MIN_ORDERS_FOR_RATE_CONFIDENCE
        assert body["meta_purchases"] == 900
        assert body["meta_label"] == "Meta-reported — informational only."
        assert (
            "customer" not in response.text
            and "credential" not in response.text
            and "seller_id" not in body
        )
        assert UUID(response.headers["x-request-id"])
        assert response.headers["x-correlation-id"] == response.headers["x-request-id"]
        foreign = signed_identity(settings, seller_id=str(uuid4()), roles=["ads_viewer"])
        assert (
            await client.get(route, headers={"Authorization": f"Bearer {foreign}"})
        ).status_code == 404
        denied = signed_identity(settings, roles=[], permissions=["ads.manage"])
        assert (
            await client.get(route, headers={"Authorization": f"Bearer {denied}"})
        ).status_code == 403
        unsupported = await client.get(
            route + "&granularity=hour", headers={"Authorization": f"Bearer {token}"}
        )
        assert unsupported.status_code == 422
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("bound", ["negative", "zero", "minimum", "maximum", "above"])
async def test_analytics_page_bounds_before_evidence_access(
    app: FastAPI, client: AsyncClient, settings: Settings, bound: str
) -> None:
    target = campaign()
    end = datetime.now(UTC).date()
    window = AnalyticsWindow(end - timedelta(days=1), end)
    repository = MemoryAnalytics(target, evidence(settings, target, window))
    app.dependency_overrides[get_analytics_list_service] = lambda: ListCampaignAnalytics(
        repository, limits(settings)
    )
    token = signed_identity(settings, seller_id=str(target.seller_id), roles=["ads_viewer"])
    value = {
        "negative": -1,
        "zero": 0,
        "minimum": 1,
        "maximum": settings.MAX_PAGE_SIZE,
        "above": settings.MAX_PAGE_SIZE + 1,
    }[bound]
    valid = bound in {"minimum", "maximum"}
    try:
        response = await client.get(
            f"/api/v1/analytics/campaigns?date_start={window.date_start}&date_end={window.date_end}&limit={value}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == (200 if valid else 422)
        assert repository.loads == (1 if valid else 0)
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("invalid", ["empty", "future", "old", "campaign", "cursor"])
async def test_invalid_identifiers_and_dates_do_not_read_evidence(
    app: FastAPI, client: AsyncClient, settings: Settings, invalid: str
) -> None:
    target = campaign()
    end = datetime.now(UTC).date()
    window = AnalyticsWindow(end - timedelta(days=1), end)
    repository = MemoryAnalytics(target, evidence(settings, target, window))
    app.dependency_overrides[get_analytics_service] = lambda: GetCampaignAnalytics(
        repository, limits(settings)
    )
    app.dependency_overrides[get_analytics_list_service] = lambda: ListCampaignAnalytics(
        repository, limits(settings)
    )
    start = end - timedelta(days=1)
    campaign_id = str(target.campaign_id)
    if invalid == "empty":
        start = end
    elif invalid == "future":
        start, end = end + timedelta(days=1), end + timedelta(days=2)
    elif invalid == "old":
        start = end - timedelta(days=settings.PERFORMANCE_SNAPSHOT_RETENTION_DAYS + 1)
        end = start + timedelta(days=1)
    elif invalid == "campaign":
        campaign_id = "not-a-uuid"
    route = f"/api/v1/analytics/campaigns/{campaign_id}?date_start={start}&date_end={end}"
    if invalid == "cursor":
        route = f"/api/v1/analytics/campaigns?date_start={start}&date_end={end}&cursor=not-a-uuid"
    token = signed_identity(settings, seller_id=str(target.seller_id), roles=["ads_viewer"])
    try:
        response = await client.get(route, headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 422 and repository.loads == 0
    finally:
        app.dependency_overrides.clear()


async def test_empty_list_and_daily_cursor_include_unknown_days(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    target = campaign()
    end = datetime.now(UTC).date()
    window = AnalyticsWindow(end - timedelta(days=2), end)
    repository = MemoryAnalytics(
        target,
        evidence(
            settings,
            target,
            AnalyticsWindow(window.date_start, window.date_start + timedelta(days=1)),
        ),
    )
    app.dependency_overrides[get_analytics_list_service] = lambda: ListCampaignAnalytics(
        repository, limits(settings)
    )
    app.dependency_overrides[get_analytics_daily_service] = lambda: GetCampaignDailyAnalytics(
        repository, limits(settings)
    )
    token = signed_identity(settings, seller_id=str(target.seller_id), roles=["ads_viewer"])
    headers = {"Authorization": f"Bearer {token}"}
    try:
        query = f"date_start={window.date_start}&date_end={window.date_end}"
        response = await client.get(f"/api/v1/analytics/campaigns?{query}", headers=headers)
        assert response.status_code == 200
        assert response.json()["items"][0]["spend_centimes"] is None
        first = await client.get(
            f"/api/v1/analytics/campaigns/{target.campaign_id}/daily?{query}&limit=1",
            headers=headers,
        )
        cursor = first.json()["next_cursor"]
        assert cursor == window.date_start.isoformat()
        second = await client.get(
            f"/api/v1/analytics/campaigns/{target.campaign_id}/daily?{query}&limit=1&cursor={cursor}",
            headers=headers,
        )
        assert second.json()["next_cursor"] is None
        assert (
            second.json()["items"][0]["metrics"]["delivered_order_roas"]["status"] == "UNAVAILABLE"
        )
        empty = await client.get(
            f"/api/v1/analytics/campaigns?{query}&cursor={uuid4()}", headers=headers
        )
        assert empty.json() == {"items": [], "next_cursor": None}
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("offset", [-1, 0, 1])
async def test_analytics_date_range_boundary(
    app: FastAPI, client: AsyncClient, settings: Settings, offset: int
) -> None:
    target = campaign()
    end = datetime.now(UTC).date()
    window = AnalyticsWindow(end - timedelta(days=settings.SYNC_BACKFILL_MAX_DAYS + offset), end)
    repository = MemoryAnalytics(
        target, evidence(settings, target, AnalyticsWindow(end - timedelta(days=1), end))
    )
    app.dependency_overrides[get_analytics_service] = lambda: GetCampaignAnalytics(
        repository, limits(settings)
    )
    try:
        token = signed_identity(settings, seller_id=str(target.seller_id), roles=["ads_viewer"])
        response = await client.get(
            f"/api/v1/analytics/campaigns/{target.campaign_id}?date_start={window.date_start}&date_end={window.date_end}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == (422 if offset > 0 else 200)
        assert repository.loads == (0 if offset > 0 else 1)
    finally:
        app.dependency_overrides.clear()
