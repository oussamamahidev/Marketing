"""Authenticated seller-scoped campaign-proposal HTTP handlers."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Annotated, cast
from uuid import UUID

import httpx2
from fastapi import APIRouter, Depends, Header, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.ai.graphs.campaign_creation import CampaignCreationGraph, GraphLimits
from marketing_ai.ai.nodes.load_context import AuthorizedContextLoader
from marketing_ai.api.dependencies import (
    get_authenticated_principal,
    get_seller_context,
    get_session,
    get_settings,
    require_permission,
)
from marketing_ai.api.schemas.approvals import ApprovalDecisionBody, ApprovalOut
from marketing_ai.api.schemas.campaign_proposals import (
    AiCampaignProposalOut,
    CampaignProposalOut,
    CreateCampaignProposalBody,
    GenerateAiCampaignProposalBody,
)
from marketing_ai.api.schemas.executions import CampaignExecutionOut
from marketing_ai.application.audit.service import AuditService
from marketing_ai.application.campaigns.publish import PublishCampaign
from marketing_ai.application.proposals.create_draft import (
    CreateDraft,
    CreateDraftCommand,
    DraftProposalLimits,
    DraftReferenceValidator,
)
from marketing_ai.application.proposals.decide_approval import DecideApproval
from marketing_ai.application.proposals.generate_ai_proposal import (
    AiGenerationLimits,
    GenerateAiProposal,
    GenerateAiProposalCommand,
)
from marketing_ai.application.proposals.get_draft import GetDraft
from marketing_ai.application.proposals.list_drafts import ListDrafts, ProposalPagination
from marketing_ai.application.proposals.reference_validation import DraftReferences
from marketing_ai.application.proposals.request_approval import (
    ApprovalContextLoader,
    ProposalApprovalPolicy,
    RequestApproval,
)
from marketing_ai.core.config import ConfigurationError, Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.meta_gateway import MetaAdsGateway
from marketing_ai.domain.advertising.policies import AdvertisingPolicyConfig
from marketing_ai.domain.advertising.value_objects import Money
from marketing_ai.domain.identity.permissions import Permission
from marketing_ai.domain.identity.principal import Principal, SellerContext
from marketing_ai.infrastructure.database.metrics import (
    APPROVAL_DECISIONS,
    APPROVAL_REQUESTS,
    PUBLICATION_ATTEMPTS,
)
from marketing_ai.infrastructure.database.repositories.approvals import ApprovalRepository
from marketing_ai.infrastructure.database.repositories.audit import (
    AuditRepository,
    ControlRepository,
)
from marketing_ai.infrastructure.database.repositories.campaign_drafts import (
    CampaignDraftRepository,
)
from marketing_ai.infrastructure.database.repositories.executions import ExecutionRepository
from marketing_ai.infrastructure.database.repositories.idempotency import IdempotencyRepository
from marketing_ai.infrastructure.database.repositories.meta_connections import (
    MetaConnectionRepository,
)
from marketing_ai.infrastructure.integrations.catalog.client import CatalogClient
from marketing_ai.infrastructure.integrations.content_hub.client import ContentHubClient
from marketing_ai.infrastructure.llm.provider import StructuredLlmProvider

router = APIRouter(prefix="/api/v1/campaign-proposals", tags=["campaign-proposals"])


def _proposal_limits(settings: Settings) -> DraftProposalLimits:
    return DraftProposalLimits(
        minimum_daily_budget_centimes=settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
        maximum_daily_budget_centimes=settings.money_centimes("MAX_DAILY_BUDGET_MAD"),
        maximum_instruction_chars=settings.MAX_SELLER_INSTRUCTION_CHARS,
    )


def _pagination(settings: Settings) -> ProposalPagination:
    return ProposalPagination(
        default_page_size=settings.DEFAULT_PAGE_SIZE,
        maximum_page_size=settings.MAX_PAGE_SIZE,
    )


def _advertising_policy(settings: Settings) -> AdvertisingPolicyConfig:
    currency = settings.PLATFORM_CURRENCY
    return AdvertisingPolicyConfig(
        PLATFORM_CURRENCY=currency,
        MIN_DAILY_BUDGET_MAD=Money.from_decimal(settings.MIN_DAILY_BUDGET_MAD, currency),
        MAX_DAILY_BUDGET_MAD=Money.from_decimal(settings.MAX_DAILY_BUDGET_MAD, currency),
        MAX_DAILY_BUDGET_PER_SELLER_MAD=Money.from_decimal(
            settings.MAX_DAILY_BUDGET_PER_SELLER_MAD, currency
        ),
        MIN_STOCK_UNITS_TO_ADVERTISE=settings.MIN_STOCK_UNITS_TO_ADVERTISE,
        MIN_GROSS_MARGIN_PCT=settings.MIN_GROSS_MARGIN_PCT,
        MAX_ACCEPTABLE_CANCELLATION_RATE_PCT=settings.MAX_ACCEPTABLE_CANCELLATION_RATE_PCT,
        MAX_ACCEPTABLE_RETURN_RATE_PCT=settings.MAX_ACCEPTABLE_RETURN_RATE_PCT,
        MIN_ORDERS_FOR_RATE_CONFIDENCE=settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
        APPROVAL_PAYLOAD_TTL_MINUTES=settings.APPROVAL_PAYLOAD_TTL_MINUTES,
    )


async def get_draft_references(
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AsyncIterator[DraftReferenceValidator]:
    try:
        async with httpx2.AsyncClient() as http_client:
            yield DraftReferences(
                catalog=CatalogClient.from_settings(settings=settings, http_client=http_client),
                content_hub=ContentHubClient.from_settings(
                    settings=settings, http_client=http_client
                ),
                ad_accounts=MetaConnectionRepository(session),
                platform_currency=settings.PLATFORM_CURRENCY,
            )
    except ConfigurationError:
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None


async def create_service(
    session: Annotated[AsyncSession, Depends(get_session)],
    references: Annotated[DraftReferenceValidator, Depends(get_draft_references)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CreateDraft:
    return CreateDraft(
        repository=CampaignDraftRepository(session),
        references=references,
        limits=_proposal_limits(settings),
    )


async def get_ai_generate_service(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
    references: Annotated[DraftReferenceValidator, Depends(get_draft_references)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> GenerateAiProposal:
    return compose_ai_generate_service(
        session,
        references,
        settings,
        getattr(request.app.state, "llm_provider", None),
        getattr(request.app.state, "ai_context_loader", None),
    )


def compose_ai_generate_service(
    session: AsyncSession,
    references: DraftReferenceValidator,
    settings: Settings,
    provider: object,
    loader: object,
) -> GenerateAiProposal:
    """Reuse P10 composition without retaining an authenticated HTTP request."""
    if not callable(getattr(provider, "generate", None)) or not callable(
        getattr(loader, "load", None)
    ):
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)
    graph = CampaignCreationGraph(
        loader=cast(AuthorizedContextLoader, loader),
        provider=cast(StructuredLlmProvider, provider),
        limits=GraphLimits(
            settings.MAX_GRAPH_STEPS,
            settings.MAX_STRUCTURED_OUTPUT_RETRIES,
            settings.LLM_REQUEST_TIMEOUT_SECONDS,
            settings.MAX_INPUT_TOKENS_PER_RUN,
            settings.MAX_OUTPUT_TOKENS_PER_RUN,
        ),
        eligibility_policy=_advertising_policy(settings),
    )
    return GenerateAiProposal(
        repository=CampaignDraftRepository(session),
        references=references,
        graph=graph,
        limits=AiGenerationLimits(
            settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
            settings.money_centimes("MAX_DAILY_BUDGET_MAD"),
            settings.MAX_SELLER_INSTRUCTION_CHARS,
            settings.MAX_AI_PROPOSALS_PER_SELLER_PER_DAY,
            settings.money_centimes("MAX_LLM_COST_PER_SELLER_PER_DAY_MAD"),
        ),
    )


def _approval_policy(
    *,
    request: Request,
    session: AsyncSession,
    references: DraftReferenceValidator,
    settings: Settings,
) -> ProposalApprovalPolicy:
    loader = getattr(request.app.state, "ai_context_loader", None)
    if not callable(getattr(loader, "load", None)):
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)
    return ProposalApprovalPolicy(
        proposals=CampaignDraftRepository(session),
        references=references,
        context_loader=cast(ApprovalContextLoader, loader),
        config=_advertising_policy(settings),
    )


async def request_approval_service(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
    references: Annotated[DraftReferenceValidator, Depends(get_draft_references)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> RequestApproval:
    return RequestApproval(
        proposals=CampaignDraftRepository(session),
        approvals=ApprovalRepository(session),
        policy=_approval_policy(
            request=request, session=session, references=references, settings=settings
        ),
    )


async def decide_approval_service(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
    references: Annotated[DraftReferenceValidator, Depends(get_draft_references)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> DecideApproval:
    return DecideApproval(
        proposals=CampaignDraftRepository(session),
        approvals=ApprovalRepository(session),
        policy=_approval_policy(
            request=request, session=session, references=references, settings=settings
        ),
        audit=AuditService(AuditRepository(session)),
        request_id=UUID(request.state.request_id),
    )


async def publish_service(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
    references: Annotated[DraftReferenceValidator, Depends(get_draft_references)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> PublishCampaign:
    gateway = getattr(request.app.state, "meta_ads_gateway", None)
    if not callable(getattr(gateway, "create_paused_campaign", None)):
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)
    return PublishCampaign(
        drafts=CampaignDraftRepository(session),
        approvals=ApprovalRepository(session),
        executions=ExecutionRepository(session),
        idempotency=IdempotencyRepository(session),
        connections=MetaConnectionRepository(session),
        policy=_approval_policy(
            request=request, session=session, references=references, settings=settings
        ),
        gateway=cast(MetaAdsGateway, gateway),
        idempotency_ttl_hours=settings.IDEMPOTENCY_KEY_TTL_HOURS,
        writes=ControlRepository(session, settings.DATABASE_READINESS_TIMEOUT_SECONDS),
    )


def execution_output(value: object) -> CampaignExecutionOut:
    return CampaignExecutionOut.model_validate(
        {
            "execution_id": getattr(value, "execution_id"),
            "draft_id": getattr(value, "campaign_id"),
            "approval_id": getattr(value, "approval_id"),
            "status": getattr(getattr(value, "status"), "value", getattr(value, "status")),
            "requested_at": getattr(value, "requested_at"),
            "updated_at": getattr(value, "updated_at"),
            "external_campaign_id": getattr(value, "external_campaign_id"),
            "external_ad_set_id": getattr(value, "external_ad_set_id"),
            "external_creative_id": getattr(value, "external_creative_id"),
            "external_ad_id": getattr(value, "external_ad_id"),
            "external_status": getattr(value, "external_status"),
            "failure_code": getattr(value, "failure_code"),
        }
    )


def approval_output(value: object) -> ApprovalOut:
    return ApprovalOut.model_validate(
        {
            "approval_id": getattr(value, "approval_id"),
            "draft_id": getattr(value, "campaign_id"),
            "proposal_version": getattr(value, "proposal_version"),
            "payload_hash": getattr(getattr(value, "payload_hash"), "digest"),
            "status": getattr(value, "status").value,
            "requested_by": getattr(value, "requested_by"),
            "requested_at": getattr(value, "requested_at"),
            "expires_at": getattr(value, "expires_at"),
            "decided_by": getattr(value, "decided_by"),
            "decided_at": getattr(value, "decided_at"),
        }
    )


async def get_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> GetDraft:
    return GetDraft(CampaignDraftRepository(session))


async def list_service(
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ListDrafts:
    return ListDrafts(CampaignDraftRepository(session), _pagination(settings))


def output(value: object) -> CampaignProposalOut:
    return CampaignProposalOut.model_validate(value, from_attributes=True)


@router.post("", response_model=CampaignProposalOut, status_code=status.HTTP_201_CREATED)
async def create(
    body: CreateCampaignProposalBody,
    context: Annotated[SellerContext, Depends(get_seller_context)],
    _: Annotated[object, Depends(require_permission(Permission.ADS_MANAGE))],
    service: Annotated[CreateDraft, Depends(create_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
    response: Response,
    idempotency_key: Annotated[
        str | None, Header(alias="Idempotency-Key", min_length=1, max_length=255)
    ] = None,
) -> CampaignProposalOut:
    result = await service.execute(
        seller_id=context.seller_id,
        command=CreateDraftCommand(**body.model_dump(), idempotency_key=idempotency_key),
        now=datetime.now(UTC),
    )
    await session.commit()
    if not result.created:
        response.status_code = status.HTTP_200_OK
    return output(result.draft)


@router.post("/generate", response_model=AiCampaignProposalOut, status_code=status.HTTP_201_CREATED)
async def generate(
    body: GenerateAiCampaignProposalBody,
    context: Annotated[SellerContext, Depends(get_seller_context)],
    _: Annotated[object, Depends(require_permission(Permission.ADS_MANAGE))],
    service: Annotated[GenerateAiProposal, Depends(get_ai_generate_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
    response: Response,
    idempotency_key: Annotated[
        str | None, Header(alias="Idempotency-Key", min_length=1, max_length=255)
    ] = None,
) -> AiCampaignProposalOut:
    result = await service.execute(
        seller_id=context.seller_id,
        command=GenerateAiProposalCommand(**body.model_dump(), idempotency_key=idempotency_key),
        now=datetime.now(UTC),
    )
    await session.commit()
    if not result.created:
        response.status_code = status.HTTP_200_OK
    return AiCampaignProposalOut.model_validate(result.draft, from_attributes=True)


@router.post(
    "/{draft_id}/approvals", response_model=ApprovalOut, status_code=status.HTTP_201_CREATED
)
async def request_approval(
    draft_id: UUID,
    context: Annotated[SellerContext, Depends(get_seller_context)],
    principal: Annotated[Principal, Depends(get_authenticated_principal)],
    _: Annotated[object, Depends(require_permission(Permission.ADS_MANAGE))],
    service: Annotated[RequestApproval, Depends(request_approval_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
    response: Response,
) -> ApprovalOut:
    try:
        result = await service.execute(
            seller_id=context.seller_id,
            actor_id=principal.user_id,
            draft_id=draft_id,
            now=datetime.now(UTC),
        )
    except ApplicationError:
        APPROVAL_REQUESTS.labels("failure").inc()
        raise
    APPROVAL_REQUESTS.labels("created" if result.created else "replayed").inc()
    await session.commit()
    if not result.created:
        response.status_code = status.HTTP_200_OK
    return approval_output(result.approval)


@router.post("/{draft_id}/approvals/{approval_id}/decision", response_model=ApprovalOut)
async def decide_approval(
    draft_id: UUID,
    approval_id: UUID,
    body: ApprovalDecisionBody,
    context: Annotated[SellerContext, Depends(get_seller_context)],
    principal: Annotated[Principal, Depends(get_authenticated_principal)],
    _: Annotated[object, Depends(require_permission(Permission.ADS_APPROVE))],
    service: Annotated[DecideApproval, Depends(decide_approval_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ApprovalOut:
    try:
        result = await service.execute(
            seller_id=context.seller_id,
            actor_id=principal.user_id,
            draft_id=draft_id,
            approval_id=approval_id,
            approved=body.decision == "APPROVE",
            now=datetime.now(UTC),
        )
    except ApplicationError:
        APPROVAL_DECISIONS.labels("failure").inc()
        raise
    APPROVAL_DECISIONS.labels("changed" if result.changed else "replayed").inc()
    await session.commit()
    return approval_output(result.approval)


@router.post(
    "/{draft_id}/publish",
    response_model=CampaignExecutionOut,
    status_code=status.HTTP_201_CREATED,
)
async def publish(
    draft_id: UUID,
    context: Annotated[SellerContext, Depends(get_seller_context)],
    principal: Annotated[Principal, Depends(get_authenticated_principal)],
    _: Annotated[object, Depends(require_permission(Permission.ADS_MANAGE))],
    service: Annotated[PublishCampaign, Depends(publish_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
    response: Response,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=255)],
) -> CampaignExecutionOut:
    now = datetime.now(UTC)
    outcome = "failure"
    try:
        preparation = await service.prepare(
            seller_id=context.seller_id,
            actor_id=principal.user_id,
            draft_id=draft_id,
            idempotency_key=idempotency_key,
            now=now,
        )
        await session.commit()
        if not preparation.created:
            response.status_code = status.HTTP_200_OK
            output = execution_output(preparation.execution)
            outcome = "replayed"
            return output
        claim = await service.claim(
            seller_id=context.seller_id, execution_id=preparation.execution.execution_id, now=now
        )
        await session.commit()
        if not claim.claimed:
            response.status_code = status.HTTP_202_ACCEPTED
            output = execution_output(claim.execution)
            outcome = "already_claimed"
            return output
        result = await service.dispatch(
            seller_id=context.seller_id, execution_id=claim.execution.execution_id, now=now
        )
        await session.commit()
        result_status = getattr(getattr(result, "status"), "value", getattr(result, "status"))
        if result_status != "PUBLISHED":
            response.status_code = status.HTTP_202_ACCEPTED
        output = execution_output(result)
        outcome = str(result_status).lower()
        return output
    finally:
        # One observation per request, including claim/dispatch/final-commit failures.
        # This metric never turns an unknown external result into a safe write retry.
        PUBLICATION_ATTEMPTS.labels(outcome).inc()


@router.get("/{draft_id}", response_model=CampaignProposalOut)
async def get(
    draft_id: UUID,
    context: Annotated[SellerContext, Depends(get_seller_context)],
    _: Annotated[object, Depends(require_permission(Permission.ADS_READ))],
    service: Annotated[GetDraft, Depends(get_service)],
) -> CampaignProposalOut:
    return output(await service.execute(seller_id=context.seller_id, draft_id=draft_id))


@router.get("", response_model=tuple[CampaignProposalOut, ...])
async def list(
    context: Annotated[SellerContext, Depends(get_seller_context)],
    _: Annotated[object, Depends(require_permission(Permission.ADS_READ))],
    service: Annotated[ListDrafts, Depends(list_service)],
    after: UUID | None = None,
    limit: int | None = None,
) -> tuple[CampaignProposalOut, ...]:
    return tuple(
        output(value)
        for value in await service.execute(seller_id=context.seller_id, after=after, limit=limit)
    )
