"""The local diagnostic must register on the worker's already finalized app."""

import runpy
from pathlib import Path

import pytest

from marketing_ai.core.config import Settings
from marketing_ai.workers import celery_app


def test_local_probe_registers_on_existing_worker(
    worker_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(celery_app, "load_settings", lambda: worker_settings)
    worker = celery_app.create_celery_app(worker_settings)
    worker.finalize()
    name = "marketing_ai.local_worker_probe"
    worker.tasks.pop(name, None)
    path = Path(__file__).resolve().parents[3] / "scripts/docker/worker_probe.py"
    runpy.run_path(str(path))
    assert name in worker.tasks
    assert worker.tasks[name].app is worker
