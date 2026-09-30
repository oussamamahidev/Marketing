"""Single-use Meta MCP mutation transport; ambiguous writes are never retried."""

from __future__ import annotations

from collections.abc import Mapping
from time import perf_counter

import httpx2
from prometheus_client import Counter, Histogram

from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.meta_gateway import MetaPausedCampaignRequest
from marketing_ai.infrastructure.integrations.meta.mcp_client import (
    CredentialResolver,
    MetaReadClientConfig,
)

META_WRITES = Counter(
    "marketing_ai_meta_writes_total", "Meta mutation adapter outcomes", ["operation", "outcome"]
)
META_WRITE_DURATION = Histogram(
    "marketing_ai_meta_write_duration_seconds",
    "Meta mutation adapter latency",
    ["operation", "outcome"],
)


class MetaMutationClient:
    """Calls one fixed idempotency-aware tool and never retries an attempted write."""

    _CREATE_PAUSED_CAMPAIGN = "meta.ads.campaigns.create_paused"

    def __init__(
        self,
        *,
        config: MetaReadClientConfig,
        http_client: httpx2.AsyncClient,
        credential_resolver: CredentialResolver,
    ) -> None:
        self._config = config
        self._http_client = http_client
        self._credential_resolver = credential_resolver

    async def create_paused_campaign(
        self, *, credential_reference: str, request: MetaPausedCampaignRequest
    ) -> Mapping[str, object]:
        operation = "create_paused_campaign"
        started = perf_counter()
        if not credential_reference:
            self._record(operation, "not_found", started)
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        try:
            token = self._credential_resolver.resolve(credential_reference)
        except Exception:
            self._record(operation, "forbidden", started)
            raise ApplicationError(ErrorCode.FORBIDDEN) from None
        if not token:
            self._record(operation, "forbidden", started)
            raise ApplicationError(ErrorCode.FORBIDDEN)
        arguments = {
            "account_id": request.external_account_id,
            "objective": request.objective,
            "daily_budget_centimes": request.daily_budget_centimes,
            "creative_reference": request.creative_reference,
            "headline": request.headline,
            "primary_text": request.primary_text,
            "call_to_action": request.call_to_action,
            "locations": list(request.locations),
            "idempotency_key": request.idempotency_key,
            "initial_status": "PAUSED",
        }
        try:
            response = await self._http_client.post(
                self._config.base_url + "/tools/call",
                json={"tool": self._CREATE_PAUSED_CAMPAIGN, "arguments": arguments},
                headers={"Accept": "application/json", "Authorization": f"Bearer {token}"},
                timeout=self._config.timeout_seconds,
                follow_redirects=False,
            )
        except httpx2.TimeoutException:
            self._record(operation, "timeout", started)
            raise ApplicationError(ErrorCode.UPSTREAM_TIMEOUT) from None
        except httpx2.RequestError:
            self._record(operation, "unavailable", started)
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
        if response.status_code in {401, 403}:
            self._record(operation, "forbidden", started)
            raise ApplicationError(ErrorCode.FORBIDDEN)
        if response.status_code == 404:
            self._record(operation, "not_found", started)
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if response.status_code == 429:
            self._record(operation, "rate_limited", started)
            raise ApplicationError(ErrorCode.RATE_LIMITED)
        if response.status_code >= 500:
            self._record(operation, "unavailable", started)
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)
        if not 200 <= response.status_code < 300:
            self._record(operation, "rejected", started)
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        try:
            payload = response.json()
        except ValueError:
            self._record(operation, "invalid_response", started)
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE) from None
        if not isinstance(payload, dict):
            self._record(operation, "invalid_response", started)
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        self._record(operation, "success", started)
        return payload

    @staticmethod
    def _record(operation: str, outcome: str, started: float) -> None:
        META_WRITES.labels(operation=operation, outcome=outcome).inc()
        META_WRITE_DURATION.labels(operation=operation, outcome=outcome).observe(
            perf_counter() - started
        )
