"""Real SDK transport boundaries and worker headers using synthetic local data."""

import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from celery import Celery
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from sentry_sdk import Client
from sentry_sdk.envelope import Envelope
from sentry_sdk.transport import Transport

from marketing_ai.core.config import Settings
from marketing_ai.core.telemetry import configure_telemetry, operation, scrub_event
from marketing_ai.observability import celery as celery_observability
from marketing_ai.workers.celery_app import create_celery_app
from tests.integration.observability.test_trace_propagation import runtime


def test_real_otlp_batch_export_contains_only_controlled_fields(settings: Settings) -> None:
    bodies: list[bytes] = []

    class Collector(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            bodies.append(self.rfile.read(int(self.headers["Content-Length"])))
            self.send_response(200)
            self.end_headers()

        def log_message(self, format: str, *args: object) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Collector)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    configured = settings.model_copy(
        update={
            "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT": f"http://127.0.0.1:{server.server_port}/v1/traces",
            "OTEL_TRACES_SAMPLE_RATE": 1.0,
            "TELEMETRY_MAX_QUEUE_SIZE": 4,
            "TELEMETRY_MAX_EXPORT_BATCH_SIZE": 2,
            "TELEMETRY_SCHEDULE_DELAY_SECONDS": 1,
            "TELEMETRY_EXPORT_TIMEOUT_SECONDS": 1,
        }
    )
    telemetry = configure_telemetry(configured)
    try:
        with telemetry.activate(), operation("llm.generate"):
            from opentelemetry import trace

            span = trace.get_current_span()
            span.set_attribute("prompt", "otlp-private-canary")
            span.add_event("otlp-private-canary", {"token": "otlp-private-canary"})
        assert telemetry.provider is not None
        assert telemetry.provider.force_flush(timeout_millis=2000)
        assert bodies and all(b"otlp-private-canary" not in body for body in bodies)
        message = ExportTraceServiceRequest.FromString(bodies[0])
        exported = message.resource_spans[0].scope_spans[0].spans[0]
        assert exported.name == "llm.generate"
        assert not exported.events and not exported.links
    finally:
        telemetry.close()
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_real_sentry_sdk_scrubs_scope_exception_and_extra_before_transport() -> None:
    envelopes: list[Envelope] = []

    class Capture(Transport):
        def capture_envelope(self, envelope: Envelope) -> None:
            envelopes.append(envelope)

    client = Client(
        dsn="https://synthetic@sentry.test/1",
        transport=Capture(),
        default_integrations=False,
        auto_enabling_integrations=False,
        before_send=scrub_event,
        send_default_pii=False,
        send_client_reports=False,
        auto_session_tracking=False,
        enable_backpressure_handling=False,
        include_local_variables=False,
    )
    try:
        event: Any = {
            "message": "sentry-envelope-private-canary",
            "user": {"email": "sentry-envelope-private-canary"},
            "exception": {
                "values": [{"type": "RuntimeError", "value": "sentry-envelope-private-canary"}]
            },
            "extra": {"token": "sentry-envelope-private-canary"},
            "tags": {"error_code": "INTERNAL_ERROR", "operation": "http.request"},
        }
        assert client.capture_event(event)
        assert len(envelopes) == 1
        assert b"sentry-envelope-private-canary" not in envelopes[0].serialize()
        clean = envelopes[0].items[0].payload.json
        assert clean and clean["event_id"] and clean["message"] == "marketing_ai.operation.failed"
    finally:
        client.close()


def test_worker_continues_parent_trace_and_publisher_injects_only_traceparent(
    worker_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    exporter = InMemorySpanExporter()
    telemetry = runtime(exporter)
    monkeypatch.setattr(
        celery_observability, "configure_telemetry", lambda *args, **kwargs: telemetry
    )
    messages: list[dict[str, Any]] = []

    def send(self: Celery, name: str, *args: Any, **kwargs: Any) -> None:
        messages.append(kwargs)

    monkeypatch.setattr(Celery, "send_task", send)
    app = create_celery_app(worker_settings)
    parent = "3" * 32
    app.tasks["marketing_ai.start_performance_sync"].apply(
        task_id=str(uuid4()),
        headers={
            "traceparent": f"00-{parent}-{'4' * 16}-01",
            "correlation_id": str(uuid4()),
            "baggage": "worker-private-canary",
        },
        throw=True,
    )
    spans = exporter.get_finished_spans()
    assert spans and spans[0].name == "worker.task" and spans[0].context
    assert spans[0].context.trace_id == int(parent, 16)
    assert messages and messages[0]["headers"]["traceparent"].split("-")[1] == parent
    assert "baggage" not in messages[0]["headers"]
    assert "worker-private-canary" not in json.dumps(messages)
    telemetry.close()


def test_multiprocess_metrics_include_worker_process_observations(tmp_path: Path) -> None:
    env = dict(os.environ, PROMETHEUS_MULTIPROC_DIR=str(tmp_path))
    for _ in range(2):
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "from marketing_ai.observability.metrics import record_usage; record_usage(1, 1, 1)",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert result.returncode == 0, result.stderr
    read = subprocess.run(
        [
            sys.executable,
            "-c",
            "from prometheus_client import CollectorRegistry; from prometheus_client.multiprocess import MultiProcessCollector; r=CollectorRegistry(); MultiProcessCollector(r); print(r.get_sample_value('marketing_ai_llm_cost_centimes_total'))",
        ],
        env=env,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert read.returncode == 0, read.stderr
    assert float(read.stdout) == 2
