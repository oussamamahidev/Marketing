"""Allowlisted, bounded read-only MCP-over-HTTP Meta client."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass
from time import perf_counter
from typing import TYPE_CHECKING, Protocol
from urllib.parse import urlsplit

import httpx2
from prometheus_client import Counter, Histogram

from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.core.telemetry import outbound_headers

META_READS = Counter(
    "marketing_ai_meta_reads_total", "Meta read adapter outcomes", ["operation", "outcome"]
)
META_READ_DURATION = Histogram(
    "marketing_ai_meta_read_duration_seconds", "Meta read adapter latency", ["operation", "outcome"]
)


class CredentialResolver(Protocol):
    def resolve(self, reference: str) -> str: ...


@dataclass(frozen=True)
class MetaReadClientConfig:
    base_url: str
    timeout_seconds: int
    max_retries: int

    def __post_init__(self) -> None:
        parsed = urlsplit(self.base_url)
        try:
            parsed.port
        except ValueError:
            raise ValueError("Meta MCP base URL must be a credential-free origin") from None
        if (
            parsed.scheme not in {"https", "http"}
            or not parsed.netloc
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
            or parsed.path not in {"", "/"}
            or self.base_url.endswith("/")
        ):
            raise ValueError("Meta MCP base URL must be a credential-free origin")
        if self.timeout_seconds <= 0 or self.max_retries < 0:
            raise ValueError("Meta MCP timeout and retry settings must be bounded")


class MetaMcpClient:
    """Provider tool names are private constants; callers cannot select a tool."""

    _LIST_AD_ACCOUNTS = "meta.ads.accounts.list"
    _CAMPAIGN_INSIGHTS = "meta.ads.campaigns.insights.get"
    _FIND_PAUSED_CAMPAIGN = "meta.ads.campaigns.find_by_idempotency_key"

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

    async def list_ad_accounts(self, *, credential_reference: str) -> Mapping[str, object]:
        return await self._read(
            operation="list_ad_accounts",
            tool=self._LIST_AD_ACCOUNTS,
            credential_reference=credential_reference,
            arguments={},
        )

    async def get_campaign_insights(
        self,
        *,
        credential_reference: str,
        account_id: str,
        campaign_id: str,
        date_start: str,
        date_end: str,
    ) -> Mapping[str, object]:
        return await self._read(
            operation="campaign_insights",
            tool=self._CAMPAIGN_INSIGHTS,
            credential_reference=credential_reference,
            arguments={
                "account_id": account_id,
                "campaign_id": campaign_id,
                "date_start": date_start,
                "date_end": date_end,
            },
        )

    async def find_paused_campaign(
        self,
        *,
        credential_reference: str,
        account_id: str,
        idempotency_key: str,
    ) -> Mapping[str, object]:
        return await self._read(
            operation="find_paused_campaign",
            tool=self._FIND_PAUSED_CAMPAIGN,
            credential_reference=credential_reference,
            arguments={"account_id": account_id, "idempotency_key": idempotency_key},
        )

    async def _read(
        self,
        *,
        operation: str,
        tool: str,
        credential_reference: str,
        arguments: Mapping[str, str],
    ) -> Mapping[str, object]:
        if not credential_reference:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        started = perf_counter()
        try:
            token = self._credential_resolver.resolve(credential_reference)
        except Exception:
            self._record(operation, "forbidden", started)
            raise ApplicationError(ErrorCode.FORBIDDEN) from None
        if not token:
            self._record(operation, "forbidden", started)
            raise ApplicationError(ErrorCode.FORBIDDEN)
        for attempt in range(self._config.max_retries + 1):
            try:
                response = await self._http_client.post(
                    self._config.base_url + "/tools/call",
                    json={"tool": tool, "arguments": dict(arguments)},
                    headers={
                        "Accept": "application/json",
                        "Authorization": f"Bearer {token}",
                        **outbound_headers(),
                    },
                    timeout=self._config.timeout_seconds,
                    follow_redirects=False,
                )
            except httpx2.TimeoutException:
                if attempt == self._config.max_retries:
                    self._record(operation, "timeout", started)
                    raise ApplicationError(ErrorCode.UPSTREAM_TIMEOUT) from None
                continue
            except httpx2.RequestError:
                if attempt == self._config.max_retries:
                    self._record(operation, "unavailable", started)
                    raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
                continue
            if response.status_code in {401, 403}:
                self._record(operation, "forbidden", started)
                raise ApplicationError(ErrorCode.FORBIDDEN)
            if response.status_code == 404:
                self._record(operation, "not_found", started)
                raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
            if response.status_code == 429:
                retry_after = self._retry_after_seconds(response.headers.get("Retry-After"))
                if (
                    retry_after is not None
                    and retry_after <= self._config.timeout_seconds
                    and attempt < self._config.max_retries
                ):
                    await asyncio.sleep(retry_after)
                    continue
                self._record(operation, "rate_limited", started)
                raise ApplicationError(ErrorCode.RATE_LIMITED)
            if response.status_code >= 500:
                if attempt == self._config.max_retries:
                    self._record(operation, "unavailable", started)
                    raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)
                continue
            if not 200 <= response.status_code < 300:
                self._record(operation, "invalid_response", started)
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
        raise AssertionError("bounded Meta read must return or raise")

    @staticmethod
    def _retry_after_seconds(value: str | None) -> float | None:
        try:
            seconds = float(value) if value is not None else None
        except ValueError:
            return None
        return seconds if seconds is not None and 0 <= seconds else None

    @staticmethod
    def _record(operation: str, outcome: str, started: float) -> None:
        META_READS.labels(operation=operation, outcome=outcome).inc()
        META_READ_DURATION.labels(operation=operation, outcome=outcome).observe(
            perf_counter() - started
        )


def meta_read_client_config_from_settings(*, settings: "Settings") -> MetaReadClientConfig:
    """Build bounded read transport settings only when a Meta MCP endpoint exists."""
    from marketing_ai.core.config import ConfigurationError

    if settings.META_MCP_BASE_URL is None:
        raise ConfigurationError("Meta MCP read endpoint configuration is incomplete")
    return MetaReadClientConfig(
        base_url=settings.META_MCP_BASE_URL,
        timeout_seconds=settings.META_WRITE_TIMEOUT_SECONDS,
        max_retries=settings.MAX_RETRIES_META_WRITE,
    )


if TYPE_CHECKING:
    from marketing_ai.core.config import Settings
