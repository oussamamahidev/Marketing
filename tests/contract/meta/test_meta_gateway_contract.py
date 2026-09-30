"""P08 transport contract tests for the allowlisted Meta MCP read adapter."""

import json

import httpx2
import pytest

from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.infrastructure.integrations.meta.mcp_client import (
    MetaMcpClient,
    MetaReadClientConfig,
)


class Resolver:
    def resolve(self, reference: str) -> str:
        assert reference == "opaque-reference"
        return "token-canary"


def config() -> MetaReadClientConfig:
    return MetaReadClientConfig("https://meta-mcp.test", timeout_seconds=1, max_retries=1)


@pytest.mark.anyio
async def test_allowlisted_accounts_read_uses_fixed_transport_shape() -> None:
    seen: list[httpx2.Request] = []

    async def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={"accounts": []})

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as http_client:
        response = await MetaMcpClient(
            config=config(), http_client=http_client, credential_resolver=Resolver()
        ).list_ad_accounts(credential_reference="opaque-reference")
    assert response == {"accounts": []}
    assert seen[0].url.path == "/tools/call"
    assert json.loads(seen[0].content)["arguments"] == {}
    assert "token-canary" not in str(seen[0].content)


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("response", "expected"),
    [
        (httpx2.Response(401), ErrorCode.FORBIDDEN),
        (httpx2.Response(429, headers={"Retry-After": "0"}), ErrorCode.RATE_LIMITED),
        (httpx2.Response(404), ErrorCode.RESOURCE_NOT_FOUND),
        (httpx2.Response(200, json=[]), ErrorCode.UPSTREAM_INVALID_RESPONSE),
    ],
)
async def test_read_client_translates_safe_provider_failures(
    response: httpx2.Response, expected: ErrorCode
) -> None:
    async with httpx2.AsyncClient(
        transport=httpx2.MockTransport(lambda request: response)
    ) as http_client:
        client = MetaMcpClient(
            config=config(), http_client=http_client, credential_resolver=Resolver()
        )
        with pytest.raises(ApplicationError) as raised:
            await client.list_ad_accounts(credential_reference="opaque-reference")
    assert raised.value.code == expected


@pytest.mark.anyio
async def test_read_client_retries_only_transient_safe_read() -> None:
    calls = 0

    async def handler(request: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        return httpx2.Response(503)

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as http_client:
        with pytest.raises(ApplicationError) as raised:
            await MetaMcpClient(
                config=config(), http_client=http_client, credential_resolver=Resolver()
            ).list_ad_accounts(credential_reference="opaque-reference")
    assert raised.value.code == ErrorCode.DEPENDENCY_UNAVAILABLE and calls == 2


def test_client_config_rejects_credentials_paths_and_unbounded_values() -> None:
    for endpoint in (
        "https://user:password@meta-mcp.test",
        "https://meta-mcp.test/path",
        "https://meta-mcp.test/?query=1",
        "https://meta-mcp.test/",
    ):
        with pytest.raises(ValueError):
            MetaReadClientConfig(endpoint, timeout_seconds=1, max_retries=0)
    with pytest.raises(ValueError):
        MetaReadClientConfig("https://meta-mcp.test", timeout_seconds=0, max_retries=0)


@pytest.mark.anyio
async def test_expired_or_unresolvable_credential_never_reaches_transport() -> None:
    class FailingResolver:
        def resolve(self, reference: str) -> str:
            raise RuntimeError("expired token canary")

    async with httpx2.AsyncClient(
        transport=httpx2.MockTransport(lambda request: pytest.fail("transport was called"))
    ) as http_client:
        with pytest.raises(ApplicationError) as raised:
            await MetaMcpClient(
                config=config(), http_client=http_client, credential_resolver=FailingResolver()
            ).list_ad_accounts(credential_reference="opaque-reference")
    assert raised.value.code == ErrorCode.FORBIDDEN


@pytest.mark.anyio
@pytest.mark.parametrize("failure", ["timeout", "connection"])
async def test_safe_read_retries_timeout_and_connection_failures(failure: str) -> None:
    calls = 0

    async def handler(request: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        if failure == "timeout":
            raise httpx2.ReadTimeout("synthetic", request=request)
        raise httpx2.ConnectError("synthetic", request=request)

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as http_client:
        with pytest.raises(ApplicationError) as raised:
            await MetaMcpClient(
                config=config(), http_client=http_client, credential_resolver=Resolver()
            ).list_ad_accounts(credential_reference="opaque-reference")
    assert raised.value.code in {ErrorCode.UPSTREAM_TIMEOUT, ErrorCode.DEPENDENCY_UNAVAILABLE}
    assert calls == 2


@pytest.mark.anyio
async def test_rate_limit_hint_above_timeout_fails_without_retry() -> None:
    calls = 0

    async def handler(request: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        return httpx2.Response(429, headers={"Retry-After": "2"})

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as http_client:
        with pytest.raises(ApplicationError) as raised:
            await MetaMcpClient(
                config=MetaReadClientConfig(
                    "https://meta-mcp.test", timeout_seconds=1, max_retries=1
                ),
                http_client=http_client,
                credential_resolver=Resolver(),
            ).list_ad_accounts(credential_reference="opaque-reference")
    assert raised.value.code == ErrorCode.RATE_LIMITED and calls == 1
