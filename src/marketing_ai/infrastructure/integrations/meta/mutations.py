"""Single-use Meta MCP mutation transport; ambiguous writes are never retried."""

from __future__ import annotations

from collections.abc import Mapping
from time import perf_counter

import httpx2
from prometheus_client import Counter, Histogram

from marketing_ai.application.admin.controls import WriteControl, require_writes
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.core.telemetry import outbound_headers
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
    _PAUSE_CAMPAIGN = "meta.ads.campaigns.pause"
    _RESUME_CAMPAIGN = "meta.ads.campaigns.resume"

    def __init__(
        self,
        *,
        config: MetaReadClientConfig,
        http_client: httpx2.AsyncClient,
        credential_resolver: CredentialResolver,
        writes: WriteControl | None = None,
    ) -> None:
        self._config = config
        self._http_client = http_client
        self._credential_resolver = credential_resolver
        self._writes = writes

    async def create_paused_campaign(
        self, *, credential_reference: str, request: MetaPausedCampaignRequest
    ) -> Mapping[str, object]:
        operation = "create_paused_campaign"
        started = perf_counter()
        await require_writes(self._writes)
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
                headers={
                    "Accept": "application/json",
                    "Authorization": f"Bearer {token}",
                    **outbound_headers(),
                },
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

    async def pause_campaign(
        self,
        *,
        credential_reference: str,
        external_account_id: str,
        external_campaign_id: str,
        idempotency_key: str,
    ) -> Mapping[str, object]:
        return await self._change_campaign_status(
            operation="pause_campaign",
            tool=self._PAUSE_CAMPAIGN,
            credential_reference=credential_reference,
            external_account_id=external_account_id,
            external_campaign_id=external_campaign_id,
            idempotency_key=idempotency_key,
        )

    async def resume_campaign(
        self,
        *,
        credential_reference: str,
        external_account_id: str,
        external_campaign_id: str,
        idempotency_key: str,
    ) -> Mapping[str, object]:
        return await self._change_campaign_status(
            operation="resume_campaign",
            tool=self._RESUME_CAMPAIGN,
            credential_reference=credential_reference,
            external_account_id=external_account_id,
            external_campaign_id=external_campaign_id,
            idempotency_key=idempotency_key,
        )

    async def _change_campaign_status(
        self,
        *,
        operation: str,
        tool: str,
        credential_reference: str,
        external_account_id: str,
        external_campaign_id: str,
        idempotency_key: str,
    ) -> Mapping[str, object]:
        started = perf_counter()
        await require_writes(self._writes)
        if not credential_reference:
            self._record(operation, "not_found", started)
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if not external_account_id or not external_campaign_id or not idempotency_key:
            self._record(operation, "invalid_request", started)
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        try:
            token = self._credential_resolver.resolve(credential_reference)
        except Exception:
            self._record(operation, "forbidden", started)
            raise ApplicationError(ErrorCode.FORBIDDEN) from None
        if not token:
            self._record(operation, "forbidden", started)
            raise ApplicationError(ErrorCode.FORBIDDEN)
        try:
            response = await self._http_client.post(
                self._config.base_url + "/tools/call",
                json={
                    "tool": tool,
                    "arguments": {
                        "account_id": external_account_id,
                        "campaign_id": external_campaign_id,
                        "idempotency_key": idempotency_key,
                    },
                },
                headers={
                    "Accept": "application/json",
                    "Authorization": f"Bearer {token}",
                    **outbound_headers(),
                },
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
