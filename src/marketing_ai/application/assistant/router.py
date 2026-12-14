"""Typed intent allowlist over existing application capabilities.

Text and history never select tools or grant permissions. API composes the narrow
actions port; assistant security and semantic evaluations exercise this boundary.
"""

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from typing import Protocol
from uuid import UUID

from marketing_ai.application.proposals.generate_ai_proposal import GenerateAiProposalCommand
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.identity.permissions import Permission
from marketing_ai.domain.identity.principal import Principal


class AssistantIntent(StrEnum):
    EXPLAIN_CAMPAIGN = "explain_campaign"
    START_PROPOSAL = "start_proposal"
    INSPECT_METRICS = "inspect_metrics"
    LIST_RECOMMENDATIONS = "list_recommendations"


@dataclass(frozen=True)
class AssistantCommand:
    intent: AssistantIntent
    text: str
    campaign_id: UUID | None = None
    date_start: date | None = None
    date_end: date | None = None
    proposal: GenerateAiProposalCommand | None = None


@dataclass(frozen=True)
class AssistantResult:
    event: str
    display: str
    data: dict[str, object]
    input_tokens: int = 0
    output_tokens: int = 0
    cost_centimes: int = 0


class AssistantActions(Protocol):
    async def explain_campaign(self, *, seller_id: UUID, campaign_id: UUID) -> AssistantResult: ...
    async def inspect_metrics(
        self, *, seller_id: UUID, campaign_id: UUID, date_start: date, date_end: date, now: datetime
    ) -> AssistantResult: ...
    async def list_recommendations(
        self, *, seller_id: UUID, campaign_id: UUID
    ) -> AssistantResult: ...
    async def start_proposal(
        self, *, seller_id: UUID, command: GenerateAiProposalCommand, now: datetime
    ) -> AssistantResult: ...


class AssistantIntentRouter:
    def __init__(self, actions: AssistantActions) -> None:
        self.actions = actions

    @staticmethod
    def authorize(principal: Principal, command: AssistantCommand) -> None:
        if not isinstance(command.intent, AssistantIntent):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        if not principal.has_permission(Permission.ADS_READ) or (
            command.intent is AssistantIntent.START_PROPOSAL
            and not principal.has_permission(Permission.ADS_MANAGE)
        ):
            raise ApplicationError(ErrorCode.FORBIDDEN)
        if command.intent is AssistantIntent.START_PROPOSAL:
            if command.proposal is None or any(
                value is not None
                for value in (command.campaign_id, command.date_start, command.date_end)
            ):
                raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        elif command.campaign_id is None or command.proposal is not None:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        elif command.intent is AssistantIntent.INSPECT_METRICS:
            if (
                command.date_start is None
                or command.date_end is None
                or command.date_start >= command.date_end
            ):
                raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        elif command.date_start is not None or command.date_end is not None:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)

    async def execute(
        self, *, principal: Principal, command: AssistantCommand, now: datetime
    ) -> AssistantResult:
        self.authorize(principal, command)
        if command.intent is AssistantIntent.START_PROPOSAL:
            assert command.proposal is not None
            return await self.actions.start_proposal(
                seller_id=principal.seller_id, command=command.proposal, now=now
            )
        assert command.campaign_id is not None
        if command.intent is AssistantIntent.EXPLAIN_CAMPAIGN:
            return await self.actions.explain_campaign(
                seller_id=principal.seller_id, campaign_id=command.campaign_id
            )
        if command.intent is AssistantIntent.LIST_RECOMMENDATIONS:
            return await self.actions.list_recommendations(
                seller_id=principal.seller_id, campaign_id=command.campaign_id
            )
        assert command.date_start is not None and command.date_end is not None
        return await self.actions.inspect_metrics(
            seller_id=principal.seller_id,
            campaign_id=command.campaign_id,
            date_start=command.date_start,
            date_end=command.date_end,
            now=now,
        )
