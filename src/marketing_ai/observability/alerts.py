"""Render deployable monitoring policy only from validated centralized settings.

Offline tooling owns neither financial policy nor runtime telemetry. Called by
scripts/render_monitoring.py; unit tests verify missing configuration and rules.
"""

from pathlib import Path
from string import Template

import yaml

from marketing_ai.core.config import ConfigurationError, Settings


def render_monitoring(settings: Settings, templates: Path) -> dict[str, str]:
    if not settings.ALERTS_ENABLED:
        raise ConfigurationError("ALERTS_ENABLED: explicit complete alert policy is required")
    values = {
        name: str(value)
        for name, value in settings.model_dump().items()
        if name.startswith(("ALERT_", "PROMETHEUS_", "MONITORING_")) and value is not None
    }
    assert settings.ALERT_LLM_COST_SPIKE_MAD is not None
    values["ALERT_LLM_COST_SPIKE_CENTIMES"] = str(
        settings.money_centimes("ALERT_LLM_COST_SPIKE_MAD")
    )
    values["MONITORING_RUNBOOK_BASE_URL"] = (settings.MONITORING_RUNBOOK_BASE_URL or "").rstrip("/")
    rendered: dict[str, str] = {}
    for filename in ("alerts.yml", "prometheus.yml"):
        try:
            content = Template((templates / filename).read_text()).substitute(values)
            if not isinstance(yaml.safe_load(content), dict):
                raise ValueError
        except KeyError, ValueError, yaml.YAMLError:
            raise ConfigurationError(
                "Invalid monitoring template or missing central policy"
            ) from None
        rendered[filename] = content
    return rendered
