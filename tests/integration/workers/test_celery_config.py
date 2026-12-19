"""Verify actual Celery composition, JSON-only tasks, bounded retries and dispatch."""

import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from celery.exceptions import Retry
from pydantic import ValidationError

from marketing_ai.application.campaigns.sync_performance import SyncTarget, performance_bucket
from marketing_ai.core.config import ConfigurationError, Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.core.logging import SafeFormatter, correlation_id_context, request_id_context
from marketing_ai.workers import campaign_sync
from marketing_ai.workers.celery_app import create_celery_app


def test_safe_celery_config_and_named_business_cadence(worker_settings: Settings) -> None:
    app = create_celery_app(worker_settings)
    assert app.conf.accept_content == ["json"] and app.conf.task_serializer == "json"
    assert app.conf.result_backend is None and app.conf.task_ignore_result
    assert app.conf.task_acks_late and app.conf.task_reject_on_worker_lost
    assert app.conf.task_acks_on_failure_or_timeout and app.conf.worker_prefetch_multiplier == 1
    assert not app.conf.worker_enable_remote_control and not app.conf.task_publish_retry
    assert app.conf.worker_concurrency == worker_settings.CELERY_WORKER_CONCURRENCY
    assert app.conf.task_soft_time_limit == worker_settings.CELERY_TASK_SOFT_TIME_LIMIT_SECONDS
    assert app.conf.task_time_limit == worker_settings.CELERY_TASK_TIME_LIMIT_SECONDS
    assert (
        app.conf.broker_transport_options["visibility_timeout"]
        == worker_settings.CELERY_VISIBILITY_TIMEOUT_SECONDS
    )
    assert (
        app.conf.beat_schedule["campaign-performance-sync"]["schedule"]
        == worker_settings.PERFORMANCE_SYNC_INTERVAL_MINUTES * 60
    )
    scan = app.conf.beat_schedule["stale-publication-scan"]
    assert scan["task"] in app.tasks
    assert scan["schedule"] == worker_settings.RECONCILIATION_SCAN_INTERVAL_MINUTES * 60
    task = app.tasks["marketing_ai.sync_campaign_performance"]
    assert task.max_retries == worker_settings.MAX_RETRIES_META_WRITE


def test_missing_worker_configuration_is_explicit(settings: Settings) -> None:
    with pytest.raises(ConfigurationError, match="Missing worker configuration"):
        create_celery_app(settings)


@pytest.mark.parametrize(
    "field",
    ["CELERY_WORKER_CONCURRENCY", "PERFORMANCE_SYNC_BATCH_SIZE", "REDIS_SOCKET_TIMEOUT_SECONDS"],
)
@pytest.mark.parametrize("invalid", ["0", "-1", "bad"])
def test_worker_operational_limits_are_bounded(
    worker_values: dict[str, Any], field: str, invalid: str
) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **(worker_values | {field: invalid}))


@pytest.mark.parametrize(
    "field,reference",
    [
        ("CELERY_TASK_SOFT_TIME_LIMIT_SECONDS", "CELERY_TASK_TIME_LIMIT_SECONDS"),
        ("CELERY_TASK_TIME_LIMIT_SECONDS", "CELERY_VISIBILITY_TIMEOUT_SECONDS"),
    ],
)
@pytest.mark.parametrize("offset", [-1, 0, 1])
def test_task_limit_relationship_boundaries(
    worker_values: dict[str, Any], field: str, reference: str, offset: int
) -> None:
    values = worker_values | {field: int(worker_values[reference]) + offset}
    if offset < 0:
        Settings(_env_file=None, **values)
    else:
        with pytest.raises(ValidationError):
            Settings(_env_file=None, **values)


def test_dispatch_is_bounded_and_contains_only_ids_and_bucket(
    worker_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert worker_settings.PERFORMANCE_SYNC_BATCH_SIZE is not None
    targets = tuple(
        SyncTarget(uuid4(), uuid4(), "act_1", "campaign_1")
        for _ in range(worker_settings.PERFORMANCE_SYNC_BATCH_SIZE)
    )
    seen: dict[str, object] = {}

    async def scan(
        settings: Settings, *, after_id: object, now: datetime
    ) -> tuple[SyncTarget, ...]:
        seen.update(after_id=after_id, settings=settings)
        return targets

    monkeypatch.setattr(campaign_sync, "scan_sync_batch", scan)
    app = create_celery_app(worker_settings)
    messages: list[tuple[str, dict[str, Any]]] = []

    def send(name: str, **kwargs: Any) -> None:
        messages.append((name, kwargs))

    monkeypatch.setattr(app, "send_task", send)
    bucket = performance_bucket(
        datetime.now(UTC), worker_settings.PERFORMANCE_SYNC_INTERVAL_MINUTES
    )
    app.tasks["marketing_ai.dispatch_performance_sync"].apply(
        kwargs={"bucket": bucket.isoformat()}, throw=True
    )
    assert len(messages) == len(targets) + 1
    for (_, message), target in zip(messages[:-1], targets, strict=True):
        assert message["kwargs"] == {
            "seller_id": str(target.seller_id),
            "campaign_id": str(target.campaign_id),
            "bucket": bucket.isoformat(),
        }
        assert set(message["headers"]) == {"correlation_id"}
    assert messages[-1][1]["kwargs"]["after_id"] == str(targets[-1].campaign_id)
    assert "token" not in json.dumps(messages) and seen["after_id"] is None


def test_task_executes_composition_and_restores_context(
    worker_settings: Settings, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    seen: dict[str, object] = {}

    async def run(settings: Settings, **kwargs: Any) -> str:
        seen.update(
            settings=settings,
            request=request_id_context.get(),
            correlation=correlation_id_context.get(),
        )
        return "created"

    monkeypatch.setattr(campaign_sync, "run_campaign_sync", run)
    app = create_celery_app(worker_settings)
    task_id, correlation = str(uuid4()), str(uuid4())
    with caplog.at_level("INFO"):
        result = app.tasks["marketing_ai.sync_campaign_performance"].apply(
            task_id=task_id,
            headers={"correlation_id": correlation},
            kwargs={
                "seller_id": str(uuid4()),
                "campaign_id": str(uuid4()),
                "bucket": datetime.now(UTC).isoformat(),
            },
            throw=True,
        )
    assert result.result == "created"
    assert seen == {"settings": worker_settings, "request": task_id, "correlation": correlation}
    assert request_id_context.get() is None and correlation_id_context.get() is None
    record = next(r for r in caplog.records if r.msg == "performance_sync_complete")
    assert '"outcome": "created"' in SafeFormatter(json_output=True).format(record)


@pytest.mark.parametrize(
    "code",
    [
        ErrorCode.UPSTREAM_TIMEOUT,
        ErrorCode.RATE_LIMITED,
        ErrorCode.DEPENDENCY_UNAVAILABLE,
        ErrorCode.STATE_CONFLICT,
    ],
)
def test_task_retries_only_transient_read_failures(
    worker_settings: Settings, monkeypatch: pytest.MonkeyPatch, code: ErrorCode
) -> None:
    async def run(settings: Settings, **kwargs: Any) -> str:
        raise ApplicationError(code)

    monkeypatch.setattr(campaign_sync, "run_campaign_sync", run)
    task = create_celery_app(worker_settings).tasks["marketing_ai.sync_campaign_performance"]
    with pytest.raises(Retry) as retry:
        task.apply(
            kwargs={
                "seller_id": str(uuid4()),
                "campaign_id": str(uuid4()),
                "bucket": datetime.now(UTC).isoformat(),
            },
            throw=True,
        )
    assert (
        isinstance(retry.value.exc, campaign_sync.RetryableSyncError)
        and retry.value.exc.code == code
    )
    if code == ErrorCode.RATE_LIMITED:
        assert retry.value.when >= 60
    assert request_id_context.get() is None and correlation_id_context.get() is None


@pytest.mark.parametrize(
    "code",
    [
        ErrorCode.FORBIDDEN,
        ErrorCode.RESOURCE_NOT_FOUND,
        ErrorCode.UPSTREAM_INVALID_RESPONSE,
        ErrorCode.VALIDATION_FAILED,
    ],
)
def test_permanent_failures_are_not_retried(
    worker_settings: Settings, monkeypatch: pytest.MonkeyPatch, code: ErrorCode
) -> None:
    async def run(settings: Settings, **kwargs: Any) -> str:
        raise ApplicationError(code)

    monkeypatch.setattr(campaign_sync, "run_campaign_sync", run)
    task = create_celery_app(worker_settings).tasks["marketing_ai.sync_campaign_performance"]
    with pytest.raises(ApplicationError) as failure:
        task.apply(
            kwargs={
                "seller_id": str(uuid4()),
                "campaign_id": str(uuid4()),
                "bucket": datetime.now(UTC).isoformat(),
            },
            throw=True,
        )
    assert failure.value.code == code


def test_import_has_no_settings_or_network_access(tmp_path: Path) -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            """
import socket
def fail(*args, **kwargs): raise AssertionError('import made a connection')
socket.socket.connect = fail
import marketing_ai.workers.celery_app
import marketing_ai.infrastructure.redis.client
""",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0, result.stderr


def test_task_retry_limit_is_enforced(
    worker_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def run(settings: Settings, **kwargs: Any) -> str:
        raise ApplicationError(ErrorCode.UPSTREAM_TIMEOUT)

    monkeypatch.setattr(campaign_sync, "run_campaign_sync", run)
    task = create_celery_app(worker_settings).tasks["marketing_ai.sync_campaign_performance"]
    with pytest.raises(campaign_sync.RetryableSyncError) as error:
        task.apply(
            retries=worker_settings.MAX_RETRIES_META_WRITE,
            throw=True,
            kwargs={
                "seller_id": str(uuid4()),
                "campaign_id": str(uuid4()),
                "bucket": datetime.now(UTC).isoformat(),
            },
        )
    assert error.value.code == ErrorCode.UPSTREAM_TIMEOUT


@pytest.mark.parametrize(
    "value", ["redis://user:password@redis:6379/0", "rediss://redis:6379/0", "invalid://secret"]
)
def test_shared_environment_requires_protected_redis_url(
    worker_values: dict[str, Any], value: str
) -> None:
    values = worker_values | {"ENVIRONMENT": "production", "REDIS_URL": value}
    with pytest.raises(ConfigurationError) as error:
        create_celery_app(Settings(_env_file=None, **values))
    assert value not in str(error.value)


def test_celery_apps_do_not_share_environment_concurrency(worker_values: dict[str, Any]) -> None:
    local = create_celery_app(Settings(_env_file=None, **worker_values))
    production = create_celery_app(
        Settings(
            _env_file=None,
            **(
                worker_values
                | {
                    "ENVIRONMENT": "production",
                    "REDIS_URL": "rediss://worker:test-only@redis:6379/0",
                    "CELERY_WORKER_CONCURRENCY": int(worker_values["CELERY_WORKER_CONCURRENCY"])
                    + 1,
                }
            ),
        )
    )
    assert local.conf.worker_concurrency + 1 == production.conf.worker_concurrency
    assert (
        local.tasks["marketing_ai.sync_campaign_performance"]
        is not production.tasks["marketing_ai.sync_campaign_performance"]
    )


def test_real_celery_cli_loads_factory_without_import_time_services(
    worker_values: dict[str, Any],
    tmp_path: Path,
) -> None:
    import os

    environment = {
        key: value for key, value in os.environ.items() if key not in Settings.model_fields
    }
    environment.update({key: str(value) for key, value in worker_values.items()})
    cli = Path(sys.executable).parent / "celery"
    result = subprocess.run(
        [str(cli), "-A", "marketing_ai.workers.celery_app:app", "worker", "--help"],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0, result.stderr
    assert "--concurrency" in result.stdout


@pytest.mark.parametrize("offset", [-1, 0, 1])
def test_visibility_exceeds_retry_eta(worker_values: dict[str, Any], offset: int) -> None:
    retry_ceiling = max(60, int(worker_values["META_WRITE_TIMEOUT_SECONDS"]))
    settings = Settings(
        _env_file=None,
        **(worker_values | {"CELERY_VISIBILITY_TIMEOUT_SECONDS": retry_ceiling + offset}),
    )
    if offset <= 0:
        with pytest.raises(ConfigurationError, match="maximum sync retry countdown"):
            create_celery_app(settings)
    else:
        create_celery_app(settings)


def test_rate_buffer_is_exact_under_low_decimal_precision(worker_settings: Settings) -> None:
    from decimal import localcontext
    from typing import cast

    from redis.asyncio import Redis

    from marketing_ai.infrastructure.redis.locks import RedisSyncCoordination

    assert worker_settings.META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE is not None
    quota = worker_settings.META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE + 2
    numerator, denominator = worker_settings.META_API_RATE_LIMIT_BUFFER_PCT.as_integer_ratio()
    expected = quota * (100 * denominator - numerator) // (100 * denominator)
    with localcontext() as context:
        context.prec = 1
        coordination = RedisSyncCoordination(
            client=cast(Redis, object()),
            lock_ttl_seconds=1,
            requests_per_minute=quota,
            buffer_pct=worker_settings.META_API_RATE_LIMIT_BUFFER_PCT,
        )
    assert coordination.capacity == expected


@pytest.mark.parametrize(
    "variable",
    [
        "CELERY_BROKER_URL",
        "CELERY_BROKER_READ_URL",
        "CELERY_BROKER_WRITE_URL",
        "CELERY_RESULT_BACKEND",
    ],
)
def test_celery_environment_overrides_cannot_bypass_central_configuration(
    worker_values: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    variable: str,
) -> None:
    settings = Settings(
        _env_file=None,
        **(
            worker_values
            | {"ENVIRONMENT": "production", "REDIS_URL": "rediss://worker:test-only@redis:6379/0"}
        ),
    )
    canary = "unapproved-broker-secret-canary"
    monkeypatch.setenv(variable, f"redis://user:{canary}@unsafe-host:6379/0")
    with pytest.raises(ConfigurationError) as error:
        create_celery_app(settings)
    assert variable in str(error.value) and canary not in str(error.value)


def test_dispatch_preserves_original_correlation_across_pages(
    worker_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = SyncTarget(uuid4(), uuid4(), "act_1", "campaign_1")

    async def scan(
        settings: Settings, *, after_id: object, now: datetime
    ) -> tuple[SyncTarget, ...]:
        return (target,)

    monkeypatch.setattr(campaign_sync, "scan_sync_batch", scan)
    app = create_celery_app(worker_settings)
    messages: list[dict[str, Any]] = []

    def send(name: str, **kwargs: Any) -> None:
        messages.append(kwargs)

    monkeypatch.setattr(app, "send_task", send)
    correlation = str(uuid4())
    bucket = performance_bucket(
        datetime.now(UTC), worker_settings.PERFORMANCE_SYNC_INTERVAL_MINUTES
    )
    app.tasks["marketing_ai.dispatch_performance_sync"].apply(
        task_id=str(uuid4()),
        headers={"correlation_id": correlation},
        kwargs={"bucket": bucket.isoformat()},
        throw=True,
    )
    assert messages and all(
        message["headers"]["correlation_id"] == correlation for message in messages
    )
    assert request_id_context.get() is None and correlation_id_context.get() is None


@pytest.mark.parametrize("invalid", [0, [], {}, "bad-id", ""])
def test_dispatch_invalid_cursor_fails_validation_without_scanning(
    worker_settings: Settings, monkeypatch: pytest.MonkeyPatch, invalid: object
) -> None:
    async def scan(settings: Settings, **kwargs: Any) -> tuple[SyncTarget, ...]:
        raise AssertionError("Malformed cursor must fail before scanning")

    monkeypatch.setattr(campaign_sync, "scan_sync_batch", scan)
    app = create_celery_app(worker_settings)
    bucket = performance_bucket(
        datetime.now(UTC), worker_settings.PERFORMANCE_SYNC_INTERVAL_MINUTES
    )
    with pytest.raises(ApplicationError) as error:
        app.tasks["marketing_ai.dispatch_performance_sync"].apply(
            kwargs={"bucket": bucket.isoformat(), "after_id": invalid}, throw=True
        )
    assert error.value.code == ErrorCode.VALIDATION_FAILED


@pytest.mark.parametrize("kind", ["unaligned", "future", "old"])
def test_dispatch_invalid_bucket_never_scans_or_enqueues(
    worker_settings: Settings, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    from datetime import timedelta

    now = performance_bucket(datetime.now(UTC), worker_settings.PERFORMANCE_SYNC_INTERVAL_MINUTES)
    bucket = {
        "unaligned": now + timedelta(seconds=1),
        "future": now + timedelta(minutes=worker_settings.PERFORMANCE_SYNC_INTERVAL_MINUTES),
        "old": now - timedelta(days=worker_settings.SYNC_BACKFILL_MAX_DAYS + 1),
    }[kind]
    called = False

    async def scan(settings: Settings, **kwargs: Any) -> tuple[SyncTarget, ...]:
        nonlocal called
        called = True
        return ()

    monkeypatch.setattr(campaign_sync, "scan_sync_batch", scan)
    app = create_celery_app(worker_settings)
    with pytest.raises(ApplicationError) as error:
        app.tasks["marketing_ai.dispatch_performance_sync"].apply(
            kwargs={"bucket": bucket.isoformat()}, throw=True
        )
    assert error.value.code == ErrorCode.VALIDATION_FAILED and not called


@pytest.mark.parametrize("field", ["seller_id", "campaign_id", "bucket"])
def test_missing_sync_payload_field_is_canonical_validation_failure(
    worker_settings: Settings, monkeypatch: pytest.MonkeyPatch, field: str
) -> None:
    async def run(settings: Settings, **kwargs: Any) -> str:
        raise AssertionError("Missing IDs must fail before composition")

    monkeypatch.setattr(campaign_sync, "run_campaign_sync", run)
    payload = {
        "seller_id": str(uuid4()),
        "campaign_id": str(uuid4()),
        "bucket": datetime.now(UTC).isoformat(),
    }
    del payload[field]
    task = create_celery_app(worker_settings).tasks["marketing_ai.sync_campaign_performance"]
    with pytest.raises(ApplicationError) as error:
        task.apply(kwargs=payload, throw=True)
    assert error.value.code == ErrorCode.VALIDATION_FAILED
    assert request_id_context.get() is None and correlation_id_context.get() is None


@pytest.mark.parametrize("field", ["seller_id", "campaign_id"])
@pytest.mark.parametrize("invalid", [None, "", "not-an-id", [], {}, 0])
def test_malformed_sync_identifiers_are_rejected_before_composition(
    worker_settings: Settings, monkeypatch: pytest.MonkeyPatch, field: str, invalid: object
) -> None:
    async def run(settings: Settings, **kwargs: Any) -> str:
        raise AssertionError("Malformed IDs must never reach composition")

    monkeypatch.setattr(campaign_sync, "run_campaign_sync", run)
    payload: dict[str, object] = {
        "seller_id": str(uuid4()),
        "campaign_id": str(uuid4()),
        "bucket": datetime.now(UTC).isoformat(),
        field: invalid,
    }
    task = create_celery_app(worker_settings).tasks["marketing_ai.sync_campaign_performance"]
    with pytest.raises(ApplicationError) as error:
        task.apply(kwargs=payload, throw=True)
    assert error.value.code == ErrorCode.VALIDATION_FAILED


@pytest.mark.parametrize(
    "missing",
    [
        "REDIS_URL",
        "REDIS_SOCKET_TIMEOUT_SECONDS",
        "REDIS_LOCK_TTL_SECONDS",
        "CELERY_WORKER_CONCURRENCY",
        "CELERY_TASK_SOFT_TIME_LIMIT_SECONDS",
        "CELERY_TASK_TIME_LIMIT_SECONDS",
        "CELERY_VISIBILITY_TIMEOUT_SECONDS",
        "PERFORMANCE_SYNC_BATCH_SIZE",
        "META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE",
    ],
)
def test_each_required_worker_setting_fails_if_unset(
    worker_values: dict[str, Any], missing: str
) -> None:
    settings = Settings(_env_file=None, **(worker_values | {missing: None}))
    with pytest.raises(ConfigurationError) as error:
        create_celery_app(settings)
    assert missing in str(error.value)


@pytest.mark.parametrize("content_type", ["application/x-python-serialize", "application/x-yaml"])
def test_unsafe_broker_serializer_is_rejected_before_decoding(
    worker_settings: Settings, content_type: str
) -> None:
    from kombu.exceptions import ContentDisallowed
    from kombu.serialization import loads, prepare_accept_content

    app = create_celery_app(worker_settings)
    with pytest.raises(ContentDisallowed):
        loads(
            b"not-decodable-secret-canary",
            content_type=content_type,
            content_encoding="utf-8",
            accept=prepare_accept_content(app.conf.accept_content),
        )


@pytest.mark.parametrize("fraction", ["empty", "one", "full"])
def test_dispatch_batch_boundaries(
    worker_settings: Settings, monkeypatch: pytest.MonkeyPatch, fraction: str
) -> None:
    assert worker_settings.PERFORMANCE_SYNC_BATCH_SIZE is not None
    count = {"empty": 0, "one": 1, "full": worker_settings.PERFORMANCE_SYNC_BATCH_SIZE}[fraction]
    targets = tuple(SyncTarget(uuid4(), uuid4(), "act_1", "campaign_1") for _ in range(count))

    async def scan(settings: Settings, **kwargs: Any) -> tuple[SyncTarget, ...]:
        return targets

    monkeypatch.setattr(campaign_sync, "scan_sync_batch", scan)
    app = create_celery_app(worker_settings)
    messages: list[str] = []

    def send(name: str, **kwargs: Any) -> None:
        messages.append(name)

    monkeypatch.setattr(app, "send_task", send)
    bucket = performance_bucket(
        datetime.now(UTC), worker_settings.PERFORMANCE_SYNC_INTERVAL_MINUTES
    )
    app.tasks["marketing_ai.dispatch_performance_sync"].apply(
        kwargs={"bucket": bucket.isoformat()}, throw=True
    )
    assert messages.count("marketing_ai.sync_campaign_performance") == count
    assert messages.count("marketing_ai.dispatch_performance_sync") == int(
        count == worker_settings.PERFORMANCE_SYNC_BATCH_SIZE
    )


def test_partial_dispatch_retry_replays_ids_without_advancing_cursor(
    worker_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    from kombu.exceptions import OperationalError

    assert worker_settings.PERFORMANCE_SYNC_BATCH_SIZE is not None
    targets = tuple(
        SyncTarget(uuid4(), uuid4(), "act_1", "campaign_1")
        for _ in range(worker_settings.PERFORMANCE_SYNC_BATCH_SIZE)
    )
    cursors: list[object] = []

    async def scan(
        settings: Settings, *, after_id: object, now: datetime
    ) -> tuple[SyncTarget, ...]:
        cursors.append(after_id)
        return targets

    monkeypatch.setattr(campaign_sync, "scan_sync_batch", scan)
    app = create_celery_app(worker_settings)
    sent: list[tuple[str, dict[str, Any]]] = []
    fail = True

    def send(name: str, **kwargs: Any) -> None:
        nonlocal fail
        if len(sent) == 1 and fail:
            fail = False
            raise OperationalError("broker-secret-canary")
        sent.append((name, kwargs))

    monkeypatch.setattr(app, "send_task", send)
    bucket = performance_bucket(
        datetime.now(UTC), worker_settings.PERFORMANCE_SYNC_INTERVAL_MINUTES
    )
    task = app.tasks["marketing_ai.dispatch_performance_sync"]
    with pytest.raises(Retry) as retry:
        task.apply(kwargs={"bucket": bucket.isoformat()}, throw=True)
    assert "canary" not in str(retry.value) and len(sent) == 1
    task.apply(kwargs={"bucket": bucket.isoformat()}, retries=1, throw=True)
    assert cursors == [None, None]
    assert [message[1]["kwargs"]["campaign_id"] for message in sent[:-1]] == [
        str(targets[0].campaign_id),
        *(str(target.campaign_id) for target in targets),
    ]
    assert sent[-1][0] == "marketing_ai.dispatch_performance_sync"


def test_missing_dispatch_bucket_is_canonical_validation_failure(
    worker_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def scan(settings: Settings, **kwargs: Any) -> tuple[SyncTarget, ...]:
        raise AssertionError("Missing bucket must fail before scanning")

    monkeypatch.setattr(campaign_sync, "scan_sync_batch", scan)
    task = create_celery_app(worker_settings).tasks["marketing_ai.dispatch_performance_sync"]
    with pytest.raises(ApplicationError) as error:
        task.apply(kwargs={}, throw=True)
    assert error.value.code == ErrorCode.VALIDATION_FAILED
    assert request_id_context.get() is None and correlation_id_context.get() is None
