"""Controlled assistant ports; SQL correctness is tested with real PostgreSQL."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import datetime, timedelta
from uuid import UUID, uuid4

from marketing_ai.application.assistant.contracts import (
    AssistantLimits,
    AssistantMessage,
    AssistantOperation,
    AssistantThread,
    AssistantUnitOfWork,
    ThreadView,
)
from marketing_ai.application.assistant.router import AssistantResult
from marketing_ai.application.proposals.generate_ai_proposal import GenerateAiProposalCommand
from marketing_ai.core.errors import ApplicationError, ErrorCode


class MemoryAssistant:
    def __init__(self) -> None:
        self.threads: dict[UUID, tuple[UUID, AssistantThread]] = {}
        self.operations: dict[UUID, tuple[UUID, str, str, AssistantOperation]] = {}
        self.messages: dict[UUID, list[AssistantMessage]] = {}
        self.commits = 0

    @asynccontextmanager
    async def store(self) -> AsyncIterator[AssistantUnitOfWork]:
        yield AssistantUnitOfWork(self, self)

    async def commit(self) -> None:
        self.commits += 1

    async def create_thread(
        self, *, seller_id: UUID, now: datetime, limits: AssistantLimits
    ) -> AssistantThread:
        thread = AssistantThread(uuid4(), now, now + timedelta(hours=limits.retention_hours))
        self.threads[thread.thread_id] = seller_id, thread
        self.messages[thread.thread_id] = []
        return thread

    async def get_thread(
        self, *, seller_id: UUID, thread_id: UUID, now: datetime, limit: int
    ) -> ThreadView:
        owned = self.threads.get(thread_id)
        if owned is None or owned[0] != seller_id or owned[1].expires_at <= now:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        return ThreadView(owned[1], tuple(self.messages[thread_id][-limit:]))

    async def get_operation(
        self, *, seller_id: UUID, thread_id: UUID, operation_id: UUID, now: datetime
    ) -> AssistantOperation:
        await self.get_thread(seller_id=seller_id, thread_id=thread_id, now=now, limit=1)
        row = self.operations.get(operation_id)
        if row is None or row[0] != seller_id or row[3].thread_id != thread_id:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        return row[3]

    async def reserve(
        self,
        *,
        seller_id: UUID,
        thread_id: UUID,
        actor_id: UUID,
        key: str,
        digest: str,
        intent: str,
        text: str,
        input_units: int,
        now: datetime,
        limits: AssistantLimits,
    ) -> tuple[AssistantOperation, bool]:
        await self.get_thread(
            seller_id=seller_id, thread_id=thread_id, now=now, limit=limits.history_size
        )
        for owner, existing_key, existing_digest, row in self.operations.values():
            if owner == seller_id and existing_key == key:
                if existing_digest != digest or row.thread_id != thread_id:
                    raise ApplicationError(ErrorCode.STATE_CONFLICT)
                return row, False
        row = AssistantOperation(uuid4(), thread_id, "RUNNING", intent)
        self.operations[row.operation_id] = seller_id, key, digest, row
        self.messages[thread_id].append(
            AssistantMessage(uuid4(), "user", text, now, row.operation_id)
        )
        self.messages[thread_id] = self.messages[thread_id][-limits.history_size :]
        return row, True

    async def finish(
        self,
        *,
        seller_id: UUID,
        operation_id: UUID,
        result: dict[str, object] | None,
        failure_code: str | None,
        cost_centimes: int,
        now: datetime,
        limits: AssistantLimits,
    ) -> AssistantOperation:
        owner, key, digest, row = self.operations[operation_id]
        assert owner == seller_id
        if row.status != "RUNNING":
            return row
        row = replace(
            row,
            status="FAILED" if failure_code else "COMPLETED",
            result=result,
            failure_code=failure_code,
        )
        self.operations[operation_id] = owner, key, digest, row
        self.messages[row.thread_id].append(
            AssistantMessage(
                uuid4(),
                "assistant",
                str(result["display"]) if result else "Unable to complete",
                now,
                operation_id,
            )
        )
        self.messages[row.thread_id] = self.messages[row.thread_id][-limits.history_size :]
        return row


class Actions:
    def __init__(self, seller_id: UUID, campaign_id: UUID) -> None:
        self.seller_id, self.campaign_id = seller_id, campaign_id
        self.calls: list[str] = []
        self.proposal_commands: list[GenerateAiProposalCommand] = []
        self.failure: ErrorCode | None = None
        self.gate: asyncio.Event | None = None
        self.started = asyncio.Event()
        self.malformed = False

    async def _result(
        self, seller_id: UUID, campaign_id: UUID | None, kind: str, event: str
    ) -> AssistantResult:
        if seller_id != self.seller_id or (
            campaign_id is not None and campaign_id != self.campaign_id
        ):
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        self.calls.append(kind)
        self.started.set()
        if self.gate is not None:
            await self.gate.wait()
        if self.failure is not None:
            raise ApplicationError(self.failure)
        return AssistantResult(
            "raw_tool" if self.malformed else event,
            "Controlled owned facts; approval stays explicit.",
            {"resource_id": str(campaign_id or uuid4())},
        )

    async def explain_campaign(self, *, seller_id: UUID, campaign_id: UUID) -> AssistantResult:
        return await self._result(seller_id, campaign_id, "explain_campaign", "text")

    async def inspect_metrics(
        self,
        *,
        seller_id: UUID,
        campaign_id: UUID,
        date_start: object,
        date_end: object,
        now: datetime,
    ) -> AssistantResult:
        return await self._result(seller_id, campaign_id, "inspect_metrics", "text")

    async def list_recommendations(self, *, seller_id: UUID, campaign_id: UUID) -> AssistantResult:
        return await self._result(
            seller_id, campaign_id, "list_recommendations", "recommendation_ready"
        )

    async def start_proposal(
        self, *, seller_id: UUID, command: GenerateAiProposalCommand, now: datetime
    ) -> AssistantResult:
        self.proposal_commands.append(command)
        return await self._result(seller_id, None, "start_proposal", "proposal_ready")
