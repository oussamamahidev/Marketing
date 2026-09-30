"""Create validated seller-scoped campaign proposals without publishing them.

The application service owns validation and idempotency semantics. Persistence and
reference lookups are passed through narrow domain ports.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID, uuid4

from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.repositories import (
    CampaignProposalCreation,
    CampaignProposalRecord,
    CampaignProposalRepository,
    NewCampaignProposal,
)


class DraftReferenceValidator(Protocol):
    """Prove seller ownership of every referenced proposal input before storage."""

    async def validate(
        self, *, seller_id: UUID, product_id: UUID, creative_id: UUID, ad_account_id: str
    ) -> None: ...


@dataclass(frozen=True)
class DraftProposalLimits:
    """Named business limits supplied by the centralized Settings composition."""

    minimum_daily_budget_centimes: int
    maximum_daily_budget_centimes: int
    maximum_instruction_chars: int

    def __post_init__(self) -> None:
        values = (
            self.minimum_daily_budget_centimes,
            self.maximum_daily_budget_centimes,
            self.maximum_instruction_chars,
        )
        if (
            any(
                isinstance(value, bool) or not isinstance(value, int) or value <= 0
                for value in values
            )
            or self.minimum_daily_budget_centimes > self.maximum_daily_budget_centimes
        ):
            raise ValueError("Campaign proposal limits must be positive and ordered")


@dataclass(frozen=True)
class CreateDraftCommand:
    product_id: UUID
    creative_id: UUID
    ad_account_id: str
    goal: str
    budget_centimes: int
    instructions: str
    idempotency_key: str | None


@dataclass(frozen=True)
class CreateDraftResult:
    draft: CampaignProposalRecord
    created: bool


def _digest(command: CreateDraftCommand) -> str:
    return hashlib.sha256(
        json.dumps(
            {
                "product_id": str(command.product_id),
                "creative_id": str(command.creative_id),
                "ad_account_id": command.ad_account_id,
                "goal": command.goal,
                "budget_centimes": command.budget_centimes,
                "instructions": command.instructions,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()


def _valid(command: CreateDraftCommand, limits: DraftProposalLimits, now: datetime) -> bool:
    return (
        isinstance(command.product_id, UUID)
        and isinstance(command.creative_id, UUID)
        and isinstance(command.ad_account_id, str)
        and bool(command.ad_account_id.strip())
        and isinstance(command.goal, str)
        and bool(command.goal.strip())
        and not isinstance(command.budget_centimes, bool)
        and isinstance(command.budget_centimes, int)
        and limits.minimum_daily_budget_centimes
        <= command.budget_centimes
        <= limits.maximum_daily_budget_centimes
        and isinstance(command.instructions, str)
        and len(command.instructions) <= limits.maximum_instruction_chars
        and (
            command.idempotency_key is None
            or (isinstance(command.idempotency_key, str) and bool(command.idempotency_key.strip()))
        )
        and now.tzinfo is not None
        and now.utcoffset() is not None
    )


class CreateDraft:
    def __init__(
        self,
        *,
        repository: CampaignProposalRepository,
        references: DraftReferenceValidator,
        limits: DraftProposalLimits,
    ) -> None:
        self._repository = repository
        self._references = references
        self._limits = limits

    async def execute(
        self, *, seller_id: UUID, command: CreateDraftCommand, now: datetime
    ) -> CreateDraftResult:
        if not isinstance(seller_id, UUID) or not _valid(command, self._limits, now):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)

        digest = _digest(command)
        if command.idempotency_key:
            existing = await self._repository.by_idempotency_key(
                seller_id=seller_id, key=command.idempotency_key
            )
            if existing is not None:
                if existing.payload_digest == digest:
                    return CreateDraftResult(draft=existing, created=False)
                raise ApplicationError(ErrorCode.STATE_CONFLICT)

        await self._references.validate(
            seller_id=seller_id,
            product_id=command.product_id,
            creative_id=command.creative_id,
            ad_account_id=command.ad_account_id,
        )
        result: CampaignProposalCreation = await self._repository.create(
            NewCampaignProposal(
                draft_id=uuid4(),
                seller_id=seller_id,
                product_id=command.product_id,
                creative_id=command.creative_id,
                ad_account_id=command.ad_account_id,
                goal=command.goal,
                budget_centimes=command.budget_centimes,
                instructions=command.instructions,
                status="DRAFT",
                version=1,
                payload_digest=digest,
                idempotency_key=command.idempotency_key,
                created_at=now,
                updated_at=now,
            )
        )
        if not result.created:
            if result.draft.payload_digest == digest:
                return CreateDraftResult(draft=result.draft, created=False)
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        return CreateDraftResult(draft=result.draft, created=True)
