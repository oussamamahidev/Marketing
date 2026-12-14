"""Real PostgreSQL tracing and read-only SQL/Redis backlog observations."""

import asyncio
from collections.abc import Awaitable
from pathlib import Path
from typing import Any, cast

import pytest
from alembic import command
from alembic.config import Config
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from prometheus_client import REGISTRY
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.engine import URL
from sqlalchemy.exc import DBAPIError

from marketing_ai.core.config import Settings
from marketing_ai.core.telemetry import operation
from marketing_ai.infrastructure.database.session import Database
from marketing_ai.observability.backlog import observe_backlogs
from tests.integration.observability.test_trace_propagation import runtime

pytestmark = [pytest.mark.database, pytest.mark.anyio]


@pytest.mark.parametrize("failed", [False, True])
async def test_real_queries_are_child_spans_without_sql_or_parameters(
    settings_values: dict[str, Any], postgres_url: URL, failed: bool
) -> None:
    settings = Settings(
        _env_file=None,
        **(settings_values | {"DATABASE_URL": postgres_url.render_as_string(hide_password=False)}),
    )
    exporter = InMemorySpanExporter()
    telemetry = runtime(exporter)
    database = Database(settings)
    try:
        with telemetry.activate(), operation("application.propose"):
            async with database.session() as session:
                if failed:
                    with pytest.raises(DBAPIError):
                        await session.execute(text("SELECT 1/0 /* database-private-canary */"))
                else:
                    assert (
                        await session.scalar(
                            text("SELECT :value"), {"value": "database-private-canary"}
                        )
                        == "database-private-canary"
                    )
        spans = exporter.get_finished_spans()
        root = next(span for span in spans if span.name == "application.propose")
        queries = [span for span in spans if span.name == "database.query"]
        assert queries and root.context
        assert all(span.parent and span.parent.span_id == root.context.span_id for span in queries)
        assert any(
            span.attributes and span.attributes["outcome"] == ("failure" if failed else "success")
            for span in queries
        )
        assert "database-private-canary" not in str(
            [(span.name, span.attributes, span.events) for span in spans]
        )
        assert (
            REGISTRY.get_sample_value("marketing_ai_db_pool_checked_out", {"component": "api"}) == 0
        )
    finally:
        await database.close()
        telemetry.close()


async def test_backlog_uses_real_read_only_sql_and_all_redis_priority_lists(
    settings_values: dict[str, Any],
    postgres_url: URL,
    security_redis: Redis,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = Path(__file__).resolve().parents[3]
    config = Config(str(root / "alembic.ini"))
    config.set_main_option("script_location", str(root / "migrations"))
    settings = Settings(
        _env_file=None,
        **(
            settings_values
            | {
                "DATABASE_URL": postgres_url.render_as_string(hide_password=False),
                "OBSERVABILITY_COLLECTION_TIMEOUT_SECONDS": 2,
            }
        ),
    )
    database = Database(settings)
    try:
        monkeypatch.setattr("marketing_ai.core.config.load_settings", lambda: settings)
        await asyncio.to_thread(command.upgrade, config, "head")
        await cast(Awaitable[int], security_redis.lpush("performance", "backlog-private-canary"))
        await cast(
            Awaitable[int], security_redis.lpush("performance\x06\x163", "backlog-private-canary")
        )
        await observe_backlogs(settings, database, security_redis)
        assert (
            REGISTRY.get_sample_value("marketing_ai_celery_queue_ready", {"queue": "performance"})
            == 2
        )
        assert REGISTRY.get_sample_value("marketing_ai_reconciliation_backlog") == 0
        assert REGISTRY.get_sample_value("marketing_ai_operational_snapshot_available") == 1
    finally:
        await database.close()
