"""Exercise HTTP/graph/provider/Meta SDK nesting and fail-safe private export."""

import asyncio
import json
from collections.abc import Sequence
from typing import Any
from uuid import uuid4

import httpx2
import pytest
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, SpanExporter, SpanExportResult
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from marketing_ai.core.config import Settings
from marketing_ai.core.logging import correlation_id_context, trace_id_context
from marketing_ai.core.telemetry import (
    SafeSpanExporter,
    Telemetry,
    operation,
    runtime_context,
    scrub_event,
    traced,
)
from marketing_ai.infrastructure.integrations.meta.gateway import MetaMcpGateway
from marketing_ai.infrastructure.integrations.meta.mcp_client import (
    MetaMcpClient,
    MetaReadClientConfig,
)
from marketing_ai.infrastructure.llm.client import LlmClient
from marketing_ai.main import create_app
from tests.contract.meta.test_meta_gateway_contract import Resolver
from tests.support.rate_limit import MemoryRateLimiter
from tests.unit.ai.test_campaign_creation_graph import InvalidThenValidProvider, command, graph


def runtime(exporter: SpanExporter) -> Telemetry:
    provider = TracerProvider(shutdown_on_exit=False)
    provider.add_span_processor(SimpleSpanProcessor(SafeSpanExporter(exporter)))
    return Telemetry(provider)


@pytest.mark.anyio
async def test_http_graph_llm_meta_share_trace_without_sensitive_export(settings: Settings) -> None:
    exporter = InMemorySpanExporter()
    telemetry = runtime(exporter)
    app = create_app(settings, telemetry=telemetry, rate_limiter=MemoryRateLimiter(settings))
    provider = InvalidThenValidProvider()

    class Transport:
        async def complete_json(
            self, *, system_prompt: str, user_prompt: str, max_output_tokens: int
        ) -> tuple[str, int, int, int, str]:
            from marketing_ai.infrastructure.llm.provider import LlmRequest

            response = await provider.generate(
                LlmRequest(
                    system_prompt,
                    user_prompt,
                    settings.MAX_INPUT_TOKENS_PER_RUN,
                    max_output_tokens,
                    settings.LLM_REQUEST_TIMEOUT_SECONDS,
                    (),
                )
            )
            return (
                response.content,
                response.input_tokens,
                response.output_tokens,
                response.estimated_cost_centimes,
                response.model_version,
            )

    @traced("application.propose")
    async def use_case() -> None:
        state = await graph(settings, LlmClient(Transport())).run(command(settings))
        assert state.get("proposal")
        async with httpx2.AsyncClient(
            transport=httpx2.MockTransport(
                lambda request: httpx2.Response(200, json={"accounts": []})
            )
        ) as client:
            gateway = MetaMcpGateway(
                MetaMcpClient(
                    config=MetaReadClientConfig("https://meta.test", 1, 0),
                    http_client=client,
                    credential_resolver=Resolver(),
                )
            )
            await gateway.list_ad_accounts(
                seller_id=uuid4(), credential_reference="opaque-reference"
            )

    @app.get("/_p21/workflow")
    async def workflow() -> dict[str, bool]:
        await use_case()
        return {"ok": True}

    correlation = str(uuid4())
    trace = "1" * 32
    async with app.router.lifespan_context(app):
        async with httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app), base_url="http://test"
        ) as client:
            response = await client.get(
                "/_p21/workflow?token=trace-private-canary",
                headers={
                    "traceparent": f"00-{trace}-{'2' * 16}-01",
                    "baggage": "token=trace-private-canary",
                    "tracestate": "vendor=trace-private-canary",
                    "x-correlation-id": correlation,
                },
            )
            assert response.status_code == 200
            assert response.headers["x-correlation-id"] == correlation
    spans = exporter.get_finished_spans()
    names = {span.name for span in spans}
    assert {
        "http.request",
        "application.propose",
        "graph.proposal",
        "llm.generate",
        "meta.accounts",
    } <= names
    assert {span.context.trace_id for span in spans if span.context} == {int(trace, 16)}
    root = next(span for span in spans if span.name == "http.request")
    application = next(span for span in spans if span.name == "application.propose")
    graph_span = next(span for span in spans if span.name == "graph.proposal")
    assert (
        application.parent and root.context and application.parent.span_id == root.context.span_id
    )
    assert (
        graph_span.parent
        and application.context
        and graph_span.parent.span_id == application.context.span_id
    )
    assert all(
        span.parent and graph_span.context and span.parent.span_id == graph_span.context.span_id
        for span in spans
        if span.name == "llm.generate"
    )
    assert all(
        span.attributes and span.attributes["correlation_id"] == correlation for span in spans
    )
    assert all(not span.events and not span.links for span in spans)
    exported = str(
        [(span.name, span.attributes, span.resource.attributes, span.context) for span in spans]
    )
    assert "canary" not in exported and "token-canary" not in exported
    assert (
        trace_id_context.get() is None
        and correlation_id_context.get() is None
        and runtime_context.get() is None
    )


@pytest.mark.anyio
async def test_exporter_failure_does_not_change_http_result(settings: Settings) -> None:
    class Broken(SpanExporter):
        def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
            raise RuntimeError("exporter-secret-canary")

    app = create_app(settings, telemetry=runtime(Broken()))
    async with app.router.lifespan_context(app):
        async with httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app), base_url="http://test"
        ) as client:
            assert (await client.get("/health/live")).status_code == 200


def test_scrubber_rebuilds_payload_with_no_exception_user_or_breadcrumb_data() -> None:
    canary = "sentry-private-canary"
    event: Any = {
        "request": {"headers": {"Authorization": canary}},
        "user": {"email": canary},
        "exception": {"values": [{"value": canary}]},
        "extra": {"prompt": canary},
        "breadcrumbs": {"values": [{"message": canary}]},
        "tags": {"seller_id": canary, "operation": canary, "error_code": canary},
    }
    clean = scrub_event(event, {"exc_info": RuntimeError(canary)})
    assert canary not in json.dumps(clean)
    assert set(clean) == {"level", "message", "tags", "fingerprint"}


@pytest.mark.anyio
async def test_concurrent_contexts_and_cancellation_are_isolated() -> None:
    exporter = InMemorySpanExporter()
    telemetry = runtime(exporter)

    async def run(value: str) -> None:
        token = correlation_id_context.set(value)
        try:
            with telemetry.activate(), operation("llm.generate"):
                await asyncio.sleep(0)
                assert correlation_id_context.get() == value
                raise asyncio.CancelledError
        finally:
            correlation_id_context.reset(token)

    await asyncio.gather(run(str(uuid4())), run(str(uuid4())), return_exceptions=True)
    spans = exporter.get_finished_spans()
    assert len(spans) == 2
    assert {span.attributes["outcome"] for span in spans if span.attributes} == {"cancelled"}
    assert correlation_id_context.get() is None and trace_id_context.get() is None
    telemetry.close()


@pytest.mark.anyio
async def test_metrics_endpoint_requires_separate_scrape_credential_and_security_headers(
    settings_values: dict[str, Any],
) -> None:
    settings = Settings(
        _env_file=None,
        **(
            settings_values
            | {
                "METRICS_ENABLED": True,
                "METRICS_BEARER_TOKEN": "scrape-credential-private-canary",
                "REDIS_URL": "redis://127.0.0.1:1/0",
                "REDIS_SOCKET_TIMEOUT_SECONDS": 1,
                "OBSERVABILITY_COLLECTION_INTERVAL_SECONDS": 1,
                "OBSERVABILITY_COLLECTION_TIMEOUT_SECONDS": 1,
            }
        ),
    )
    app = create_app(settings)
    async with app.router.lifespan_context(app):
        async with httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app), base_url="http://test"
        ) as client:
            assert (await client.get("/internal/metrics")).status_code == 401
            headers = {"Authorization": "Bearer scrape-credential-private-canary"}
            response = await client.get("/internal/metrics", headers=headers)
            assert response.status_code == 200
            assert "marketing_ai_http_requests_total" in response.text
            assert "private-canary" not in response.text
            assert response.headers["x-content-type-options"] == "nosniff"
            assert response.headers["cache-control"] == "no-store"
            assert "/internal/metrics" not in app.openapi()["paths"]
            assert (
                await client.get(
                    "/internal/metrics", headers=headers | {"Origin": "https://evil.test"}
                )
            ).status_code == 403
            duplicated = [("Authorization", headers["Authorization"])] * 2
            assert (await client.get("/internal/metrics", headers=duplicated)).status_code == 401
