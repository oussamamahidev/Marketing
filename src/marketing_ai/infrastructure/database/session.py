"""Own one bounded async engine and fresh sessions for each request/task.

Used by app/worker composition and the API session dependency. No import-time
connections, shared AsyncSession, schema creation or automatic commit. Real
PostgreSQL behavior is covered by tests/integration/database/test_session.py.
"""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from time import perf_counter

from sqlalchemy import Connection, event, text
from sqlalchemy.engine import ExceptionContext, ExecutionContext
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, SessionTransaction
from sqlalchemy.pool import QueuePool

from marketing_ai.core.config import Settings
from marketing_ai.core.telemetry import runtime_context
from marketing_ai.infrastructure.database.metrics import CHECK_DURATION, CHECKS
from marketing_ai.observability.metrics import POOL_CAPACITY, POOL_USED, safe_record


def instrument_database(database: "Database", settings: Settings) -> None:
    runtime = runtime_context.get()
    component = runtime.component if runtime else "api"
    pool = database.engine.sync_engine.pool
    if isinstance(pool, QueuePool):
        safe_record(
            lambda: POOL_CAPACITY.labels(component).set(
                settings.DATABASE_POOL_SIZE + settings.DATABASE_MAX_OVERFLOW
            )
        )
        safe_record(lambda: POOL_USED.labels(component).set(0))

        @event.listens_for(pool, "checkout")
        def checkout(*args: object) -> None:
            safe_record(lambda: POOL_USED.labels(component).set(pool.checkedout()))

        @event.listens_for(pool, "checkin")
        def checkin(*args: object) -> None:
            safe_record(lambda: POOL_USED.labels(component).set(max(pool.checkedout() - 1, 0)))

    @event.listens_for(database.engine.sync_engine, "before_cursor_execute")
    def before(
        connection: Connection,
        cursor: object,
        statement: str,
        parameters: object,
        execution: ExecutionContext,
        executemany: bool,
    ) -> None:
        try:
            current = runtime_context.get()
            if current:
                setattr(execution, "_marketing_ai_span", current.start_span("database.query"))
        except Exception:
            pass

    @event.listens_for(database.engine.sync_engine, "after_cursor_execute")
    def after(
        connection: Connection,
        cursor: object,
        statement: str,
        parameters: object,
        execution: ExecutionContext,
        executemany: bool,
    ) -> None:
        finish(execution)

    def finish(execution: ExecutionContext | None, *, failed: bool = False) -> None:
        try:
            span = getattr(execution, "_marketing_ai_span", None)
            if span is not None:
                from opentelemetry.trace import Status, StatusCode

                span.set_attribute("outcome", "failure" if failed else "success")
                span.set_status(Status(StatusCode.ERROR if failed else StatusCode.UNSET))
                span.end()
                setattr(execution, "_marketing_ai_span", None)
        except Exception:
            pass

    @event.listens_for(database.engine.sync_engine, "handle_error")
    def handle_error(failure: ExceptionContext) -> None:
        finish(failure.execution_context, failed=True)

    database.telemetry_component = component


@event.listens_for(Session, "after_begin")
def _audit_context(
    session: Session, transaction: SessionTransaction, connection: Connection
) -> None:
    if not session.info.get("audit_enabled"):
        return
    # Transaction-local settings cannot survive a pooled connection's commit/rollback.
    from marketing_ai.core.logging import request_id_context

    connection.execute(
        text("""
        SELECT set_config('marketing_ai.audit_actor', :actor, true),
               set_config('marketing_ai.audit_request', :request, true),
               set_config('marketing_ai.audit_source', :source, true)
    """),
        {
            "actor": session.info.get("audit_actor", ""),
            "request": session.info.get("audit_request", request_id_context.get() or ""),
            "source": session.info.get("audit_source", "SYSTEM"),
        },
    )


class Database:
    telemetry_component: str

    def __init__(self, settings: Settings) -> None:
        self.engine = create_async_engine(
            settings.DATABASE_URL.get_secret_value(),
            pool_size=settings.DATABASE_POOL_SIZE,
            max_overflow=settings.DATABASE_MAX_OVERFLOW,
            pool_timeout=settings.DATABASE_POOL_TIMEOUT_SECONDS,
            pool_pre_ping=True,
            echo=False,
            hide_parameters=True,
            connect_args={"connect_timeout": settings.DATABASE_CONNECT_TIMEOUT_SECONDS},
        )
        self.session_factory = async_sessionmaker(
            self.engine, expire_on_commit=False, autoflush=False, info={"audit_enabled": True}
        )
        self.readiness_timeout = settings.DATABASE_READINESS_TIMEOUT_SECONDS
        instrument_database(self, settings)

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        # Session exit rolls back uncommitted work and releases the connection.
        async with self.session_factory() as session:
            yield session

    async def check_ready(self) -> bool:
        started = perf_counter()
        outcome = "failure"
        try:
            async with asyncio.timeout(self.readiness_timeout):
                async with self.engine.connect() as connection:
                    result = await connection.scalar(text("SELECT 1"))
            outcome = "success" if result == 1 else "failure"
            return outcome == "success"
        except asyncio.CancelledError:
            outcome = "cancelled"
            raise
        except Exception:
            # The outer readiness runner emits the controlled failure event.
            return False
        finally:
            CHECKS.labels(outcome).inc()
            CHECK_DURATION.labels(outcome).observe(perf_counter() - started)

    async def close(self) -> None:
        await self.engine.dispose()
        safe_record(lambda: POOL_USED.labels(self.telemetry_component).set(0))
        safe_record(lambda: POOL_CAPACITY.labels(self.telemetry_component).set(0))
