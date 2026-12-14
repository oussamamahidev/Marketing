"""Graph reads use a fake HTTP transport and synthetic identity, never live credentials."""

import json
from datetime import date
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import httpx2
import pytest
from pydantic import ValidationError

from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.infrastructure.database.repositories.meta_connections import (
    MetaConnectionRepository,
)
from marketing_ai.infrastructure.integrations.meta.graph_reads import GraphReads, GraphTarget
from marketing_ai.main import create_app
from marketing_ai.runtime import integrations
from tests.api.test_authentication import SELLER_ID, USER_ID, signed_identity
from tests.support.rate_limit import MemoryRateLimiter

pytestmark = pytest.mark.anyio
DAY = date(2026, 1, 3)
TARGET = GraphTarget(version="v25.0", account_id="act_123")
ROW = dict(
    account_id="123",
    campaign_id="57",
    account_currency="MAD",
    date_start=str(DAY),
    date_stop=str(DAY),
    spend="123.45",
    clicks="42",
    impressions="999",
)
ACCOUNT = dict(id="act_123", account_id="123", name="Example", currency="MAD", account_status=1)
CONFIG = dict(
    META_GRAPH_VERSION=TARGET.version,
    META_GRAPH_ACCOUNT_ID=TARGET.account_id,
    META_GRAPH_SELLER_ID=SELLER_ID,
    META_GRAPH_USER_ID=USER_ID,
    META_CREDENTIAL_RESOLVER_FACTORY="example:factory",
)


@pytest.mark.parametrize(
    "change",
    [
        {"META_GRAPH_VERSION": "../x"},
        {"META_GRAPH_ACCOUNT_ID": "act_1?key"},
        {"META_GRAPH_SELLER_ID": ""},
        {"META_GRAPH_USER_ID": ""},
        {"META_CREDENTIAL_RESOLVER_FACTORY": ""},
        {"META_LIVE_WRITES_ENABLED": True},
        {"META_MCP_BASE_URL": "https://gateway.test"},
        {"IDENTITY_JWT_AUDIENCE": "atlas-simulation"},
        {"IDENTITY_JWT_ISSUER": "https://identity.docker.local"},
    ],
)
async def test_no_partial_unsafe_or_ambiguous_setup(
    settings_values: dict[str, Any], change: dict[str, object]
) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **(settings_values | CONFIG | change))


BAD_ROWS: list[dict[str, object]] = [
    {"account_currency": "USD"},
    {"account_id": "456"},
    {"campaign_id": "999"},
    {"date_stop": "2026-01-04"},
    {"clicks": True},
    {"spend": "0.123"},
    {"spend": 0.1},
    {"impressions": "-2"},
]


@pytest.mark.parametrize(
    "status,body,code",
    [
        (400, {"error": {"code": 190, "message": "private"}}, ErrorCode.FORBIDDEN),
        (302, {}, ErrorCode.UPSTREAM_INVALID_RESPONSE),
        (503, {}, ErrorCode.DEPENDENCY_UNAVAILABLE),
        (429, {}, ErrorCode.RATE_LIMITED),
        (200, {"data": []}, ErrorCode.RESOURCE_NOT_FOUND),
        (200, {"data": [ROW, ROW]}, ErrorCode.UPSTREAM_INVALID_RESPONSE),
        (200, {"data": [ROW], "paging": {"next": "private"}}, ErrorCode.UPSTREAM_INVALID_RESPONSE),
        *(
            (200, {"data": [ROW | change]}, ErrorCode.UPSTREAM_INVALID_RESPONSE)
            for change in BAD_ROWS
        ),
    ],
)
async def test_rejects_wrong_scope_bad_money_or_partial_response(
    status: int, body: dict[str, object], code: ErrorCode
) -> None:
    async with httpx2.AsyncClient(
        transport=httpx2.MockTransport(lambda req: httpx2.Response(status, json=body))
    ) as http:
        with pytest.raises(ApplicationError) as exc:
            await GraphReads(TARGET, http, 1).insights("private", "57", DAY, DAY)
        assert exc.value.code == code
        assert "private" not in str(exc.value)


async def test_authorized_endpoints_and_revocation(
    settings_values: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = Settings(_env_file=None, **(settings_values | CONFIG))
    calls: list[str] = []
    resolved: list[str] = []
    connected = True

    class Resolver:
        def resolve(self, reference: str) -> str:
            resolved.append(reference)
            return "canary"

    async def lookup(self: object, **kw: object) -> object:
        assert str(kw["seller_id"]) == SELLER_ID and kw["external_account_id"] == TARGET.account_id
        if connected:
            return SimpleNamespace(credential_reference="opaque", scopes=["ads_read"])
        return None

    async def transport(url: str, **kw: Any) -> httpx2.Response:
        assert kw["headers"]["Authorization"] == "Bearer canary"
        assert kw["follow_redirects"] is False and "canary" not in str(kw["params"])
        calls.append(url)
        prefix = "https://graph.facebook.com/v25.0/act_123"
        if url == prefix:
            return httpx2.Response(200, json=ACCOUNT)
        assert url == prefix + "/insights"
        assert json.loads(kw["params"]["time_range"]) == {"since": str(DAY), "until": str(DAY)}
        assert json.loads(kw["params"]["filtering"]) == [
            dict(field="campaign.id", operator="IN", value=["57"])
        ]
        return httpx2.Response(200, json={"data": [ROW]})

    monkeypatch.setattr(MetaConnectionRepository, "get_connected_for_ad_account", lookup)
    monkeypatch.setattr(integrations, "load_read_resolver", lambda s: Resolver())
    app = create_app(settings, rate_limiter=MemoryRateLimiter(settings))
    async with (
        app.router.lifespan_context(app),
        httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app=app), base_url="http://testserver"
        ) as client,
    ):
        assert not hasattr(app.state, "meta_ads_gateway")
        monkeypatch.setattr(app.state.meta_graph_reads.reader._http, "get", transport)

        def headers(**kwargs: object) -> dict[str, str]:
            return {"Authorization": "Bearer " + signed_identity(settings, **kwargs)}

        accounts = "/meta/connections/ad-accounts"
        insights = accounts + f"/act_123/campaigns/57/insights?date_start={DAY}&date_end={DAY}"
        assert (await client.get(accounts)).status_code == 401
        unauthorized: list[dict[str, object]] = [
            {"roles": []},
            {"seller_id": str(uuid4())},
            {"sub": str(uuid4())},
        ]
        for change in unauthorized:
            assert (await client.get(accounts, headers=headers(**change))).status_code == 403
        assert (
            await client.get(insights.replace("act_123", "act_234"), headers=headers())
        ).status_code == 404
        assert not calls and not resolved
        result = await client.get(accounts, headers=headers(roles=["ads_viewer"]))
        assert result.status_code == 200 and result.json()[0]["external_account_id"] == "act_123"
        result = await client.get(insights, headers=headers())
        assert result.status_code == 200 and result.json()["spend_centimes"] == 12345
        assert result.json()["purchases"] is None and "canary" not in result.text
        connected = False
        assert (await client.get(accounts, headers=headers())).status_code == 404
        assert len(calls) == 2 and resolved == ["opaque", "opaque"]


async def test_get_only_no_redirect_or_secret_in_url() -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(302, headers={"Location": "https://other.invalid/"})

    async with httpx2.AsyncClient(
        transport=httpx2.MockTransport(handler), follow_redirects=True
    ) as http:
        with pytest.raises(ApplicationError) as exc:
            await GraphReads(TARGET, http, 1).account("private")
        assert exc.value.code == ErrorCode.UPSTREAM_INVALID_RESPONSE
    assert len(seen) == 1 and seen[0].method == "GET"
    assert seen[0].url.host == "graph.facebook.com"
    assert "private" not in str(seen[0].url)
    assert seen[0].headers["Authorization"] == "Bearer private"


async def test_wrong_account_fails_and_no_token_reaches_exception() -> None:
    async with httpx2.AsyncClient(
        transport=httpx2.MockTransport(
            lambda req: httpx2.Response(200, json=ACCOUNT | {"id": "act_987"})
        )
    ) as http:
        with pytest.raises(ApplicationError) as exc:
            await GraphReads(TARGET, http, 1).account("private")
    assert exc.value.code == ErrorCode.UPSTREAM_INVALID_RESPONSE
    assert "private" not in str(exc.value)
