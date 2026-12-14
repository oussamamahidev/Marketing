"""Explicit browser origins and bearer-only auth; cookies cannot authorize writes."""

from typing import Any

import pytest
from httpx2 import ASGITransport, AsyncClient
from pydantic import ValidationError

from marketing_ai.core.config import Settings
from marketing_ai.main import create_app
from tests.api.test_authentication import protected_endpoint, signed_identity
from tests.support.rate_limit import MemoryRateLimiter

ORIGIN = "https://seller.frontend.test"


@pytest.mark.anyio
async def test_allowlisted_bearer_browser_request_and_preflight(
    settings_values: dict[str, Any],
) -> None:
    settings = Settings(_env_file=None, **(settings_values | {"CORS_ALLOW_ORIGINS": [ORIGIN]}))
    app = create_app(settings, rate_limiter=MemoryRateLimiter(settings))
    protected_endpoint(app)
    async with AsyncClient(transport=ASGITransport(app), base_url="http://testserver") as client:
        preflight = await client.options(
            "/_p04/protected",
            headers={
                "Origin": ORIGIN,
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )
        assert preflight.status_code == 200
        assert preflight.headers["access-control-allow-origin"] == ORIGIN
        assert "access-control-allow-credentials" not in preflight.headers
        response = await client.get(
            "/_p04/protected",
            headers={"Origin": ORIGIN, "Authorization": f"Bearer {signed_identity(settings)}"},
        )
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == ORIGIN
        assert "x-request-id" in response.headers["access-control-expose-headers"].lower()


@pytest.mark.anyio
@pytest.mark.parametrize("method", ["GET", "POST", "OPTIONS"])
@pytest.mark.parametrize("origin", ["https://evil.test", "null", ORIGIN + ".evil.test"])
async def test_disallowed_origin_is_denied_before_routes(
    settings_values: dict[str, Any], method: str, origin: str
) -> None:
    settings = Settings(_env_file=None, **(settings_values | {"CORS_ALLOW_ORIGINS": [ORIGIN]}))
    app = create_app(settings, rate_limiter=MemoryRateLimiter(settings))
    protected_endpoint(app)
    async with AsyncClient(transport=ASGITransport(app), base_url="http://testserver") as client:
        response = await client.request(
            method,
            "/_p04/protected",
            headers={
                "Origin": origin,
                "Authorization": f"Bearer {signed_identity(settings)}",
                "Access-Control-Request-Method": "POST",
            },
        )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert "access-control-allow-origin" not in response.headers
    assert response.json()["request_id"] == response.headers["x-request-id"]


@pytest.mark.anyio
async def test_empty_allowlist_denies_browser_and_cookie_cannot_authenticate(
    settings: Settings,
) -> None:
    app = create_app(settings, rate_limiter=MemoryRateLimiter(settings))
    protected_endpoint(app)
    async with AsyncClient(
        transport=ASGITransport(app),
        base_url="http://testserver",
        cookies={"session": signed_identity(settings)},
    ) as client:
        assert (await client.get("/_p04/protected", headers={"Origin": ORIGIN})).status_code == 403
        assert (await client.get("/_p04/protected")).status_code == 401
        assert (await client.post("/api/v1/campaign-proposals", json={})).status_code == 401
        assert (await client.get("/health/live")).status_code == 200


@pytest.mark.parametrize(
    "origin",
    [
        "*",
        "https://*.frontend.test",
        "null",
        "https://frontend.test/",
        "https://frontend.test/path",
        "https://user:secret@frontend.test",
        "https://frontend.test?x=1",
        "https://frontend.test#x",
        "https://frontend.test:bad",
        " https://frontend.test",
        "https://frontend.test\\evil",
        "https://frontend.test\n",
    ],
)
def test_bad_cors_configuration_fails_startup(settings_values: dict[str, Any], origin: str) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **(settings_values | {"CORS_ALLOW_ORIGINS": [origin]}))


def test_production_requires_https_and_never_wildcards(settings_values: dict[str, Any]) -> None:
    for origin in ("*", "http://frontend.test"):
        with pytest.raises(ValidationError):
            Settings(
                _env_file=None,
                **(settings_values | {"ENVIRONMENT": "production", "CORS_ALLOW_ORIGINS": [origin]}),
            )
    configured = Settings(
        _env_file=None,
        **(settings_values | {"ENVIRONMENT": "production", "CORS_ALLOW_ORIGINS": [ORIGIN]}),
    )
    assert configured.CORS_ALLOW_ORIGINS == (ORIGIN,)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "changes",
    [
        {"Access-Control-Request-Method": "TRACE"},
        {"Access-Control-Request-Headers": "authorization,x-evil"},
    ],
)
async def test_bad_preflight_is_canonical(
    settings_values: dict[str, Any], changes: dict[str, str]
) -> None:
    settings = Settings(_env_file=None, **(settings_values | {"CORS_ALLOW_ORIGINS": [ORIGIN]}))
    app = create_app(settings)
    async with AsyncClient(transport=ASGITransport(app), base_url="http://testserver") as client:
        response = await client.options(
            "/api/v1/campaign-proposals",
            headers={
                "Origin": ORIGIN,
                "Access-Control-Request-Method": "POST",
                **changes,
            },
        )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.anyio
async def test_allowed_origin_receives_secure_unhandled_500(
    settings_values: dict[str, Any],
) -> None:
    settings = Settings(_env_file=None, **(settings_values | {"CORS_ALLOW_ORIGINS": [ORIGIN]}))
    app = create_app(settings)

    @app.get("/_p20/boom")
    async def boom() -> None:
        raise ValueError("provider-secret-canary")

    async with AsyncClient(
        transport=ASGITransport(app, raise_app_exceptions=False), base_url="http://testserver"
    ) as client:
        response = await client.get("/_p20/boom", headers={"Origin": ORIGIN})
    assert response.status_code == 500
    assert response.headers["access-control-allow-origin"] == ORIGIN
    assert "x-request-id" in response.headers["access-control-expose-headers"].lower()
    assert response.headers["x-content-type-options"] == "nosniff"
    assert "secret-canary" not in response.text


@pytest.mark.anyio
async def test_duplicate_origin_never_uses_first_allowed_value(
    settings_values: dict[str, Any],
) -> None:
    settings = Settings(_env_file=None, **(settings_values | {"CORS_ALLOW_ORIGINS": [ORIGIN]}))
    app = create_app(settings)
    async with AsyncClient(transport=ASGITransport(app), base_url="http://testserver") as client:
        response = await client.get(
            "/health/live", headers=[("Origin", ORIGIN), ("Origin", "https://evil.test")]
        )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert "access-control-allow-origin" not in response.headers
