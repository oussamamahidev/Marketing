"""Commit an idempotent receipt before bounded dispatch, independent of SSE.

Owns safe task lifetime and result persistence, not provider/Meta APIs. API uses
this service; disconnect, malicious text, failure and real SQL tests cover it.
"""

import asyncio
import hashlib
import json
import logging
from dataclasses import asdict, replace
from datetime import UTC, datetime
from time import perf_counter
from uuid import UUID

from prometheus_client import Counter, Histogram

from marketing_ai.application.assistant.contracts import (
    AssistantLimits,
    AssistantOperation,
    AssistantStore,
)
from marketing_ai.application.assistant.router import (
    AssistantCommand,
    AssistantIntent,
    AssistantIntentRouter,
)
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.core.telemetry import traced
from marketing_ai.domain.identity.principal import Principal

LOGGER = logging.getLogger(__name__)
RUNS = Counter("assistant_runs_total", "Assistant dispatch outcomes", ("intent", "outcome"))
DURATION = Histogram("assistant_run_seconds", "Assistant dispatch latency", ("intent",))


class SendMessage:
    def __init__(
        self, store: AssistantStore, router: AssistantIntentRouter, limits: AssistantLimits
    ) -> None:
        self.store, self.router, self.limits = store, router, limits
        self.tasks: set[asyncio.Task[AssistantOperation]] = set()

    async def prepare(
        self,
        *,
        principal: Principal,
        thread_id: UUID,
        command: AssistantCommand,
        key: str,
        now: datetime,
    ) -> tuple[AssistantOperation, asyncio.Task[AssistantOperation] | None]:
        self.router.authorize(principal, command)
        encoded = json.dumps(
            asdict(command), sort_keys=True, separators=(",", ":"), default=str
        ).encode()
        if (
            not isinstance(thread_id, UUID)
            or not key.strip()
            or len(key) > 255
            or not command.text.strip()
            or len(command.text) > self.limits.instruction_chars
            or len(encoded) > self.limits.input_tokens
        ):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        digest = hashlib.sha256(str(thread_id).encode() + encoded).hexdigest()
        async with self.store() as unit:
            operation, created = await unit.repository.reserve(
                seller_id=principal.seller_id,
                thread_id=thread_id,
                actor_id=principal.user_id,
                key=key,
                digest=digest,
                intent=command.intent.value,
                text=command.text,
                input_units=len(encoded),
                now=now,
                limits=self.limits,
            )
            await unit.transaction.commit()
        if not created:
            # A durable RUNNING receipt is observed, never automatically redispatched.
            return operation, None
        if command.proposal is not None:
            command = replace(
                command,
                proposal=replace(
                    command.proposal,
                    instructions=command.text,
                    idempotency_key=f"assistant:{operation.operation_id}",
                ),
            )
        LOGGER.info("assistant_run_started")
        task = asyncio.create_task(self._execute(principal, operation, command, now))
        self.tasks.add(task)
        task.add_done_callback(self._task_finished)
        return operation, task

    def _task_finished(self, task: asyncio.Task[AssistantOperation]) -> None:
        self.tasks.discard(task)
        if not task.cancelled() and task.exception() is not None:
            LOGGER.error("assistant_persistence_failed")

    @traced("application.assistant")
    async def _execute(
        self,
        principal: Principal,
        operation: AssistantOperation,
        command: AssistantCommand,
        now: datetime,
    ) -> AssistantOperation:
        started, outcome = perf_counter(), "failure"
        result: dict[str, object] | None = None
        error: str | None = None
        cost = operation.cost_allowance_centimes
        try:
            async with asyncio.timeout(self.limits.stream_seconds):
                answer = await self.router.execute(principal=principal, command=command, now=now)
                expected_event = {
                    AssistantIntent.START_PROPOSAL: "proposal_ready",
                    AssistantIntent.LIST_RECOMMENDATIONS: "recommendation_ready",
                }.get(command.intent, "text")
                if (
                    answer.event != expected_event
                    or not isinstance(answer.display, str)
                    or type(answer.data) is not dict
                    or any(
                        type(value) is not int or value < 0
                        for value in (
                            answer.input_tokens,
                            answer.output_tokens,
                            answer.cost_centimes,
                        )
                    )
                    or answer.input_tokens > self.limits.input_tokens
                    or answer.output_tokens > self.limits.output_tokens
                    or answer.cost_centimes > operation.cost_allowance_centimes
                ):
                    raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
                result = {
                    "event": answer.event,
                    "display": answer.display,
                    "data": answer.data,
                    "executable": False,
                    "approval_required": command.intent is AssistantIntent.START_PROPOSAL,
                }
                if (
                    len(json.dumps(result, separators=(",", ":")).encode())
                    > self.limits.input_tokens
                ):
                    raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
                cost, outcome = answer.cost_centimes, "success"
        except ApplicationError as exc:
            error, result = exc.code.value, None
        except TimeoutError:
            error, result = ErrorCode.UPSTREAM_TIMEOUT.value, None
        except asyncio.CancelledError:
            error, result, outcome = ErrorCode.DEPENDENCY_UNAVAILABLE.value, None, "cancelled"
        except Exception:
            error, result = ErrorCode.DEPENDENCY_UNAVAILABLE.value, None
        try:
            async with self.store() as unit:
                finished = await unit.repository.finish(
                    seller_id=principal.seller_id,
                    operation_id=operation.operation_id,
                    result=result,
                    failure_code=error,
                    cost_centimes=cost,
                    now=datetime.now(UTC),
                    limits=self.limits,
                )
                await unit.transaction.commit()
                return finished
        except BaseException:
            outcome = "persistence_failure"
            raise
        finally:
            RUNS.labels(command.intent.value, outcome).inc()
            DURATION.labels(command.intent.value).observe(perf_counter() - started)
            LOGGER.info("assistant_run_finished", extra={"outcome": outcome})

    async def close(self) -> None:
        if self.tasks:
            # Shutdown waits for committed local draft work before closing the pool.
            await asyncio.gather(*tuple(self.tasks), return_exceptions=True)
