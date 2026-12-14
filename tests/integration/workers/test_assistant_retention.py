"""Celery maintenance schedule and bounded, credential-free retention continuation."""

from datetime import datetime
from typing import Any

import pytest

from marketing_ai.core.config import Settings
from marketing_ai.workers import assistant_retention
from marketing_ai.workers.celery_app import create_celery_app


def test_retention_schedule_and_bounded_followup(
    worker_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = create_celery_app(worker_settings)
    schedule = app.conf.beat_schedule["assistant-history-retention"]
    assert schedule["task"] == "marketing_ai.purge_assistant_history"
    assert schedule["schedule"] == worker_settings.PERFORMANCE_SYNC_INTERVAL_MINUTES * 60
    calls: list[tuple[str, dict[str, Any]]] = []

    async def purge(settings: Settings, now: datetime) -> int:
        assert settings is worker_settings and now.tzinfo is not None
        return settings.MAX_PAGE_SIZE

    def send(name: str, **kwargs: Any) -> None:
        calls.append((name, kwargs))

    monkeypatch.setattr(assistant_retention, "purge_expired", purge)
    monkeypatch.setattr(app, "send_task", send)
    app.tasks["marketing_ai.purge_assistant_history"].apply(throw=True)
    assert calls == [("marketing_ai.purge_assistant_history", {})]
