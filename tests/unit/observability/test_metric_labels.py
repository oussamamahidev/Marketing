"""P21 finite label vocabularies, usage validation and optional central policy."""

from pathlib import Path
from typing import Any

import pytest
import yaml
from opentelemetry import trace
from prometheus_client import REGISTRY
from pydantic import ValidationError

from marketing_ai.core.config import ConfigurationError, Settings
from marketing_ai.core.telemetry import remote_parent
from marketing_ai.observability import metrics
from marketing_ai.observability.alerts import render_monitoring


def test_untrusted_http_inputs_and_invalid_usage_never_create_unbounded_labels() -> None:
    before = (
        REGISTRY.get_sample_value(
            "marketing_ai_http_requests_total", {"method": "OTHER", "status": "other"}
        )
        or 0
    )
    for number in range(3):
        metrics.record_http(f"untrusted-{number}", -1, 0)
        metrics.record_operation(f"meta.untrusted-{number}", "secret", 0)
    assert (
        REGISTRY.get_sample_value(
            "marketing_ai_http_requests_total", {"method": "OTHER", "status": "other"}
        )
        == before + 3
    )
    cost = REGISTRY.get_sample_value("marketing_ai_llm_cost_centimes_total")
    metrics.record_usage(-1, 0, 100)
    metrics.record_usage(True, 0, 100)
    assert REGISTRY.get_sample_value("marketing_ai_llm_cost_centimes_total") == cost
    for metric in (
        metrics.HTTP_REQUESTS,
        metrics.HTTP_DURATION,
        metrics.META_REQUESTS,
        metrics.META_DURATION,
        metrics.LLM_TOKENS,
        metrics.LLM_COST,
        metrics.AI_INVALID,
        metrics.POOL_USED,
        metrics.POOL_CAPACITY,
        metrics.TASK_RUNS,
        metrics.TASK_DURATION,
        metrics.QUEUE_BACKLOG,
    ):
        assert not set(metric._labelnames) & {
            "seller_id",
            "campaign_id",
            "request_id",
            "model",
            "url",
            "path",
            "error",
        }


def test_metric_backend_failure_cannot_escape(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(*args: object, **kwargs: object) -> object:
        raise RuntimeError("metric-sensitive-canary")

    monkeypatch.setattr(metrics.LLM_COST, "inc", broken)
    metrics.record_usage(1, 1, 1)


@pytest.mark.parametrize(
    "field",
    ["OTEL_EXPORTER_OTLP_TRACES_ENDPOINT", "SENTRY_DSN", "METRICS_ENABLED", "ALERTS_ENABLED"],
)
def test_enabled_capabilities_require_explicit_configuration(
    settings_values: dict[str, Any], field: str
) -> None:
    values: dict[str, object] = {
        "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT": "https://collector.test/v1/traces",
        "SENTRY_DSN": "https://synthetic@sentry.test/1",
        "METRICS_ENABLED": True,
        "ALERTS_ENABLED": True,
    }
    with pytest.raises(ValidationError, match="Missing observability configuration"):
        Settings(_env_file=None, **(settings_values | {field: values[field]}))


def alert_values() -> dict[str, object]:
    # Synthetic operating policy for renderer tests; never deployment defaults.
    return {
        "ALERTS_ENABLED": True,
        "ALERT_WINDOW_SECONDS": 60,
        "ALERT_FOR_SECONDS": 30,
        "ALERT_MIN_EVENTS": 2,
        "ALERT_PUBLISH_FAILURE_RATIO": "0.5",
        "ALERT_RECONCILIATION_BACKLOG": 3,
        "ALERT_META_RATE_LIMIT_EVENTS": 2,
        "ALERT_DB_SATURATION_RATIO": "0.5",
        "ALERT_WORKER_BACKLOG": 3,
        "ALERT_AI_FAILURE_RATIO": "0.5",
        "ALERT_LLM_COST_SPIKE_MAD": "1.23",
        "PROMETHEUS_SCRAPE_INTERVAL_SECONDS": 30,
        "PROMETHEUS_SCRAPE_TIMEOUT_SECONDS": 5,
        "PROMETHEUS_METRICS_TARGET": "metrics.test:443",
        "MONITORING_RUNBOOK_BASE_URL": "https://runbooks.test/alert-response",
    }


def test_monitoring_templates_resolve_only_from_central_settings(
    settings_values: dict[str, Any], settings: Settings
) -> None:
    templates = Path(__file__).resolve().parents[3] / "monitoring"
    with pytest.raises(ConfigurationError):
        render_monitoring(settings, templates)
    configured = Settings(_env_file=None, **(settings_values | alert_values()))
    rendered = render_monitoring(configured, templates)
    assert all("${" not in content for content in rendered.values())
    rules = yaml.safe_load(rendered["alerts.yml"])["groups"][0]["rules"]
    assert len(rules) == 9
    for rule in rules:
        assert rule["labels"]["owner"]
        assert rule["annotations"]["summary"]
        assert rule["annotations"]["runbook_url"].startswith(
            configured.MONITORING_RUNBOOK_BASE_URL or ""
        )
        assert rule["for"] == f"{configured.ALERT_FOR_SECONDS}s"
    cost = next(rule for rule in rules if rule["alert"] == "LlmCostSpike")
    assert cost["expr"].endswith(str(int((configured.ALERT_LLM_COST_SPIKE_MAD or 0) * 100)))
    assert "credentials_file" in rendered["prometheus.yml"]


@pytest.mark.parametrize("ratio", [-0.01, 0, 1, 1.01, float("nan"), float("inf")])
def test_sampling_boundaries(settings_values: dict[str, Any], ratio: float) -> None:
    values = settings_values | {"OTEL_TRACES_SAMPLE_RATE": ratio}
    if 0 <= ratio <= 1:
        assert Settings(_env_file=None, **values).OTEL_TRACES_SAMPLE_RATE == ratio
    else:
        with pytest.raises(ValidationError):
            Settings(_env_file=None, **values)


@pytest.mark.parametrize(
    "value",
    [
        None,
        {},
        "",
        "trace-sensitive-canary",
        "00-" + "0" * 32 + "-" + "1" * 16 + "-01",
        "00-" + "1" * 32 + "-" + "0" * 16 + "-01",
        "01-" + "1" * 32 + "-" + "2" * 16 + "-01",
    ],
)
def test_invalid_remote_context_is_ignored_without_exporting_untrusted_values(
    value: object,
) -> None:
    assert not trace.get_current_span(remote_parent(value)).get_span_context().is_valid
