"""P14 fixed-shape contract tests for deterministic Meta campaign status actions."""

from __future__ import annotations

import json
from typing import Any, cast
from uuid import uuid4

import httpx2
import pytest

from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.infrastructure.integrations.meta.gateway import MetaMcpGateway
from marketing_ai.infrastructure.integrations.meta.mcp_client import MetaReadClientConfig
from marketing_ai.infrastructure.integrations.meta.mutations import MetaMutationClient
from tests.support.controls import AllowedWrites


class Resolver:
    def resolve(self, reference: str) -> str:
        assert reference == "opaque-reference"
        return "token-canary"


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("method", "tool", "expected_status"),
    (
        ("pause_campaign", "meta.ads.campaigns.pause", "PAUSED"),
        ("resume_campaign", "meta.ads.campaigns.resume", "ACTIVE"),
    ),
)
async def test_status_action_uses_an_allowlisted_idempotent_mutation_shape(
    method: str, tool: str, expected_status: str
) -> None:
    seen: list[httpx2.Request] = []

    async def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(
            200,
            json={
                "campaign": {
                    "account_id": "act_123",
                    "campaign_id": "campaign_123",
                    "status": expected_status,
                }
            },
        )

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as http_client:
        client = MetaMutationClient(
            config=MetaReadClientConfig("https://meta-mcp.test", timeout_seconds=1, max_retries=3),
            http_client=http_client,
            credential_resolver=Resolver(),
            writes=AllowedWrites(),
        )
        payload = await getattr(client, method)(
            credential_reference="opaque-reference",
            external_account_id="act_123",
            external_campaign_id="campaign_123",
            idempotency_key="action-key",
        )

    request_body = json.loads(seen[0].content)
    assert request_body == {
        "tool": tool,
        "arguments": {
            "account_id": "act_123",
            "campaign_id": "campaign_123",
            "idempotency_key": "action-key",
        },
    }
    assert "token-canary" not in str(request_body)
    assert payload["campaign"]


@pytest.mark.anyio
async def test_status_action_timeout_is_not_retried_and_gateway_rejects_wrong_result() -> None:
    calls = 0

    async def timeout(request: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        raise httpx2.ReadTimeout("synthetic", request=request)

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(timeout)) as http_client:
        client = MetaMutationClient(
            config=MetaReadClientConfig("https://meta-mcp.test", timeout_seconds=1, max_retries=3),
            http_client=http_client,
            credential_resolver=Resolver(),
            writes=AllowedWrites(),
        )
        with pytest.raises(ApplicationError) as raised:
            await client.pause_campaign(
                credential_reference="opaque-reference",
                external_account_id="act_123",
                external_campaign_id="campaign_123",
                idempotency_key="action-key",
            )
    assert raised.value.code is ErrorCode.UPSTREAM_TIMEOUT
    assert calls == 1

    class WrongMutation:
        async def pause_campaign(self, **_: object) -> dict[str, object]:
            return {
                "campaign": {
                    "account_id": "act_other",
                    "campaign_id": "campaign_123",
                    "status": "PAUSED",
                }
            }

    with pytest.raises(ApplicationError) as mismatch:
        await MetaMcpGateway(cast(Any, object()), cast(Any, WrongMutation())).pause_campaign(
            seller_id=uuid4(),
            credential_reference="opaque-reference",
            external_account_id="act_123",
            external_campaign_id="campaign_123",
            idempotency_key="action-key",
        )
    assert mismatch.value.code is ErrorCode.UPSTREAM_INVALID_RESPONSE


class ExpiredResolver:
    def resolve(self, reference: str) -> str:
        del reference
        raise KeyError("expired credential")


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("failure", "expected"),
    (
        ("rate_limited", ErrorCode.RATE_LIMITED),
        ("connection", ErrorCode.DEPENDENCY_UNAVAILABLE),
    ),
)
async def test_status_action_translates_definite_rate_and_connection_failures(
    failure: str, expected: ErrorCode
) -> None:
    calls = 0

    async def handler(request: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        if failure == "rate_limited":
            return httpx2.Response(429)
        raise httpx2.ConnectError("synthetic", request=request)

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as http_client:
        client = MetaMutationClient(
            config=MetaReadClientConfig("https://meta-mcp.test", timeout_seconds=1, max_retries=3),
            http_client=http_client,
            credential_resolver=Resolver(),
            writes=AllowedWrites(),
        )
        with pytest.raises(ApplicationError) as raised:
            await client.resume_campaign(
                credential_reference="opaque-reference",
                external_account_id="act_123",
                external_campaign_id="campaign_123",
                idempotency_key="action-key",
            )
    assert raised.value.code is expected
    assert calls == 1


@pytest.mark.anyio
async def test_expired_credential_and_malformed_status_response_fail_closed() -> None:
    transport_called = False

    async def handler(request: httpx2.Request) -> httpx2.Response:
        nonlocal transport_called
        del request
        transport_called = True
        return httpx2.Response(200)

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as http_client:
        client = MetaMutationClient(
            config=MetaReadClientConfig("https://meta-mcp.test", timeout_seconds=1, max_retries=3),
            http_client=http_client,
            credential_resolver=ExpiredResolver(),
            writes=AllowedWrites(),
        )
        with pytest.raises(ApplicationError) as expired:
            await client.pause_campaign(
                credential_reference="expired-reference",
                external_account_id="act_123",
                external_campaign_id="campaign_123",
                idempotency_key="action-key",
            )
    assert expired.value.code is ErrorCode.FORBIDDEN
    assert not transport_called

    class MalformedMutation:
        async def resume_campaign(self, **_: object) -> dict[str, object]:
            return {"campaign": {"account_id": "act_123", "campaign_id": "campaign_123"}}

    with pytest.raises(ApplicationError) as malformed:
        await MetaMcpGateway(cast(Any, object()), cast(Any, MalformedMutation())).resume_campaign(
            seller_id=uuid4(),
            credential_reference="opaque-reference",
            external_account_id="act_123",
            external_campaign_id="campaign_123",
            idempotency_key="action-key",
        )
    assert malformed.value.code is ErrorCode.UPSTREAM_INVALID_RESPONSE
