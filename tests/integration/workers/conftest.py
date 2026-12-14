"""Synthetic bounded worker settings; never production defaults or developer secrets."""

from typing import Any

import pytest

from marketing_ai.core.config import Settings


@pytest.fixture
def worker_values(settings_values: dict[str, Any]) -> dict[str, Any]:
    return settings_values | {
        "REDIS_URL": "redis://127.0.0.1:1/0",
        "REDIS_SOCKET_TIMEOUT_SECONDS": "1",
        "REDIS_LOCK_TTL_SECONDS": "63",
        "CELERY_WORKER_CONCURRENCY": "1",
        "CELERY_TASK_SOFT_TIME_LIMIT_SECONDS": "1",
        "CELERY_TASK_TIME_LIMIT_SECONDS": "2",
        "CELERY_VISIBILITY_TIMEOUT_SECONDS": "61",
        "PERFORMANCE_SYNC_BATCH_SIZE": "2",
        "META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE": "10",
    }


@pytest.fixture
def worker_settings(worker_values: dict[str, Any]) -> Settings:
    return Settings(_env_file=None, **worker_values)
