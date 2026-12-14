"""Safe task spans, attempt metrics and W3C propagation without task payloads.

Composed by celery_app; no import-time connections or process-global SDK setup.
Each prefork child initializes its own exporter. Worker tests exercise retries.
"""

import logging
import os
from collections.abc import Callable
from time import perf_counter
from typing import Any, cast
from uuid import uuid4

from celery import Celery, Task
from celery.exceptions import Retry
from celery.signals import worker_process_shutdown

from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ErrorCode
from marketing_ai.core.logging import correlation_id_context, request_id_context
from marketing_ai.core.telemetry import (
    Telemetry,
    canonical_uuid,
    configure_telemetry,
    operation,
    remote_parent,
    trace_headers,
)
from marketing_ai.observability.metrics import TASK_DURATION, TASK_RUNS, TASKS, safe_record


def instrument_celery(app: Celery, settings: Settings) -> None:
    runtime: Telemetry | None = None
    process: int | None = None

    def get_runtime() -> Telemetry:
        nonlocal runtime, process
        if runtime is None or process != os.getpid():
            try:
                runtime = configure_telemetry(settings, component="worker")
            except Exception:
                logging.getLogger(__name__).warning("telemetry_failed")
                runtime = Telemetry(component="worker")
            process = os.getpid()
        return runtime

    class ObservedTask(Task):  # type: ignore[misc] # Celery does not ship Task typing.
        abstract = True

        def __call__(self, *args: Any, **kwargs: Any) -> Any:
            name = self.name if self.name in TASKS else "other"
            headers = self.request.headers or {}
            request_id = canonical_uuid(self.request.id) or str(uuid4())
            req = request_id_context.set(request_id)
            corr = correlation_id_context.set(
                canonical_uuid(headers.get("correlation_id")) or request_id
            )
            started, outcome = perf_counter(), "failure"
            telemetry = get_runtime()
            try:
                with (
                    telemetry.activate(),
                    operation("worker.task", parent=remote_parent(headers.get("traceparent"))),
                ):
                    try:
                        result = super().__call__(*args, **kwargs)
                        outcome = "success"
                        return result
                    except Retry:
                        outcome = "retry"
                        raise
                    except Exception:
                        telemetry.capture(ErrorCode.INTERNAL_ERROR, "worker.task")
                        raise
            finally:
                safe_record(lambda: TASK_RUNS.labels(name, outcome).inc())
                safe_record(lambda: TASK_DURATION.labels(name).observe(perf_counter() - started))
                request_id_context.reset(req)
                correlation_id_context.reset(corr)

    app.Task = ObservedTask
    original = app.send_task

    def send(name: str, *args: Any, **kwargs: Any) -> Any:
        if name in TASKS:
            headers = dict(kwargs.get("headers") or {})
            headers.update(trace_headers())
            kwargs["headers"] = headers
        return original(name, *args, **kwargs)

    app.send_task = send

    def close(**kwargs: Any) -> None:
        if runtime is not None and process == os.getpid():
            runtime.close()
        if os.environ.get("PROMETHEUS_MULTIPROC_DIR"):
            from prometheus_client.multiprocess import mark_process_dead

            safe_record(lambda: cast(Callable[[int], None], mark_process_dead)(os.getpid()))

    app._marketing_ai_telemetry_shutdown = close
    worker_process_shutdown.connect(close)
