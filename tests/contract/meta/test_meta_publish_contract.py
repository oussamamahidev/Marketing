"""P12 fixed-shape contract for the single safe paused Meta publication tool."""

from __future__ import annotations

import json
from uuid import uuid4

import httpx2
import pytest

from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.meta_gateway import MetaPausedCampaignRequest
from marketing_ai.infrastructure.integrations.meta.mcp_client import MetaReadClientConfig
from marketing_ai.infrastructure.integrations.meta.mutations import MetaMutationClient
from tests.support.controls import AllowedWrites


class Resolver:
    def resolve(self, reference: str) -> str:
        assert reference == "opaque-reference"
        return "token-canary"


def request() -> MetaPausedCampaignRequest:
    return MetaPausedCampaignRequest(
        external_account_id="act_123",
        objective="SALES",
        daily_budget_centimes=5000,
        creative_reference=str(uuid4()),
        headline="Practical value",
        primary_text="Discover the product.",
        call_to_action="SHOP_NOW",
        locations=("MA",),
        idempotency_key="publish-request-key",
    )


@pytest.mark.anyio
async def test_publish_uses_only_the_fixed_paused_composite_tool() -> None:
    seen: list[httpx2.Request] = []

    async def handler(incoming: httpx2.Request) -> httpx2.Response:
        seen.append(incoming)
        return httpx2.Response(
            200,
            json={
                "publication": {
                    "account_id": "act_123",
                    "campaign_id": "campaign_1",
                    "ad_set_id": "adset_1",
                    "creative_id": "creative_1",
                    "ad_id": "ad_1",
                    "status": "PAUSED",
                }
            },
        )

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as http_client:
        payload = await MetaMutationClient(
            config=MetaReadClientConfig("https://meta-mcp.test", timeout_seconds=1, max_retries=3),
            http_client=http_client,
            credential_resolver=Resolver(),
            writes=AllowedWrites(),
        ).create_paused_campaign(credential_reference="opaque-reference", request=request())
    arguments = json.loads(seen[0].content)
    assert seen[0].url.path == "/tools/call"
    assert arguments["tool"] == "meta.ads.campaigns.create_paused"
    assert arguments["arguments"]["initial_status"] == "PAUSED"
    assert arguments["arguments"]["idempotency_key"] == "publish-request-key"
    assert "token-canary" not in str(arguments)
    assert payload["publication"]


@pytest.mark.anyio
async def test_ambiguous_write_timeout_is_not_retried() -> None:
    calls = 0

    async def timeout(incoming: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        raise httpx2.ReadTimeout("synthetic", request=incoming)

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(timeout)) as http_client:
        with pytest.raises(ApplicationError) as raised:
            await MetaMutationClient(
                config=MetaReadClientConfig(
                    "https://meta-mcp.test", timeout_seconds=1, max_retries=3
                ),
                http_client=http_client,
                credential_resolver=Resolver(),
                writes=AllowedWrites(),
            ).create_paused_campaign(credential_reference="opaque-reference", request=request())
    assert raised.value.code is ErrorCode.UPSTREAM_TIMEOUT
    assert calls == 1


@pytest.mark.anyio
async def test_gateway_requires_all_identifiers_before_it_accepts_paused_success() -> None:
    from typing import Any, cast

    from marketing_ai.infrastructure.integrations.meta.gateway import MetaMcpGateway

    class Mutation:
        async def create_paused_campaign(self, **kwargs: object) -> dict[str, object]:
            return {
                "publication": {
                    "account_id": "act_123",
                    "campaign_id": "campaign_1",
                    "ad_set_id": "adset_1",
                    "creative_id": "creative_1",
                    "ad_id": "ad_1",
                    "status": "PAUSED",
                }
            }

    result = await MetaMcpGateway(
        cast(Any, object()), cast(Any, Mutation())
    ).create_paused_campaign(
        seller_id=uuid4(), credential_reference="opaque-reference", request=request()
    )
    assert result.is_complete_paused

    class MissingIdentifier(Mutation):
        async def create_paused_campaign(self, **kwargs: object) -> dict[str, object]:
            return {
                "publication": {
                    "account_id": "act_123",
                    "campaign_id": "campaign_1",
                    "status": "PAUSED",
                }
            }

    with pytest.raises(ApplicationError) as raised:
        await MetaMcpGateway(
            cast(Any, object()), cast(Any, MissingIdentifier())
        ).create_paused_campaign(
            seller_id=uuid4(), credential_reference="opaque-reference", request=request()
        )
    assert raised.value.code is ErrorCode.UPSTREAM_INVALID_RESPONSE


class ExpiredResolver:
    def resolve(self, reference: str) -> str:
        del reference
        raise KeyError("credential expired")


@pytest.mark.anyio
async def test_expired_credential_blocks_publish_before_an_http_call() -> None:
    calls = 0

    async def handler(incoming: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        del incoming
        calls += 1
        return httpx2.Response(200)

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as http_client:
        with pytest.raises(ApplicationError) as raised:
            await MetaMutationClient(
                config=MetaReadClientConfig(
                    "https://meta-mcp.test", timeout_seconds=1, max_retries=3
                ),
                http_client=http_client,
                credential_resolver=ExpiredResolver(),
                writes=AllowedWrites(),
            ).create_paused_campaign(credential_reference="expired-reference", request=request())

    assert raised.value.code is ErrorCode.FORBIDDEN
    assert calls == 0


@pytest.mark.anyio
async def test_publish_connection_failure_is_not_retried() -> None:
    calls = 0

    async def unavailable(incoming: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        raise httpx2.ConnectError("synthetic", request=incoming)

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(unavailable)) as http_client:
        with pytest.raises(ApplicationError) as raised:
            await MetaMutationClient(
                config=MetaReadClientConfig(
                    "https://meta-mcp.test", timeout_seconds=1, max_retries=3
                ),
                http_client=http_client,
                credential_resolver=Resolver(),
                writes=AllowedWrites(),
            ).create_paused_campaign(credential_reference="opaque-reference", request=request())

    assert raised.value.code is ErrorCode.DEPENDENCY_UNAVAILABLE
    assert calls == 1


@pytest.mark.anyio
async def test_publish_rate_limit_is_a_safe_non_retried_failure() -> None:
    calls = 0

    async def rate_limited(incoming: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        del incoming
        calls += 1
        return httpx2.Response(429)

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(rate_limited)) as http_client:
        with pytest.raises(ApplicationError) as raised:
            await MetaMutationClient(
                config=MetaReadClientConfig(
                    "https://meta-mcp.test", timeout_seconds=1, max_retries=3
                ),
                http_client=http_client,
                credential_resolver=Resolver(),
                writes=AllowedWrites(),
            ).create_paused_campaign(credential_reference="opaque-reference", request=request())

    assert raised.value.code is ErrorCode.RATE_LIMITED
    assert calls == 1


@pytest.mark.anyio
async def test_publish_rejects_a_malformed_meta_response() -> None:
    async def malformed(incoming: httpx2.Request) -> httpx2.Response:
        del incoming
        return httpx2.Response(200, content=b"not-json")

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(malformed)) as http_client:
        with pytest.raises(ApplicationError) as raised:
            await MetaMutationClient(
                config=MetaReadClientConfig(
                    "https://meta-mcp.test", timeout_seconds=1, max_retries=3
                ),
                http_client=http_client,
                credential_resolver=Resolver(),
                writes=AllowedWrites(),
            ).create_paused_campaign(credential_reference="opaque-reference", request=request())

    assert raised.value.code is ErrorCode.UPSTREAM_INVALID_RESPONSE
