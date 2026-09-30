"""P08 authenticated tenant scope tests for read-only Meta routes."""

from datetime import date
from uuid import uuid4

import pytest
from fastapi import FastAPI
from httpx2 import AsyncClient

from marketing_ai.api.v1.meta_connections import (
    get_ad_accounts_service,
    get_campaign_insights_service,
)
from marketing_ai.core.config import Settings
from marketing_ai.domain.advertising.meta_gateway import MetaAdAccount, MetaCampaignInsights
from tests.api.test_authentication import signed_identity


@pytest.mark.anyio
async def test_ad_accounts_require_identity_and_expose_only_context_seller(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    observed: list[object] = []

    class Accounts:
        async def execute(self, *, seller_id: object) -> tuple[MetaAdAccount, ...]:
            observed.append(seller_id)
            return (MetaAdAccount("act_1", "Owned", "MAD", True),)

    app.dependency_overrides[get_ad_accounts_service] = lambda: Accounts()
    try:
        assert (await client.get("/meta/connections/ad-accounts")).status_code == 401
        seller_id = uuid4()
        token = signed_identity(settings, roles=["ads_viewer"], seller_id=str(seller_id))
        response = await client.get(
            "/meta/connections/ad-accounts", headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert response.json() == [
            {"external_account_id": "act_1", "name": "Owned", "currency": "MAD", "is_active": True}
        ]
        assert observed == [seller_id]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_insights_rejects_bad_date_range_in_use_case(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    class Insights:
        async def execute(self, **kwargs: object) -> MetaCampaignInsights:
            return MetaCampaignInsights(
                "campaign", "act", date(2026, 1, 1), date(2026, 1, 1), 1, 1, 1
            )

    app.dependency_overrides[get_campaign_insights_service] = lambda: Insights()
    try:
        token = signed_identity(settings, roles=["ads_viewer"])
        response = await client.get(
            "/meta/connections/ad-accounts/act/campaigns/campaign/insights?date_start=bad&date_end=2026-01-01",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()
