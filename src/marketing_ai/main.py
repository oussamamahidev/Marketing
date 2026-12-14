"""Compose validated runtime settings, logging, middleware, errors and health."""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from marketing_ai.api.dependencies import ReadinessProbe
from marketing_ai.api.error_handlers import register_error_handlers
from marketing_ai.api.middleware import RequestContextMiddleware
from marketing_ai.api.v1.router import router
from marketing_ai.core.config import Settings, load_settings
from marketing_ai.core.logging import configure_logging
from marketing_ai.core.telemetry import Telemetry, configure_telemetry
from marketing_ai.infrastructure.database.session import Database
from marketing_ai.infrastructure.redis.client import create_redis_client, redis_ready, redis_url
from marketing_ai.observability.backlog import collect_backlogs
from marketing_ai.observability.http import TelemetryMiddleware, metrics_response
from marketing_ai.runtime.integrations import configured_integrations
from marketing_ai.security.headers import (
    CORS_EXPOSE_HEADERS,
    CORS_HEADERS,
    CORS_METHODS,
    SecurityMiddleware,
)
from marketing_ai.security.rate_limit import RateLimiter, RedisRateLimiter, UnavailableRateLimiter


def create_app(
    settings: Settings | None = None,
    *,
    readiness_probes: tuple[ReadinessProbe, ...] = (),
    rate_limiter: RateLimiter | None = None,
    telemetry: Telemetry | None = None,
) -> FastAPI:
    configuration = settings if settings is not None else load_settings()
    if "postgresql" in {probe.name for probe in readiness_probes} or len(
        {probe.name for probe in readiness_probes}
    ) != len(readiness_probes):
        raise ValueError("Readiness probe names must be unique")

    if configuration.REDIS_URL:
        from marketing_ai.core.config import ConfigurationError

        redis_url(configuration)
        if configuration.REDIS_SOCKET_TIMEOUT_SECONDS is None:
            raise ConfigurationError("REDIS_SOCKET_TIMEOUT_SECONDS: required for Redis integration")
        if "redis" in {probe.name for probe in readiness_probes}:
            raise ValueError("Readiness probe names must be unique")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        configure_logging(environment=configuration.ENVIRONMENT, level=configuration.LOG_LEVEL)
        logger = logging.getLogger(__name__)
        logger.info("service_started")
        app.state.telemetry = telemetry or configure_telemetry(configuration)
        redis_client = create_redis_client(configuration) if configuration.REDIS_URL else None
        app.state.rate_limiter = rate_limiter or (
            RedisRateLimiter(
                client=redis_client,
                authenticated_per_minute=configuration.RATE_LIMIT_AUTHENTICATED_PER_MINUTE,
                ai_per_minute=configuration.RATE_LIMIT_AI_ENDPOINTS_PER_MINUTE,
                timeout_seconds=configuration.REDIS_SOCKET_TIMEOUT_SECONDS,
            )
            if redis_client is not None and configuration.REDIS_SOCKET_TIMEOUT_SECONDS is not None
            else UnavailableRateLimiter()
        )
        database = Database(configuration)
        app.state.database = database
        backlog_task = (
            asyncio.create_task(collect_backlogs(configuration, database, redis_client))
            if configuration.METRICS_ENABLED and redis_client is not None
            else None
        )
        background_probes: tuple[ReadinessProbe, ...] = ()
        if redis_client is not None:

            async def check_redis() -> bool:
                return await redis_ready(redis_client)

            assert configuration.REDIS_SOCKET_TIMEOUT_SECONDS is not None
            background_probes = (
                ReadinessProbe("redis", check_redis, configuration.REDIS_SOCKET_TIMEOUT_SECONDS),
            )
        app.state.readiness_probes = (
            ReadinessProbe(
                "postgresql", database.check_ready, configuration.DATABASE_READINESS_TIMEOUT_SECONDS
            ),
            *background_probes,
            *readiness_probes,
        )
        try:
            async with configured_integrations(app, configuration, database):
                try:
                    yield
                finally:
                    sender = getattr(app.state, "assistant_sender", None)
                    if sender is not None:
                        await sender.close()
                        del app.state.assistant_sender
        finally:
            if backlog_task is not None:
                backlog_task.cancel()
                await asyncio.gather(backlog_task, return_exceptions=True)
            try:
                try:
                    sender = getattr(app.state, "assistant_sender", None)
                    if sender is not None:
                        await sender.close()
                        del app.state.assistant_sender
                    await database.close()
                finally:
                    if redis_client is not None:
                        await redis_client.aclose()
            finally:
                await asyncio.to_thread(app.state.telemetry.close)
                del app.state.telemetry
                del app.state.database
                logger.info("service_stopped")

    app = FastAPI(title="Maroc Affiliate AI Marketing Assistant", lifespan=lifespan)
    app.state.settings = configuration
    app.state.readiness_probes = readiness_probes
    app.state.rate_limiter = rate_limiter or UnavailableRateLimiter()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(configuration.CORS_ALLOW_ORIGINS),
        allow_credentials=False,
        allow_methods=list(CORS_METHODS),
        allow_headers=list(CORS_HEADERS),
        expose_headers=list(CORS_EXPOSE_HEADERS),
        max_age=0,
    )
    app.add_middleware(
        SecurityMiddleware,
        max_body_bytes=configuration.MAX_REQUEST_BODY_BYTES,
        allowed_origins=configuration.CORS_ALLOW_ORIGINS,
    )
    app.add_middleware(TelemetryMiddleware)
    app.add_middleware(RequestContextMiddleware)
    register_error_handlers(app)
    app.include_router(router)
    if configuration.METRICS_ENABLED:
        app.add_route(
            "/internal/metrics", metrics_response, methods=["GET"], include_in_schema=False
        )
    return app
