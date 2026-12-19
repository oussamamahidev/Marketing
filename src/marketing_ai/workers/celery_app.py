"""Lazy Celery composition; JSON ID messages and ephemeral Redis broker only.

Owns safe acknowledgement/limits/schedules; no import-time settings or sockets.
CLI requests module:app explicitly. Application owns business work, PostgreSQL
owns results. Tested by integration/workers/test_celery_config.
"""

import os
import ssl
from typing import Any
from urllib.parse import urlsplit

from celery import Celery
from celery.signals import setup_logging

from marketing_ai.core.config import ConfigurationError, Settings, load_settings
from marketing_ai.core.logging import configure_logging
from marketing_ai.infrastructure.redis.client import redis_url
from marketing_ai.infrastructure.redis.locks import buffered_request_capacity
from marketing_ai.observability.celery import instrument_celery
from marketing_ai.workers.assistant_retention import register_retention_task
from marketing_ai.workers.campaign_sync import register_sync_tasks
from marketing_ai.workers.stale_publications import register_scanner


def create_celery_app(settings: Settings | None = None) -> Celery:
    overrides = [
        name
        for name in (
            "CELERY_BROKER_URL",
            "CELERY_BROKER_READ_URL",
            "CELERY_BROKER_WRITE_URL",
            "CELERY_RESULT_BACKEND",
        )
        if os.environ.get(name)
    ]
    if overrides:
        raise ConfigurationError(
            "Unsupported Celery configuration overrides: " + ", ".join(overrides)
        )
    configuration = settings if settings is not None else load_settings()
    required = (
        "REDIS_SOCKET_TIMEOUT_SECONDS",
        "REDIS_LOCK_TTL_SECONDS",
        "CELERY_WORKER_CONCURRENCY",
        "CELERY_TASK_SOFT_TIME_LIMIT_SECONDS",
        "CELERY_TASK_TIME_LIMIT_SECONDS",
        "CELERY_VISIBILITY_TIMEOUT_SECONDS",
        "PERFORMANCE_SYNC_BATCH_SIZE",
        "META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE",
    )
    missing = [name for name in required if getattr(configuration, name) is None]
    if missing:
        raise ConfigurationError("Missing worker configuration: " + ", ".join(missing))
    assert configuration.META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE is not None
    if (
        buffered_request_capacity(
            configuration.META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE,
            configuration.META_API_RATE_LIMIT_BUFFER_PCT,
        )
        <= 0
    ):
        raise ConfigurationError("Buffered Meta read rate must permit at least one request")
    assert configuration.CELERY_VISIBILITY_TIMEOUT_SECONDS is not None
    # Redis must not redeliver an ETA retry before its largest possible countdown.
    if configuration.CELERY_VISIBILITY_TIMEOUT_SECONDS <= max(
        60, configuration.META_WRITE_TIMEOUT_SECONDS
    ):
        raise ConfigurationError(
            "Celery visibility timeout must exceed the maximum sync retry countdown"
        )
    broker = redis_url(configuration)
    app = Celery("marketing_ai", broker=broker, backend=None)
    app.conf.update(
        accept_content=["json"],
        task_serializer="json",
        result_serializer="json",
        result_accept_content=["json"],
        task_ignore_result=True,
        task_store_errors_even_if_ignored=False,
        task_remote_tracebacks=False,
        task_acks_late=True,
        task_reject_on_worker_lost=True,
        task_acks_on_failure_or_timeout=True,
        worker_prefetch_multiplier=1,
        worker_concurrency=configuration.CELERY_WORKER_CONCURRENCY,
        worker_pool="prefork",
        task_soft_time_limit=configuration.CELERY_TASK_SOFT_TIME_LIMIT_SECONDS,
        task_time_limit=configuration.CELERY_TASK_TIME_LIMIT_SECONDS,
        broker_use_ssl={"ssl_cert_reqs": ssl.CERT_REQUIRED, "ssl_check_hostname": True}
        if urlsplit(broker).scheme == "rediss"
        else None,
        broker_connection_timeout=configuration.REDIS_SOCKET_TIMEOUT_SECONDS,
        broker_connection_retry_on_startup=True,
        broker_connection_max_retries=configuration.MAX_RETRIES_META_WRITE,
        broker_transport_options={
            "visibility_timeout": configuration.CELERY_VISIBILITY_TIMEOUT_SECONDS,
            "socket_timeout": configuration.REDIS_SOCKET_TIMEOUT_SECONDS,
            "socket_connect_timeout": configuration.REDIS_SOCKET_TIMEOUT_SECONDS,
            "retry_on_timeout": False,
        },
        task_publish_retry=False,
        timezone="UTC",
        enable_utc=True,
        task_default_queue="performance",
        task_default_delivery_mode="persistent",
        worker_hijack_root_logger=False,
        worker_redirect_stdouts=False,
        worker_enable_remote_control=False,
        beat_schedule={
            "stale-publication-scan": {
                "task": "marketing_ai.scan_stale_publications",
                "schedule": configuration.RECONCILIATION_SCAN_INTERVAL_MINUTES * 60,
            },
            "assistant-history-retention": {
                "task": "marketing_ai.purge_assistant_history",
                "schedule": configuration.PERFORMANCE_SYNC_INTERVAL_MINUTES * 60,
            },
            "campaign-performance-sync": {
                "task": "marketing_ai.start_performance_sync",
                "schedule": configuration.PERFORMANCE_SYNC_INTERVAL_MINUTES * 60,
            },
        },
    )

    def setup_safe_logging(**_: Any) -> None:
        configure_logging(environment=configuration.ENVIRONMENT, level=configuration.LOG_LEVEL)

    setup_logging.connect(setup_safe_logging, weak=False)
    instrument_celery(app, configuration)
    register_sync_tasks(app, configuration)
    register_retention_task(app, configuration)
    register_scanner(app, configuration)
    return app


def __getattr__(name: str) -> Any:
    if name == "app":
        return create_celery_app()
    raise AttributeError(name)
