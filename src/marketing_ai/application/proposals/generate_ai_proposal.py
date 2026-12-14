"""Coordinate one bounded AI strategy run; the result remains an unpublished draft."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID, uuid4

from marketing_ai.ai.graphs.campaign_creation import CampaignCreationGraph
from marketing_ai.ai.schemas import CampaignProposal
from marketing_ai.application.proposals.create_draft import DraftReferenceValidator
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.core.telemetry import traced
from marketing_ai.domain.advertising.enums import CampaignObjective
from marketing_ai.domain.advertising.repositories import (
    CampaignProposalCreation,
    CampaignProposalRepository,
    NewCampaignProposal,
)
from marketing_ai.infrastructure.llm.provider import LlmResponse


class AiProposalRepository(CampaignProposalRepository, Protocol):
    async def ai_usage_for_day(self, *, seller_id: UUID, now: datetime) -> tuple[int, int]: ...


@dataclass(frozen=True)
class AiGenerationLimits:
    minimum_daily_budget_centimes: int
    maximum_daily_budget_centimes: int
    maximum_instruction_chars: int
    maximum_proposals_per_day: int
    maximum_cost_centimes_per_day: int

    def __post_init__(self) -> None:
        values = (
            self.minimum_daily_budget_centimes,
            self.maximum_daily_budget_centimes,
            self.maximum_instruction_chars,
            self.maximum_proposals_per_day,
            self.maximum_cost_centimes_per_day,
        )
        if any(
            isinstance(value, bool) or not isinstance(value, int) or value <= 0 for value in values
        ):
            raise ValueError("AI generation limits must be positive integers")
        if self.minimum_daily_budget_centimes > self.maximum_daily_budget_centimes:
            raise ValueError("AI generation budget limits must be ordered")


@dataclass(frozen=True)
class GenerateAiProposalCommand:
    product_id: UUID
    creative_id: UUID
    ad_account_id: str
    objective: CampaignObjective
    daily_budget_centimes: int
    locations: tuple[str, ...]
    instructions: str
    idempotency_key: str | None = None


@dataclass(frozen=True)
class _GraphCommand:
    seller_id: UUID
    product_id: UUID
    creative_id: UUID
    objective: CampaignObjective
    daily_budget_centimes: int
    locations: tuple[str, ...]
    instructions: str


def _digest(command: GenerateAiProposalCommand) -> str:
    payload = {
        "product_id": str(command.product_id),
        "creative_id": str(command.creative_id),
        "ad_account_id": command.ad_account_id,
        "objective": command.objective.value,
        "daily_budget_centimes": command.daily_budget_centimes,
        "locations": command.locations,
        "instructions": command.instructions,
    }
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


class GenerateAiProposal:
    def __init__(
        self,
        *,
        repository: AiProposalRepository,
        references: DraftReferenceValidator,
        graph: CampaignCreationGraph,
        limits: AiGenerationLimits,
    ) -> None:
        self._repository = repository
        self._references = references
        self._graph = graph
        self._limits = limits

    @traced("application.propose")
    async def execute(
        self, *, seller_id: UUID, command: GenerateAiProposalCommand, now: datetime
    ) -> CampaignProposalCreation:
        if not self._valid(seller_id=seller_id, command=command, now=now):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        digest = _digest(command)
        if command.idempotency_key is not None:
            existing = await self._repository.by_idempotency_key(
                seller_id=seller_id, key=command.idempotency_key
            )
            if existing is not None:
                if existing.payload_digest == digest:
                    return CampaignProposalCreation(draft=existing, created=False)
                raise ApplicationError(ErrorCode.STATE_CONFLICT)
        count, spent = await self._repository.ai_usage_for_day(seller_id=seller_id, now=now)
        if count >= self._limits.maximum_proposals_per_day:
            raise ApplicationError(ErrorCode.RATE_LIMITED)
        if spent >= self._limits.maximum_cost_centimes_per_day:
            raise ApplicationError(ErrorCode.AI_BUDGET_EXCEEDED)
        await self._references.validate(
            seller_id=seller_id,
            product_id=command.product_id,
            creative_id=command.creative_id,
            ad_account_id=command.ad_account_id,
        )
        state = await self._graph.run(
            _GraphCommand(
                seller_id=seller_id,
                product_id=command.product_id,
                creative_id=command.creative_id,
                objective=command.objective,
                daily_budget_centimes=command.daily_budget_centimes,
                locations=command.locations,
                instructions=command.instructions,
            )
        )
        error_code = state.get("error_code")
        if error_code is not None:
            raise ApplicationError(ErrorCode(error_code))
        proposal, response = state.get("proposal"), state.get("response")
        if not isinstance(proposal, CampaignProposal) or not isinstance(response, LlmResponse):
            raise ApplicationError(ErrorCode.INVALID_AI_OUTPUT)
        if spent + response.estimated_cost_centimes > self._limits.maximum_cost_centimes_per_day:
            raise ApplicationError(ErrorCode.AI_BUDGET_EXCEEDED)
        result = await self._repository.create(
            NewCampaignProposal(
                draft_id=uuid4(),
                seller_id=seller_id,
                product_id=command.product_id,
                creative_id=command.creative_id,
                ad_account_id=command.ad_account_id,
                goal=proposal.objective.value,
                budget_centimes=proposal.daily_budget_centimes,
                instructions=command.instructions,
                status="DRAFT",
                version=1,
                payload_digest=digest,
                idempotency_key=command.idempotency_key,
                created_at=now,
                updated_at=now,
                ai_proposal=proposal.model_dump(mode="json"),
                ai_prompt_version=proposal.prompt_version,
                ai_model_version=proposal.model_version,
                ai_input_tokens=response.input_tokens,
                ai_output_tokens=response.output_tokens,
                ai_estimated_cost_centimes=response.estimated_cost_centimes,
                ai_generated_at=now,
            )
        )
        if not result.created:
            if result.draft.payload_digest == digest:
                return CampaignProposalCreation(draft=result.draft, created=False)
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        return result

    def _valid(self, *, seller_id: UUID, command: GenerateAiProposalCommand, now: datetime) -> bool:
        return (
            isinstance(seller_id, UUID)
            and isinstance(command.product_id, UUID)
            and isinstance(command.creative_id, UUID)
            and isinstance(command.objective, CampaignObjective)
            and isinstance(command.daily_budget_centimes, int)
            and not isinstance(command.daily_budget_centimes, bool)
            and self._limits.minimum_daily_budget_centimes
            <= command.daily_budget_centimes
            <= self._limits.maximum_daily_budget_centimes
            and isinstance(command.locations, tuple)
            and bool(command.locations)
            and all(isinstance(item, str) and item for item in command.locations)
            and isinstance(command.instructions, str)
            and len(command.instructions) <= self._limits.maximum_instruction_chars
            and isinstance(command.ad_account_id, str)
            and bool(command.ad_account_id.strip())
            and (
                command.idempotency_key is None
                or (
                    isinstance(command.idempotency_key, str)
                    and bool(command.idempotency_key.strip())
                )
            )
            and now.tzinfo is not None
            and now.utcoffset() is not None
        )
