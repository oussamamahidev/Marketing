"""Authorize assistant HTTP, compose existing application capabilities and frame SSE.

Routes own no financial policy or tool selection. Sessions outlive neither their
unit of work nor background dispatch; disconnect cannot cancel committed work.
"""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import UTC, date, datetime
from typing import Annotated, cast
from uuid import UUID

from fastapi import APIRouter, Depends, FastAPI, Header, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.types import Receive, Scope, Send

from marketing_ai.api.dependencies import (
    get_authenticated_principal,
    get_settings,
    require_permission,
)
from marketing_ai.api.error_handlers import ERRORS
from marketing_ai.api.schemas.analytics import analytics_output
from marketing_ai.api.schemas.assistant import AssistantEvent, SendMessageBody
from marketing_ai.api.v1.analytics import limits as analytics_limits
from marketing_ai.api.v1.campaign_proposals import compose_ai_generate_service, get_draft_references
from marketing_ai.api.v1.recommendations import analysis_limits
from marketing_ai.application.analytics.metrics import AnalyticsWindow, GetCampaignAnalytics
from marketing_ai.application.assistant.contracts import (
    AssistantLimits,
    AssistantOperation,
    AssistantUnitOfWork,
    ThreadView,
)
from marketing_ai.application.assistant.get_thread import GetThread
from marketing_ai.application.assistant.router import AssistantIntentRouter, AssistantResult
from marketing_ai.application.assistant.send_message import SendMessage
from marketing_ai.application.campaigns.get_campaign import GetCampaign
from marketing_ai.application.proposals.generate_ai_proposal import GenerateAiProposalCommand
from marketing_ai.application.recommendations.list_recommendations import ListRecommendations
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.identity.permissions import Permission
from marketing_ai.domain.identity.principal import Principal
from marketing_ai.infrastructure.database.repositories.analytics import CampaignAnalyticsRepository
from marketing_ai.infrastructure.database.repositories.assistant import AssistantRepository
from marketing_ai.infrastructure.database.repositories.campaigns import CampaignReadModelRepository
from marketing_ai.infrastructure.database.repositories.recommendations import (
    CampaignRecommendationRepository,
)
from marketing_ai.infrastructure.database.session import Database

router = APIRouter(
    prefix="/api/v1/assistant",
    tags=["assistant"],
    dependencies=[Depends(require_permission(Permission.ADS_READ))],
)


class BoundedSseResponse(StreamingResponse):
    """Bound total transport lifetime, including a slow client send."""

    def __init__(
        self, content: AsyncIterator[str], *, duration: int, headers: dict[str, str]
    ) -> None:
        super().__init__(content, media_type="text/event-stream", headers=headers)
        self.duration = duration

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        try:
            async with asyncio.timeout(self.duration):
                await super().__call__(scope, receive, send)
        except TimeoutError:
            # The connection may end before done. The durable receipt remains pollable.
            return


def assistant_limits(settings: Settings) -> AssistantLimits:
    return AssistantLimits(
        settings.MAX_PAGE_SIZE,
        settings.IDEMPOTENCY_KEY_TTL_HOURS,
        settings.MAX_SELLER_INSTRUCTION_CHARS,
        settings.MAX_INPUT_TOKENS_PER_RUN,
        settings.MAX_OUTPUT_TOKENS_PER_RUN,
        settings.RATE_LIMIT_AI_ENDPOINTS_PER_MINUTE,
        settings.RATE_LIMIT_AUTHENTICATED_PER_MINUTE,
        settings.MAX_AI_PROPOSALS_PER_SELLER_PER_DAY,
        settings.money_centimes("MAX_LLM_COST_PER_SELLER_PER_DAY_MAD"),
        settings.SSE_MAX_STREAM_DURATION_SECONDS,
    )


class ComposedAssistantActions:
    """Fixed use-case adapter at the HTTP composition boundary, with no Meta writes."""

    def __init__(self, app: FastAPI, database: Database, settings: Settings) -> None:
        self.app, self.database, self.settings = app, database, settings

    async def explain_campaign(self, *, seller_id: UUID, campaign_id: UUID) -> AssistantResult:
        async with self.database.session() as session:
            view = await GetCampaign(CampaignReadModelRepository(session)).execute(
                seller_id=seller_id, campaign_id=campaign_id
            )
        data = cast(dict[str, object], jsonable_encoder(asdict(view)))
        return AssistantResult(
            "text",
            f"Campaign status: {view.status.value}. Status changes and publication require their explicit authorized workflows.",
            data,
        )

    async def inspect_metrics(
        self, *, seller_id: UUID, campaign_id: UUID, date_start: date, date_end: date, now: datetime
    ) -> AssistantResult:
        async with self.database.session() as session:
            result = await GetCampaignAnalytics(
                CampaignAnalyticsRepository(session), analytics_limits(self.settings)
            ).execute(
                seller_id=seller_id,
                campaign_id=campaign_id,
                window=AnalyticsWindow(date_start, date_end),
                now=now,
            )
        return AssistantResult(
            "text",
            "Persisted advertising and commerce metrics include their completeness and uncertainty. Meta conversions are informational.",
            analytics_output(result).model_dump(mode="json"),
        )

    async def list_recommendations(self, *, seller_id: UUID, campaign_id: UUID) -> AssistantResult:
        async with self.database.session() as session:
            page = await ListRecommendations(
                CampaignRecommendationRepository(session), analysis_limits(self.settings)
            ).execute(seller_id=seller_id, campaign_id=campaign_id)
        # Display a bounded summary; full advice remains in the P17 resource.
        items = [
            {
                "run_id": str(row.run_id),
                "status": row.status,
                "signal": None if row.diagnosis is None else row.diagnosis.signal.value,
            }
            for row in page.items
        ]
        return AssistantResult(
            "recommendation_ready",
            "These are advisory results. Sensitive recommendations require the explicit approval workflow.",
            {
                "items": items,
                "next_cursor": None if page.next_cursor is None else str(page.next_cursor),
            },
        )

    async def start_proposal(
        self, *, seller_id: UUID, command: GenerateAiProposalCommand, now: datetime
    ) -> AssistantResult:
        async with self.database.session() as session:
            async for references in get_draft_references(session, self.settings):
                service = compose_ai_generate_service(
                    session,
                    references,
                    self.settings,
                    getattr(self.app.state, "llm_provider", None),
                    getattr(self.app.state, "ai_context_loader", None),
                )
                result = await service.execute(seller_id=seller_id, command=command, now=now)
                await session.commit()
        draft = result.draft
        return AssistantResult(
            "proposal_ready",
            "An unpublished campaign proposal is ready for review. Request and decide approval through the explicit approval endpoints.",
            {
                "draft_id": str(draft.draft_id),
                "status": draft.status,
                "version": draft.version,
                "proposal": draft.ai_proposal,
            },
            draft.ai_input_tokens or 0,
            draft.ai_output_tokens or 0,
            draft.ai_estimated_cost_centimes or 0,
        )


async def get_assistant_sender(
    request: Request, settings: Annotated[Settings, Depends(get_settings)]
) -> SendMessage:
    existing = getattr(request.app.state, "assistant_sender", None)
    if isinstance(existing, SendMessage):
        return existing
    database = getattr(request.app.state, "database", None)
    if not isinstance(database, Database):
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)

    @asynccontextmanager
    async def store() -> AsyncIterator[AssistantUnitOfWork]:
        async with database.session() as session:
            yield AssistantUnitOfWork(AssistantRepository(session), session)

    sender = SendMessage(
        store,
        AssistantIntentRouter(ComposedAssistantActions(request.app, database, settings)),
        assistant_limits(settings),
    )
    request.app.state.assistant_sender = sender
    return sender


async def get_thread_service(
    sender: Annotated[SendMessage, Depends(get_assistant_sender)],
) -> GetThread:
    return GetThread(sender.store, sender.limits)


def frame(
    kind: str,
    operation: AssistantOperation,
    request_id: UUID,
    data: dict[str, object],
    sequence: int,
) -> str:
    event = AssistantEvent.model_validate(
        {
            "type": kind,
            "operation_id": operation.operation_id,
            "request_id": request_id,
            "data": data,
        }
    )
    return f"id: {operation.operation_id}:{sequence}\nevent: {kind}\ndata: {event.model_dump_json()}\n\n"


async def events(
    operation: AssistantOperation,
    task: asyncio.Task[AssistantOperation] | None,
    request_id: UUID,
    duration: int,
) -> AsyncIterator[str]:
    yield frame("status", operation, request_id, {"status": operation.status}, 0)
    try:
        if task is not None:
            async with asyncio.timeout(duration):
                operation = await asyncio.shield(task)
        if operation.status == "FAILED":
            code = ErrorCode(operation.failure_code or ErrorCode.INTERNAL_ERROR)
            yield frame(
                "error",
                operation,
                request_id,
                {
                    "error": {"code": code.value, "message": ERRORS[code][1], "details": []},
                    "request_id": str(request_id),
                },
                1,
            )
        elif operation.result is not None:
            yield frame(str(operation.result["event"]), operation, request_id, operation.result, 1)
    except TimeoutError:
        # This is a stream deadline, not proof that the committed operation failed.
        yield frame(
            "status", operation, request_id, {"status": "RUNNING", "poll_required": True}, 1
        )
    except Exception:
        yield frame(
            "error",
            operation,
            request_id,
            {
                "error": {
                    "code": ErrorCode.DEPENDENCY_UNAVAILABLE.value,
                    "message": ERRORS[ErrorCode.DEPENDENCY_UNAVAILABLE][1],
                    "details": [],
                },
                "request_id": str(request_id),
            },
            1,
        )
    yield frame(
        "done",
        operation,
        request_id,
        {"status": operation.status, "poll_required": operation.status == "RUNNING"},
        2,
    )


@router.post("/threads", status_code=201)
async def create_thread(
    principal: Annotated[Principal, Depends(get_authenticated_principal)],
    service: Annotated[GetThread, Depends(get_thread_service)],
) -> dict[str, object]:
    try:
        return asdict(await service.create(seller_id=principal.seller_id, now=datetime.now(UTC)))
    except SQLAlchemyError:
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None


@router.get("/threads/{thread_id}")
async def get_thread(
    thread_id: UUID,
    principal: Annotated[Principal, Depends(get_authenticated_principal)],
    service: Annotated[GetThread, Depends(get_thread_service)],
) -> ThreadView:
    try:
        return await service.execute(
            seller_id=principal.seller_id, thread_id=thread_id, now=datetime.now(UTC)
        )
    except SQLAlchemyError:
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None


@router.get("/threads/{thread_id}/operations/{operation_id}")
async def get_operation(
    thread_id: UUID,
    operation_id: UUID,
    principal: Annotated[Principal, Depends(get_authenticated_principal)],
    service: Annotated[GetThread, Depends(get_thread_service)],
) -> AssistantOperation:
    try:
        return await service.operation(
            seller_id=principal.seller_id,
            thread_id=thread_id,
            operation_id=operation_id,
            now=datetime.now(UTC),
        )
    except SQLAlchemyError:
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None


@router.post("/threads/{thread_id}/messages", response_class=StreamingResponse)
async def send_message(
    thread_id: UUID,
    body: SendMessageBody,
    request: Request,
    principal: Annotated[Principal, Depends(get_authenticated_principal)],
    service: Annotated[SendMessage, Depends(get_assistant_sender)],
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=255)],
) -> StreamingResponse:
    try:
        operation, task = await service.prepare(
            principal=principal,
            thread_id=thread_id,
            command=body.command(),
            key=idempotency_key,
            now=datetime.now(UTC),
        )
    except SQLAlchemyError:
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
    return BoundedSseResponse(
        events(operation, task, UUID(request.state.request_id), service.limits.stream_seconds),
        duration=service.limits.stream_seconds,
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
            "X-Assistant-Operation-ID": str(operation.operation_id),
        },
    )
