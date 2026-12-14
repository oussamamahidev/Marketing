"""Trace complete HTTP lifetimes and serve only protected aggregate metrics.

Pure ASGI wrapper never reads bodies/credentials into evidence. Main owns routing
and security placement; integration/observability tests cover export and denial.
"""

import asyncio
import hmac
import os
from collections.abc import Callable
from time import perf_counter
from typing import cast

from prometheus_client import CONTENT_TYPE_LATEST, REGISTRY, CollectorRegistry, generate_latest
from starlette.datastructures import Headers
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.core.telemetry import Telemetry, operation, remote_parent
from marketing_ai.observability.metrics import record_http


class TelemetryMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        runtime = getattr(scope["app"].state, "telemetry", None) or Telemetry()
        parents = Headers(scope=scope).getlist("traceparent")
        parent = remote_parent(parents[0] if len(parents) == 1 else None)
        started, status, cancelled = perf_counter(), 500, False

        async def observed_send(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        try:
            with runtime.activate(), operation("http.request", parent=parent) as observation:
                await self.app(scope, receive, observed_send)
                if status >= 400:
                    observation.outcome = "failure"
                if status >= 500:
                    runtime.capture(ErrorCode.INTERNAL_ERROR, "http.request")
        except asyncio.CancelledError:
            cancelled = True
            raise
        finally:
            record_http(scope["method"], status, perf_counter() - started, cancelled=cancelled)


async def metrics_response(request: Request) -> Response:
    settings = request.app.state.settings
    values = request.headers.getlist("authorization")
    token = settings.METRICS_BEARER_TOKEN
    if (
        token is None
        or len(values) != 1
        or not hmac.compare_digest(
            values[0].encode(), ("Bearer " + token.get_secret_value()).encode()
        )
    ):
        raise ApplicationError(ErrorCode.UNAUTHENTICATED)
    try:
        registry = REGISTRY
        if os.environ.get("PROMETHEUS_MULTIPROC_DIR"):
            from prometheus_client.multiprocess import MultiProcessCollector

            registry = CollectorRegistry()
            cast(Callable[[CollectorRegistry], object], MultiProcessCollector)(registry)
        output = generate_latest(registry)
    except Exception:
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
    return Response(
        output, headers={"Content-Type": CONTENT_TYPE_LATEST, "Cache-Control": "no-store"}
    )
