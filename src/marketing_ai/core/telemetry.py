"""Explicit private tracing and scrubbed error export for runtime composition.

Owns evidence only, never retries/authorization. No automatic payload, SQL or
exception instrumentation. Called by main, adapters and workers; tested by
integration/observability/test_trace_propagation.py and security regressions.
"""

import asyncio
import logging
import re
from collections.abc import Callable, Coroutine, Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from functools import wraps
from time import perf_counter
from typing import Any, Literal, Protocol
from uuid import UUID

import requests
from opentelemetry import context, trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SpanExporter, SpanExportResult
from opentelemetry.sdk.trace.sampling import TraceIdRatioBased
from opentelemetry.trace import (
    NonRecordingSpan,
    Span,
    SpanContext,
    Status,
    StatusCode,
    TraceFlags,
    TraceState,
)
from sentry_sdk import Client
from sentry_sdk.types import Event, Hint

from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.core.logging import (
    correlation_id_context,
    operation_context,
    request_id_context,
    span_id_context,
    trace_id_context,
)
from marketing_ai.observability.metrics import (
    OPERATIONS,
    OUTCOMES,
    TELEMETRY_FAILURES,
    record_operation,
    safe_record,
)

logger = logging.getLogger(__name__)
runtime_context: ContextVar["Telemetry | None"] = ContextVar("telemetry", default=None)


class ErrorTracker(Protocol):
    def capture(self, code: ErrorCode, operation: str) -> None: ...
    def close(self) -> None: ...


def canonical_uuid(value: object) -> str | None:
    if not isinstance(value, str) or len(value) != len(str(UUID(int=0))):
        return None
    try:
        normalized = str(UUID(value))
        return normalized if normalized == value.lower() else None
    except ValueError:
        return None


def scrub_event(event: Event, hint: Hint) -> Event:
    """Rebuild, rather than blacklist, provider events; hint is never inspected."""
    tags = event.get("tags")
    tags = tags if isinstance(tags, dict) else {}
    code = tags.get("error_code")
    code = (
        code
        if isinstance(code, str) and code in {item.value for item in ErrorCode}
        else "INTERNAL_ERROR"
    )
    operation = tags.get("operation")
    operation = (
        operation if isinstance(operation, str) and operation in OPERATIONS else "http.request"
    )
    clean_tags = {"error_code": code, "operation": operation}
    for name in ("request_id", "correlation_id"):
        value = canonical_uuid(tags.get(name))
        if value:
            clean_tags[name] = value
    for name, length in (("trace_id", 32), ("span_id", 16)):
        value = tags.get(name)
        if isinstance(value, str) and re.fullmatch(r"[0-9a-f]{%d}" % length, value):
            clean_tags[name] = value
    clean: Event = {
        "level": "error",
        "message": "marketing_ai.operation.failed",
        "tags": clean_tags,
        "fingerprint": ["marketing_ai", operation, code],
    }
    event_id = event.get("event_id")
    if isinstance(event_id, str) and re.fullmatch(r"[0-9a-f]{32}", event_id):
        clean["event_id"] = event_id
    return clean


class SentryErrorTracker:
    def __init__(self, settings: Settings) -> None:
        assert settings.SENTRY_DSN is not None and settings.SENTRY_SAMPLE_RATE is not None
        assert settings.TELEMETRY_EXPORT_TIMEOUT_SECONDS is not None
        assert settings.TELEMETRY_MAX_QUEUE_SIZE is not None
        self.client = Client(
            dsn=settings.SENTRY_DSN.get_secret_value(),
            sample_rate=settings.SENTRY_SAMPLE_RATE,
            default_integrations=False,
            auto_enabling_integrations=False,
            send_default_pii=False,
            include_local_variables=False,
            include_source_context=False,
            attach_stacktrace=False,
            max_request_body_size="never",
            max_breadcrumbs=0,
            before_send=scrub_event,
            before_breadcrumb=lambda breadcrumb, hint: None,
            auto_session_tracking=False,
            send_client_reports=False,
            enable_backpressure_handling=False,
            enable_logs=False,
            enable_metrics=False,
            transport_queue_size=settings.TELEMETRY_MAX_QUEUE_SIZE,
            shutdown_timeout=settings.TELEMETRY_EXPORT_TIMEOUT_SECONDS,
        )

    def capture(self, code: ErrorCode, operation: str) -> None:
        self.client.capture_event(
            scrub_event(
                {
                    "tags": {
                        "error_code": code.value,
                        "operation": operation,
                        "request_id": request_id_context.get() or "",
                        "correlation_id": correlation_id_context.get() or "",
                        "trace_id": trace_id_context.get() or "",
                        "span_id": span_id_context.get() or "",
                    }
                },
                {},
            )
        )

    def close(self) -> None:
        self.client.close()


def safe_attributes(attributes: Mapping[str, Any] | None) -> dict[str, str]:
    clean: dict[str, str] = {}
    for name in ("request_id", "correlation_id"):
        value = canonical_uuid((attributes or {}).get(name))
        if value:
            clean[name] = value
    outcome = (attributes or {}).get("outcome")
    if isinstance(outcome, str) and outcome in OUTCOMES:
        clean["outcome"] = outcome
    return clean


def clean_span_context(value: SpanContext | None) -> SpanContext | None:
    if value is None:
        return None
    return SpanContext(
        value.trace_id, value.span_id, value.is_remote, value.trace_flags, TraceState()
    )


class SafeSpanExporter(SpanExporter):
    """Privacy boundary also removes unexpected SDK events, links and resources."""

    def __init__(self, exporter: SpanExporter) -> None:
        self.exporter = exporter

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        try:
            clean = [
                ReadableSpan(
                    name=span.name if span.name in OPERATIONS else "http.request",
                    context=clean_span_context(span.context),
                    parent=clean_span_context(span.parent),
                    resource=Resource({"service.name": "marketing_ai"}),
                    attributes=safe_attributes(span.attributes),
                    events=(),
                    links=(),
                    kind=span.kind,
                    status=Status(span.status.status_code),
                    start_time=span.start_time,
                    end_time=span.end_time,
                )
                for span in spans
            ]
            result = self.exporter.export(clean)
            if result is not SpanExportResult.SUCCESS:
                safe_record(lambda: TELEMETRY_FAILURES.labels("traces").inc())
            return result
        except Exception:
            safe_record(lambda: TELEMETRY_FAILURES.labels("traces").inc())
            logger.warning("telemetry_failed")
            return SpanExportResult.FAILURE

    def shutdown(self) -> None:
        try:
            self.exporter.shutdown()
        except Exception:
            logger.warning("telemetry_failed")


def remote_parent(value: object) -> context.Context:
    """Accept only W3C v00 traceparent; never baggage or vendor tracestate."""
    empty = context.Context()
    if not isinstance(value, str) or not re.fullmatch(
        r"00-[0-9a-f]{32}-[0-9a-f]{16}-[0-9a-f]{2}", value
    ):
        return empty
    _, tid, sid, flags = value.split("-")
    if int(tid, 16) == 0 or int(sid, 16) == 0:
        return empty
    parent = SpanContext(
        int(tid, 16), int(sid, 16), True, TraceFlags(int(flags, 16) & 1), TraceState()
    )
    return trace.set_span_in_context(NonRecordingSpan(parent), empty)


def trace_headers() -> dict[str, str]:
    try:
        current = trace.get_current_span().get_span_context()
        if not current.is_valid:
            return {}
        return {
            "traceparent": f"00-{current.trace_id:032x}-{current.span_id:016x}-{int(current.trace_flags) & 1:02x}"
        }
    except Exception:
        return {}


def outbound_headers() -> dict[str, str]:
    headers = trace_headers()
    correlation = canonical_uuid(correlation_id_context.get())
    if correlation:
        headers["X-Correlation-ID"] = correlation
    return headers


class Telemetry:
    def __init__(
        self,
        provider: TracerProvider | None = None,
        errors: ErrorTracker | None = None,
        *,
        component: Literal["api", "worker"] = "api",
    ) -> None:
        self.provider, self.errors, self.component = provider, errors, component

    @contextmanager
    def activate(self) -> Iterator[None]:
        token = runtime_context.set(self)
        try:
            yield
        finally:
            runtime_context.reset(token)

    def start_span(self, name: str, parent: context.Context | None = None) -> Span:
        if self.provider is None:
            return NonRecordingSpan(trace.INVALID_SPAN_CONTEXT)
        return self.provider.get_tracer("marketing_ai").start_span(
            name if name in OPERATIONS else "http.request",
            context=parent,
            attributes=safe_attributes(
                {
                    "request_id": request_id_context.get(),
                    "correlation_id": correlation_id_context.get(),
                }
            ),
        )

    def capture(self, code: ErrorCode, name: str) -> None:
        if self.errors:
            try:
                self.errors.capture(code, name)
            except Exception:
                safe_record(lambda: TELEMETRY_FAILURES.labels("errors").inc())
                logger.warning("telemetry_failed")

    def close(self) -> None:
        for callback in (
            self.provider.shutdown if self.provider else None,
            self.errors.close if self.errors else None,
        ):
            if callback:
                try:
                    callback()
                except Exception:
                    logger.warning("telemetry_failed")


def configure_telemetry(
    settings: Settings, *, component: Literal["api", "worker"] = "api"
) -> Telemetry:
    provider, errors = None, None
    try:
        if settings.OTEL_EXPORTER_OTLP_TRACES_ENDPOINT:
            from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

            assert settings.OTEL_TRACES_SAMPLE_RATE is not None
            assert settings.TELEMETRY_MAX_QUEUE_SIZE is not None
            assert settings.TELEMETRY_MAX_EXPORT_BATCH_SIZE is not None
            assert settings.TELEMETRY_SCHEDULE_DELAY_SECONDS is not None
            assert settings.TELEMETRY_EXPORT_TIMEOUT_SECONDS is not None
            provider = TracerProvider(
                resource=Resource({"service.name": "marketing_ai"}),
                sampler=TraceIdRatioBased(settings.OTEL_TRACES_SAMPLE_RATE),
                shutdown_on_exit=False,
            )
            session = requests.Session()
            session.trust_env = False
            provider.add_span_processor(
                BatchSpanProcessor(
                    SafeSpanExporter(
                        OTLPSpanExporter(
                            endpoint=settings.OTEL_EXPORTER_OTLP_TRACES_ENDPOINT,
                            headers={},
                            session=session,
                            timeout=settings.TELEMETRY_EXPORT_TIMEOUT_SECONDS,
                        )
                    ),
                    max_queue_size=settings.TELEMETRY_MAX_QUEUE_SIZE,
                    max_export_batch_size=settings.TELEMETRY_MAX_EXPORT_BATCH_SIZE,
                    schedule_delay_millis=settings.TELEMETRY_SCHEDULE_DELAY_SECONDS * 1000,
                    export_timeout_millis=settings.TELEMETRY_EXPORT_TIMEOUT_SECONDS * 1000,
                )
            )
    except Exception:
        logger.warning("telemetry_failed")
    try:
        if settings.SENTRY_DSN:
            errors = SentryErrorTracker(settings)
    except Exception:
        logger.warning("telemetry_failed")
    return Telemetry(provider, errors, component=component)


def failure_outcome(error: BaseException) -> str:
    if isinstance(error, asyncio.CancelledError):
        return "cancelled"
    if (
        isinstance(error, TimeoutError)
        or isinstance(error, ApplicationError)
        and error.code is ErrorCode.UPSTREAM_TIMEOUT
    ):
        return "timeout"
    if isinstance(error, ApplicationError):
        return {
            ErrorCode.RATE_LIMITED: "rate_limited",
            ErrorCode.UPSTREAM_INVALID_RESPONSE: "invalid_response",
        }.get(error.code, "failure")
    # The provider's enum is a controlled value; arbitrary error text is ignored.
    failure = getattr(error, "failure", None)
    return failure if isinstance(failure, str) and failure in OUTCOMES else "failure"


@dataclass
class Observation:
    outcome: str = "success"


@contextmanager
def operation(name: str, *, parent: context.Context | None = None) -> Iterator[Observation]:
    runtime = runtime_context.get()
    span: Span = NonRecordingSpan(trace.INVALID_SPAN_CONTEXT)
    try:
        if runtime:
            span = runtime.start_span(name, parent)
    except Exception:
        logger.warning("telemetry_failed")
    started, observed = perf_counter(), Observation()
    info = span.get_span_context()
    trace_token = trace_id_context.set(f"{info.trace_id:032x}" if info.is_valid else None)
    span_token = span_id_context.set(f"{info.span_id:016x}" if info.is_valid else None)
    operation_token = operation_context.set(name if name in OPERATIONS else None)
    try:
        with trace.use_span(
            span, end_on_exit=False, record_exception=False, set_status_on_exception=False
        ):
            yield observed
    except BaseException as error:
        observed.outcome = failure_outcome(error)
        # HTTP captures terminal unexpected failures; dependency spans only record outcome.
        if runtime and name == "http.request" and observed.outcome != "cancelled":
            runtime.capture(
                error.code if isinstance(error, ApplicationError) else ErrorCode.INTERNAL_ERROR,
                name,
            )
        raise
    finally:
        outcome = observed.outcome
        record_operation(name, outcome, perf_counter() - started)
        try:
            span.set_attribute("outcome", outcome)
            span.set_status(
                Status(
                    StatusCode.ERROR
                    if outcome not in {"success", "cancelled"}
                    else StatusCode.UNSET
                )
            )
            logger.info("operation_complete")
            span.end()
        except Exception:
            logger.warning("telemetry_failed")
        finally:
            trace_id_context.reset(trace_token)
            span_id_context.reset(span_token)
            operation_context.reset(operation_token)


def traced[**P, R](
    name: str,
) -> Callable[[Callable[P, Coroutine[Any, Any, R]]], Callable[P, Coroutine[Any, Any, R]]]:
    def decorate(
        function: Callable[P, Coroutine[Any, Any, R]],
    ) -> Callable[P, Coroutine[Any, Any, R]]:
        @wraps(function)
        async def call(*args: P.args, **kwargs: P.kwargs) -> R:
            with operation(name) as observation:
                result = await function(*args, **kwargs)
                if name in {"graph.proposal", "graph.analysis"}:
                    code = (
                        result.get("error_code")
                        if isinstance(result, dict)
                        else getattr(result, "error_code", None)
                    )
                    if code is not None:
                        observation.outcome = "failure"
                if name == "application.publish.dispatch":
                    status = getattr(result, "status", None)
                    if isinstance(status, str) and status in {"FAILED", "RECONCILIATION_REQUIRED"}:
                        observation.outcome = "failure"
                return result

        return call

    return decorate
