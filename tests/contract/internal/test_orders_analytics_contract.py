"""Aggregate Orders request contract and adversarial payload/scope checks."""

import json
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import httpx2
import pytest
from pydantic import SecretStr

from marketing_ai.application.analytics.metrics import AnalyticsWindow
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.infrastructure.integrations.orders.analytics import parse_commerce_batch
from marketing_ai.infrastructure.integrations.orders.client import OrdersClient
from tests.support.analytics import batch, campaign


def payload(settings: Settings) -> dict[str, Any]:
    target = campaign()
    now = datetime.now(UTC)
    window = AnalyticsWindow(now.date() - timedelta(days=1), now.date())
    value = batch(settings, target, window, now)
    raw = asdict(value)
    raw.pop("window")
    raw |= {
        "date_start": window.date_start,
        "date_end": window.date_end,
        "attribution_basis": "tracked_campaign_interaction",
        "revenue_basis": "recognized_delivery_gross",
        "cohort_timezone": "UTC",
    }
    normalized: dict[str, Any] = json.loads(json.dumps(raw, default=str))
    return normalized


@pytest.mark.anyio
async def test_orders_adapter_sends_get_scope_dates_and_no_pii(settings: Settings) -> None:
    raw = payload(settings)
    value = parse_commerce_batch(raw)
    from marketing_ai.application.analytics.metrics import AnalyticsCampaign

    target = AnalyticsCampaign(
        value.seller_id,
        value.campaign_id,
        value.product_id,
        "act_analytics",
        value.external_campaign_id,
    )
    requests: list[httpx2.Request] = []

    def respond(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json=raw)

    configured = settings.model_copy(
        update={
            "ORDERS_SERVICE_BASE_URL": "https://orders.test",
            "INTERNAL_SERVICE_IDENTITY": SecretStr("orders-test-service-key"),
            "INTERNAL_READ_TIMEOUT_SECONDS": 1,
            "INTERNAL_READ_MAX_RETRIES": 0,
        }
    )
    async with httpx2.AsyncClient(transport=httpx2.MockTransport(respond)) as http:
        result = await OrdersClient.from_settings(
            settings=configured, http_client=http
        ).get_campaign_outcomes(
            campaign=target,
            window=value.window,
            as_of=value.observed_at,
            attribution_window_days=settings.PROFITABILITY_ATTRIBUTION_WINDOW_DAYS,
        )
    assert result == value
    assert len(requests) == 1 and requests[0].method == "GET"
    assert requests[0].headers["X-Seller-ID"] == str(target.seller_id)
    assert requests[0].url.params["date_end"] == value.window.date_end.isoformat()
    assert requests[0].url.params["cohort_timezone"] == "UTC"
    assert requests[0].content == b""
    assert "orders-test-service-key" not in str(requests[0].url)


@pytest.mark.parametrize(
    "field,value",
    [
        ("delivered_revenue_centimes", True),
        ("cogs_centimes", 1.5),
        ("placed", -1),
        ("delivered", 1 << 63),
        ("email", "customer-canary@example.test"),
    ],
)
def test_raw_money_coercion_and_pii_are_rejected(
    settings: Settings, field: str, value: object
) -> None:
    raw = payload(settings)
    raw["days"][0][field] = value
    with pytest.raises(ApplicationError) as error:
        parse_commerce_batch(raw)
    assert error.value.code == ErrorCode.UPSTREAM_INVALID_RESPONSE
    assert "customer-canary" not in str(error.value)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "field",
    [
        "seller_id",
        "campaign_id",
        "product_id",
        "external_campaign_id",
        "date_start",
        "attribution_window_days",
        "observed_at",
    ],
)
async def test_wrong_binding_period_or_future_as_of_never_enters_application(
    settings: Settings, field: str
) -> None:
    raw = payload(settings)
    value = parse_commerce_batch(raw)
    from marketing_ai.application.analytics.metrics import AnalyticsCampaign

    target = AnalyticsCampaign(
        value.seller_id,
        value.campaign_id,
        value.product_id,
        "act_analytics",
        value.external_campaign_id,
    )
    if field.endswith("id"):
        raw[field] = str(uuid4())
    elif field == "date_start":
        raw[field] = (value.window.date_start - timedelta(days=1)).isoformat()
    elif field == "observed_at":
        raw[field] = (value.observed_at + timedelta(seconds=1)).isoformat()
    else:
        raw[field] = settings.PROFITABILITY_ATTRIBUTION_WINDOW_DAYS + 1
    from marketing_ai.application.analytics.commerce import validate_batch

    with pytest.raises(ApplicationError) as error:
        validate_batch(
            parse_commerce_batch(raw),
            campaign=target,
            window=value.window,
            now=value.observed_at,
            attribution_window_days=settings.PROFITABILITY_ATTRIBUTION_WINDOW_DAYS,
        )
    assert error.value.code == ErrorCode.UPSTREAM_INVALID_RESPONSE
