"""Bounded operational measurements shared by HTTP, adapters and workers.

Owns label vocabulary and safe recording, never permissions or spending limits.
Uses Prometheus and stdlib; tested by unit/observability/test_metric_labels.py.
"""

import logging
from collections.abc import Callable
from typing import Literal

from prometheus_client import Counter, Gauge, Histogram

Outcome = Literal["success", "failure", "timeout", "rate_limited", "invalid_response", "cancelled"]
OUTCOMES = frozenset(
    {"success", "failure", "timeout", "rate_limited", "invalid_response", "cancelled"}
)
OPERATIONS = frozenset(
    {
        "http.request",
        "application.propose",
        "application.analyze",
        "application.assistant",
        "application.publish.prepare",
        "application.publish.claim",
        "application.publish.dispatch",
        "graph.proposal",
        "graph.analysis",
        "llm.generate",
        "meta.accounts",
        "meta.insights",
        "meta.reconcile",
        "meta.pause",
        "meta.resume",
        "meta.publish",
        "database.query",
        "worker.task",
    }
)
META_OPERATIONS = frozenset(name for name in OPERATIONS if name.startswith("meta."))
TASKS = frozenset(
    {
        "marketing_ai.start_performance_sync",
        "marketing_ai.dispatch_performance_sync",
        "marketing_ai.sync_campaign_performance",
        "marketing_ai.purge_assistant_history",
    }
)
logger = logging.getLogger(__name__)

HTTP_REQUESTS = Counter(
    "marketing_ai_http_requests_total", "HTTP completions", ["method", "status"]
)
HTTP_DURATION = Histogram(
    "marketing_ai_http_duration_seconds", "HTTP including stream lifetime", ["method"]
)
META_REQUESTS = Counter(
    "marketing_ai_meta_requests_total", "Meta gateway outcomes", ["operation", "outcome"]
)
META_DURATION = Histogram(
    "marketing_ai_meta_duration_seconds", "Meta gateway latency", ["operation"]
)
LLM_TOKENS = Counter("marketing_ai_llm_tokens_total", "Validated provider usage", ["direction"])
LLM_COST = Counter(
    "marketing_ai_llm_cost_centimes_total", "Reported estimated LLM cost in MAD centimes"
)
PROVIDER_REQUESTS = Counter(
    "marketing_ai_provider_requests_total",
    "LLM transport outcomes without graph double counting",
    ["outcome"],
)
PROVIDER_DURATION = Histogram("marketing_ai_provider_duration_seconds", "LLM transport latency")
AI_INVALID = Counter(
    "marketing_ai_ai_structured_output_failures_total", "Invalid structured attempts", ["workflow"]
)
POOL_USED = Gauge(
    "marketing_ai_db_pool_checked_out",
    "Checked out connections",
    ["component"],
    multiprocess_mode="livesum",
)
POOL_CAPACITY = Gauge(
    "marketing_ai_db_pool_capacity",
    "Configured pool plus overflow",
    ["component"],
    multiprocess_mode="livesum",
)
TASK_RUNS = Counter("marketing_ai_celery_tasks_total", "Task attempt outcomes", ["task", "outcome"])
TASK_DURATION = Histogram(
    "marketing_ai_celery_task_duration_seconds", "Task attempt duration", ["task"]
)
QUEUE_BACKLOG = Gauge(
    "marketing_ai_celery_queue_ready",
    "Ready messages across Redis priority lists",
    ["queue"],
    multiprocess_mode="livemax",
)
RECONCILIATION_BACKLOG = Gauge(
    "marketing_ai_reconciliation_backlog",
    "Stale executing or reconciliation-required SQL rows",
    multiprocess_mode="livemax",
)
SNAPSHOT_AVAILABLE = Gauge(
    "marketing_ai_operational_snapshot_available",
    "Last backlog observation succeeded",
    multiprocess_mode="livemax",
)
TELEMETRY_FAILURES = Counter(
    "marketing_ai_telemetry_failures_total", "Dropped operational evidence", ["component"]
)


def safe_record(callback: Callable[[], object]) -> None:
    try:
        callback()
    except Exception:
        # Never log the collector exception, whose text may contain credentials.
        logger.warning("telemetry_failed")


def record_operation(name: str, outcome: str, duration: float) -> None:
    if name in META_OPERATIONS and outcome in OUTCOMES:
        safe_record(lambda: META_REQUESTS.labels(name.removeprefix("meta."), outcome).inc())
        safe_record(lambda: META_DURATION.labels(name.removeprefix("meta.")).observe(duration))
    if name == "llm.generate" and outcome in OUTCOMES:
        safe_record(lambda: PROVIDER_REQUESTS.labels(outcome).inc())
        safe_record(lambda: PROVIDER_DURATION.observe(duration))


def record_http(method: str, status: int, duration: float, *, cancelled: bool = False) -> None:
    verb = (
        method
        if method in {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}
        else "OTHER"
    )
    result = (
        "cancelled" if cancelled else (f"{status // 100}xx" if 100 <= status < 600 else "other")
    )
    safe_record(lambda: HTTP_REQUESTS.labels(verb, result).inc())
    safe_record(lambda: HTTP_DURATION.labels(verb).observe(duration))


def record_usage(input_tokens: int, output_tokens: int, cost_centimes: int) -> None:
    if any(
        type(value) is not int or value < 0
        for value in (input_tokens, output_tokens, cost_centimes)
    ):
        return
    safe_record(lambda: LLM_TOKENS.labels("input").inc(input_tokens))
    safe_record(lambda: LLM_TOKENS.labels("output").inc(output_tokens))
    safe_record(lambda: LLM_COST.inc(cost_centimes))
