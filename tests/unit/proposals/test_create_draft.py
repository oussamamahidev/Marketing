"""P09 unit tests for proposal validation, references, limits, and idempotency."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, cast
from uuid import UUID, uuid4

import pytest

from marketing_ai.application.proposals.create_draft import (
    CreateDraft,
    CreateDraftCommand,
    DraftProposalLimits,
)
from marketing_ai.application.proposals.list_drafts import ListDrafts, ProposalPagination
from marketing_ai.application.proposals.reference_validation import DraftReferences
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.repositories import (
    CampaignProposalCreation,
    CampaignProposalRecord,
    NewCampaignProposal,
)


class References:
    def __init__(self, error: ApplicationError | None = None) -> None:
        self.calls = 0
        self.error = error

    async def validate(self, **kwargs: object) -> None:
        self.calls += 1
        if self.error is not None:
            raise self.error


class Repository:
    def __init__(self) -> None:
        self.records: dict[tuple[UUID, str], CampaignProposalRecord] = {}
        self.created: list[NewCampaignProposal] = []
        self.listed_limit: int | None = None

    async def create(self, proposal: NewCampaignProposal) -> CampaignProposalCreation:
        if proposal.idempotency_key is not None:
            existing = self.records.get((proposal.seller_id, proposal.idempotency_key))
            if existing is not None:
                return CampaignProposalCreation(existing, created=False)
        record = cast(CampaignProposalRecord, SimpleNamespace(**proposal.__dict__))
        if proposal.idempotency_key is not None:
            self.records[(proposal.seller_id, proposal.idempotency_key)] = record
        self.created.append(proposal)
        return CampaignProposalCreation(record, created=True)

    async def by_idempotency_key(
        self, *, seller_id: UUID, key: str
    ) -> CampaignProposalRecord | None:
        return self.records.get((seller_id, key))

    async def get(self, **kwargs: object) -> CampaignProposalRecord | None:
        return None

    async def list(
        self, *, seller_id: UUID, after: UUID | None, limit: int
    ) -> tuple[CampaignProposalRecord, ...]:
        self.listed_limit = limit
        return ()


def limits(settings: Settings) -> DraftProposalLimits:
    return DraftProposalLimits(
        minimum_daily_budget_centimes=settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
        maximum_daily_budget_centimes=settings.money_centimes("MAX_DAILY_BUDGET_MAD"),
        maximum_instruction_chars=settings.MAX_SELLER_INSTRUCTION_CHARS,
    )


def command(
    settings: Settings,
    *,
    budget_centimes: int | None = None,
    instructions: str = "",
    goal: str = "SALES",
) -> CreateDraftCommand:
    return CreateDraftCommand(
        product_id=uuid4(),
        creative_id=uuid4(),
        ad_account_id="act_123",
        goal=goal,
        budget_centimes=(
            settings.money_centimes("MIN_DAILY_BUDGET_MAD")
            if budget_centimes is None
            else budget_centimes
        ),
        instructions=instructions,
        idempotency_key="same-request",
    )


@pytest.mark.anyio
async def test_same_key_returns_same_draft_and_different_payload_conflicts(
    settings: Settings,
) -> None:
    repository, references = Repository(), References()
    service = CreateDraft(repository=repository, references=references, limits=limits(settings))
    seller_id, now = uuid4(), datetime.now(UTC)

    initial_command = command(settings)
    first = await service.execute(seller_id=seller_id, command=initial_command, now=now)
    same = await service.execute(seller_id=seller_id, command=initial_command, now=now)
    assert first.created and not same.created and same.draft.draft_id == first.draft.draft_id
    assert references.calls == 1 and len(repository.created) == 1

    with pytest.raises(ApplicationError) as conflict:
        await service.execute(
            seller_id=seller_id,
            command=replace(initial_command, goal="LEADS"),
            now=now,
        )
    assert conflict.value.code == ErrorCode.STATE_CONFLICT
    assert len(repository.created) == 1


@pytest.mark.anyio
@pytest.mark.parametrize(
    "budget_name",
    ["MIN_DAILY_BUDGET_MAD", "MAX_DAILY_BUDGET_MAD"],
)
async def test_budget_boundaries_use_named_settings(settings: Settings, budget_name: str) -> None:
    repository = Repository()
    service = CreateDraft(repository=repository, references=References(), limits=limits(settings))
    outcome = await service.execute(
        seller_id=uuid4(),
        command=command(settings, budget_centimes=settings.money_centimes(budget_name)),
        now=datetime.now(UTC),
    )
    assert outcome.created


@pytest.mark.anyio
async def test_maximum_instruction_length_from_settings_is_accepted(settings: Settings) -> None:
    repository = Repository()
    service = CreateDraft(repository=repository, references=References(), limits=limits(settings))
    result = await service.execute(
        seller_id=uuid4(),
        command=command(settings, instructions="x" * settings.MAX_SELLER_INSTRUCTION_CHARS),
        now=datetime.now(UTC),
    )
    assert (
        result.created
        and repository.created[0].instructions == "x" * settings.MAX_SELLER_INSTRUCTION_CHARS
    )


@pytest.mark.anyio
async def test_invalid_budget_and_instruction_boundaries_never_persist(settings: Settings) -> None:
    repository = Repository()
    service = CreateDraft(repository=repository, references=References(), limits=limits(settings))
    minimum = settings.money_centimes("MIN_DAILY_BUDGET_MAD")
    maximum = settings.money_centimes("MAX_DAILY_BUDGET_MAD")
    for invalid in (
        command(settings, budget_centimes=minimum - 1),
        command(settings, budget_centimes=maximum + 1),
        command(settings, instructions="x" * (settings.MAX_SELLER_INSTRUCTION_CHARS + 1)),
        command(settings, budget_centimes=True),
    ):
        with pytest.raises(ApplicationError) as raised:
            await service.execute(seller_id=uuid4(), command=invalid, now=datetime.now(UTC))
        assert raised.value.code == ErrorCode.VALIDATION_FAILED
    assert not repository.created


@pytest.mark.anyio
async def test_reference_failure_prevents_persistence(settings: Settings) -> None:
    repository = Repository()
    service = CreateDraft(
        repository=repository,
        references=References(ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)),
        limits=limits(settings),
    )
    with pytest.raises(ApplicationError) as unavailable:
        await service.execute(seller_id=uuid4(), command=command(settings), now=datetime.now(UTC))
    assert unavailable.value.code == ErrorCode.DEPENDENCY_UNAVAILABLE
    assert not repository.created


@pytest.mark.anyio
async def test_reference_validator_hides_foreign_or_missing_resources() -> None:
    seller_id, product_id, creative_id = uuid4(), uuid4(), uuid4()

    class Readers:
        async def get_product(self, **kwargs: object) -> object:
            return SimpleNamespace(product_id=product_id, seller_id=seller_id)

        async def get_creative(self, **kwargs: object) -> object:
            return SimpleNamespace(creative_id=creative_id, seller_id=seller_id)

        async def get_active_ad_account(self, **kwargs: object) -> object:
            return SimpleNamespace(seller_id=uuid4(), external_account_id="act_123", currency="MAD")

    validator = DraftReferences(
        catalog=cast(Any, Readers()),
        content_hub=cast(Any, Readers()),
        ad_accounts=cast(Any, Readers()),
        platform_currency="MAD",
    )
    with pytest.raises(ApplicationError) as foreign:
        await validator.validate(
            seller_id=seller_id,
            product_id=product_id,
            creative_id=creative_id,
            ad_account_id="act_123",
        )
    assert foreign.value.code == ErrorCode.RESOURCE_NOT_FOUND


@pytest.mark.anyio
async def test_pagination_uses_named_default_and_maximum(settings: Settings) -> None:
    repository = Repository()
    service = ListDrafts(
        repository,
        ProposalPagination(settings.DEFAULT_PAGE_SIZE, settings.MAX_PAGE_SIZE),
    )
    seller_id = uuid4()
    assert await service.execute(seller_id=seller_id, after=None, limit=None) == ()
    assert repository.listed_limit == settings.DEFAULT_PAGE_SIZE
    assert (
        await service.execute(seller_id=seller_id, after=None, limit=settings.MAX_PAGE_SIZE) == ()
    )
    for invalid in (0, settings.MAX_PAGE_SIZE + 1, True):
        with pytest.raises(ApplicationError) as raised:
            await service.execute(seller_id=seller_id, after=None, limit=invalid)
        assert raised.value.code == ErrorCode.VALIDATION_FAILED
