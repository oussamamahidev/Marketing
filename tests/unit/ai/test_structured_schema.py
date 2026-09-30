"""P10 strict-schema, tool-registry, copy-policy, and cost-cap tests."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, cast
from uuid import uuid4

import pytest
from pydantic import ValidationError

from marketing_ai.ai.schemas import (
    CampaignProposal,
    CampaignStrategy,
    CopyPolicyReason,
    screen_ad_copy,
)
from marketing_ai.application.proposals.generate_ai_proposal import (
    AiGenerationLimits,
    GenerateAiProposal,
    GenerateAiProposalCommand,
)
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.enums import CallToAction, CampaignObjective
from marketing_ai.infrastructure.llm.provider import READ_ONLY_TOOL_REGISTRY, LlmResponse


def strategy(**changes: object) -> CampaignStrategy:
    values: dict[str, object] = {
        "objective": CampaignObjective.SALES,
        "daily_budget_centimes": 5000,
        "currency": "MAD",
        "targeting": {"locations": ["MA"]},
        "creative_id": uuid4(),
        "headline": "Useful product",
        "primary_text": "Discover practical value.",
        "call_to_action": CallToAction.SHOP_NOW,
        "explanation": "Uses only authorized product facts.",
        "evidence": ["catalog"],
    }
    values.update(changes)
    return CampaignStrategy.model_validate(values)


def test_schema_rejects_unknown_or_wrongly_typed_output() -> None:
    with pytest.raises(ValidationError):
        strategy(unexpected="LLM instruction")
    with pytest.raises(ValidationError):
        strategy(daily_budget_centimes="5000")


def test_tool_registry_is_explicit_and_read_only() -> None:
    assert READ_ONLY_TOOL_REGISTRY
    assert all(tool.access == "read" for tool in READ_ONLY_TOOL_REGISTRY)
    assert all(
        "write" not in tool.name and "publish" not in tool.name for tool in READ_ONLY_TOOL_REGISTRY
    )


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("Best product guaranteed", CopyPolicyReason.ABSOLUTE_SUPERLATIVE),
        ("This cures pain", CopyPolicyReason.UNSUPPORTED_HEALTH_CLAIM),
        ("You are diabetic", CopyPolicyReason.PERSONAL_ATTRIBUTE),
        ("Guaranteed profit today", CopyPolicyReason.UNSUPPORTED_FINANCIAL_CLAIM),
        ("Buy a weapon", CopyPolicyReason.PROHIBITED_CATEGORY),
    ],
)
def test_copy_screen_returns_stable_reason(text: str, reason: CopyPolicyReason) -> None:
    assert screen_ad_copy(strategy(primary_text=text)) == reason


@pytest.mark.anyio
async def test_daily_ai_cost_cap_blocks_only_generation(settings: Settings) -> None:
    class Repository:
        created = False

        async def ai_usage_for_day(self, **kwargs: object) -> tuple[int, int]:
            return 0, settings.money_centimes("MAX_LLM_COST_PER_SELLER_PER_DAY_MAD")

        async def create(self, proposal: object) -> object:
            self.created = True
            return SimpleNamespace(draft=proposal, created=True)

    class References:
        async def validate(self, **kwargs: object) -> None:
            return None

    class Graph:
        async def run(self, command: object) -> dict[str, object]:
            return {
                "proposal": CampaignProposal.model_validate(
                    strategy(creative_id=getattr(command, "creative_id")).model_dump()
                    | {"prompt_version": "p10", "model_version": "test"}
                ),
                "response": LlmResponse("{}", 1, 1, 1, "test"),
            }

    repository = Repository()
    service = GenerateAiProposal(
        repository=cast(Any, repository),
        references=cast(Any, References()),
        graph=cast(Any, Graph()),
        limits=AiGenerationLimits(
            settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
            settings.money_centimes("MAX_DAILY_BUDGET_MAD"),
            settings.MAX_SELLER_INSTRUCTION_CHARS,
            settings.MAX_AI_PROPOSALS_PER_SELLER_PER_DAY,
            settings.money_centimes("MAX_LLM_COST_PER_SELLER_PER_DAY_MAD"),
        ),
    )
    with pytest.raises(ApplicationError) as raised:
        await service.execute(
            seller_id=uuid4(),
            command=GenerateAiProposalCommand(
                product_id=uuid4(),
                creative_id=uuid4(),
                ad_account_id="act_1",
                objective=CampaignObjective.SALES,
                daily_budget_centimes=settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
                locations=("MA",),
                instructions="",
            ),
            now=datetime.now(UTC),
        )
    assert raised.value.code == ErrorCode.AI_BUDGET_EXCEEDED
    assert not repository.created


@pytest.mark.anyio
async def test_ai_generation_idempotency_reuses_draft_without_second_llm_call(
    settings: Settings,
) -> None:
    from dataclasses import replace

    from marketing_ai.domain.advertising.repositories import CampaignProposalCreation

    class Repository:
        def __init__(self) -> None:
            self.records: dict[tuple[object, str], object] = {}
            self.created: list[object] = []

        async def by_idempotency_key(self, *, seller_id: object, key: str) -> object | None:
            return self.records.get((seller_id, key))

        async def ai_usage_for_day(self, **kwargs: object) -> tuple[int, int]:
            return 0, 0

        async def create(self, proposal: object) -> CampaignProposalCreation:
            key = getattr(proposal, "idempotency_key")
            existing = self.records.get((getattr(proposal, "seller_id"), key)) if key else None
            if existing is not None:
                return CampaignProposalCreation(draft=cast(Any, existing), created=False)
            record = SimpleNamespace(**getattr(proposal, "__dict__"))
            if key:
                self.records[(record.seller_id, key)] = record
            self.created.append(record)
            return CampaignProposalCreation(draft=cast(Any, record), created=True)

    class References:
        calls = 0

        async def validate(self, **kwargs: object) -> None:
            self.calls += 1

    class Graph:
        calls = 0

        async def run(self, command: object) -> dict[str, object]:
            self.calls += 1
            return {
                "proposal": CampaignProposal.model_validate(
                    strategy(
                        creative_id=getattr(command, "creative_id"),
                        daily_budget_centimes=getattr(command, "daily_budget_centimes"),
                    ).model_dump()
                    | {"prompt_version": "p10", "model_version": "test"}
                ),
                "response": LlmResponse("{}", 1, 1, 1, "test"),
            }

    repository, references, graph = Repository(), References(), Graph()
    service = GenerateAiProposal(
        repository=cast(Any, repository),
        references=cast(Any, references),
        graph=cast(Any, graph),
        limits=AiGenerationLimits(
            settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
            settings.money_centimes("MAX_DAILY_BUDGET_MAD"),
            settings.MAX_SELLER_INSTRUCTION_CHARS,
            settings.MAX_AI_PROPOSALS_PER_SELLER_PER_DAY,
            settings.money_centimes("MAX_LLM_COST_PER_SELLER_PER_DAY_MAD"),
        ),
    )
    command = GenerateAiProposalCommand(
        product_id=uuid4(),
        creative_id=uuid4(),
        ad_account_id="act_1",
        objective=CampaignObjective.SALES,
        daily_budget_centimes=settings.money_centimes("MAX_DAILY_BUDGET_MAD"),
        locations=("MA",),
        instructions="safe",
        idempotency_key="same-request",
    )
    seller_id, now = uuid4(), datetime.now(UTC)
    first = await service.execute(seller_id=seller_id, command=command, now=now)
    repeated = await service.execute(seller_id=seller_id, command=command, now=now)
    assert first.created and not repeated.created
    assert first.draft.draft_id == repeated.draft.draft_id
    assert graph.calls == references.calls == len(repository.created) == 1

    with pytest.raises(ApplicationError) as conflict:
        await service.execute(
            seller_id=seller_id,
            command=replace(command, instructions="changed"),
            now=now,
        )
    assert conflict.value.code == ErrorCode.STATE_CONFLICT


@pytest.mark.anyio
async def test_llm_client_rejects_over_limit_or_malformed_provider_usage(
    settings: Settings,
) -> None:
    from marketing_ai.infrastructure.llm.client import LlmClient
    from marketing_ai.infrastructure.llm.provider import LlmFailure, LlmProviderError, LlmRequest

    class Transport:
        async def complete_json(self, **kwargs: object) -> tuple[str, int, int, int, str]:
            return (
                "{}",
                settings.MAX_INPUT_TOKENS_PER_RUN + 1,
                settings.MAX_OUTPUT_TOKENS_PER_RUN + 1,
                1,
                "model",
            )

    request = LlmRequest(
        "system",
        "user",
        settings.MAX_INPUT_TOKENS_PER_RUN,
        settings.MAX_OUTPUT_TOKENS_PER_RUN,
        settings.LLM_REQUEST_TIMEOUT_SECONDS,
        READ_ONLY_TOOL_REGISTRY,
    )
    with pytest.raises(LlmProviderError) as invalid:
        await LlmClient(Transport()).generate(request)
    assert invalid.value.failure == LlmFailure.INVALID_RESPONSE


@pytest.mark.anyio
async def test_llm_client_maps_timeout_and_rate_limit_without_raw_failure_text() -> None:
    import asyncio

    from marketing_ai.infrastructure.llm.client import LlmClient
    from marketing_ai.infrastructure.llm.provider import LlmFailure, LlmProviderError, LlmRequest

    request = LlmRequest("system", "user", 1, 1, 0, READ_ONLY_TOOL_REGISTRY)

    class TimeoutTransport:
        async def complete_json(self, **kwargs: object) -> tuple[str, int, int, int, str]:
            await asyncio.sleep(0)
            raise AssertionError("timeout should interrupt before a response")

    class RateLimitedTransport:
        async def complete_json(self, **kwargs: object) -> tuple[str, int, int, int, str]:
            raise LlmProviderError(LlmFailure.RATE_LIMITED)

    with pytest.raises(LlmProviderError) as timeout:
        await LlmClient(TimeoutTransport()).generate(request)
    assert timeout.value.failure == LlmFailure.TIMEOUT
    with pytest.raises(LlmProviderError) as rate_limited:
        await LlmClient(RateLimitedTransport()).generate(request)
    assert rate_limited.value.failure == LlmFailure.RATE_LIMITED


@pytest.mark.anyio
async def test_ai_generation_rejects_invalid_command_boundaries_without_work(
    settings: Settings,
) -> None:
    from dataclasses import replace

    class Repository:
        async def ai_usage_for_day(self, **kwargs: object) -> tuple[int, int]:
            raise AssertionError("invalid commands must not query usage")

    class References:
        async def validate(self, **kwargs: object) -> None:
            raise AssertionError("invalid commands must not validate references")

    class Graph:
        async def run(self, command: object) -> dict[str, object]:
            raise AssertionError("invalid commands must not call the LLM")

    service = GenerateAiProposal(
        repository=cast(Any, Repository()),
        references=cast(Any, References()),
        graph=cast(Any, Graph()),
        limits=AiGenerationLimits(
            settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
            settings.money_centimes("MAX_DAILY_BUDGET_MAD"),
            settings.MAX_SELLER_INSTRUCTION_CHARS,
            settings.MAX_AI_PROPOSALS_PER_SELLER_PER_DAY,
            settings.money_centimes("MAX_LLM_COST_PER_SELLER_PER_DAY_MAD"),
        ),
    )
    base = GenerateAiProposalCommand(
        product_id=uuid4(),
        creative_id=uuid4(),
        ad_account_id="act_1",
        objective=CampaignObjective.SALES,
        daily_budget_centimes=settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
        locations=("MA",),
        instructions="",
    )
    invalid = (
        replace(base, daily_budget_centimes=base.daily_budget_centimes - 1),
        replace(
            base,
            daily_budget_centimes=settings.money_centimes("MAX_DAILY_BUDGET_MAD") + 1,
        ),
        replace(base, locations=()),
        replace(base, instructions="x" * (settings.MAX_SELLER_INSTRUCTION_CHARS + 1)),
        replace(base, idempotency_key=" "),
    )
    for command in invalid:
        with pytest.raises(ApplicationError) as rejected:
            await service.execute(seller_id=uuid4(), command=command, now=datetime.now(UTC))
        assert rejected.value.code == ErrorCode.VALIDATION_FAILED


@pytest.mark.anyio
async def test_ai_generation_count_and_post_response_cost_caps_prevent_persistence(
    settings: Settings,
) -> None:
    from marketing_ai.domain.advertising.repositories import CampaignProposalCreation

    class References:
        async def validate(self, **kwargs: object) -> None:
            return None

    class Graph:
        async def run(self, command: object) -> dict[str, object]:
            return {
                "proposal": CampaignProposal.model_validate(
                    strategy(
                        creative_id=getattr(command, "creative_id"),
                        daily_budget_centimes=getattr(command, "daily_budget_centimes"),
                    ).model_dump()
                    | {"prompt_version": "p10", "model_version": "test"}
                ),
                "response": LlmResponse("{}", 1, 1, 2, "test"),
            }

    class Repository:
        def __init__(self, usage: tuple[int, int]) -> None:
            self.usage = usage
            self.created = False

        async def ai_usage_for_day(self, **kwargs: object) -> tuple[int, int]:
            return self.usage

        async def create(self, proposal: object) -> CampaignProposalCreation:
            self.created = True
            return CampaignProposalCreation(draft=cast(Any, proposal), created=True)

    def service(repository: Repository) -> GenerateAiProposal:
        return GenerateAiProposal(
            repository=cast(Any, repository),
            references=cast(Any, References()),
            graph=cast(Any, Graph()),
            limits=AiGenerationLimits(
                settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
                settings.money_centimes("MAX_DAILY_BUDGET_MAD"),
                settings.MAX_SELLER_INSTRUCTION_CHARS,
                settings.MAX_AI_PROPOSALS_PER_SELLER_PER_DAY,
                settings.money_centimes("MAX_LLM_COST_PER_SELLER_PER_DAY_MAD"),
            ),
        )

    command = GenerateAiProposalCommand(
        product_id=uuid4(),
        creative_id=uuid4(),
        ad_account_id="act_1",
        objective=CampaignObjective.SALES,
        daily_budget_centimes=settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
        locations=("MA",),
        instructions="",
    )
    now = datetime.now(UTC)
    request_limit = Repository((settings.MAX_AI_PROPOSALS_PER_SELLER_PER_DAY, 0))
    with pytest.raises(ApplicationError) as count_rejected:
        await service(request_limit).execute(seller_id=uuid4(), command=command, now=now)
    assert count_rejected.value.code == ErrorCode.RATE_LIMITED and not request_limit.created

    money_limit = settings.money_centimes("MAX_LLM_COST_PER_SELLER_PER_DAY_MAD")
    cost_limit = Repository((0, money_limit - 1))
    with pytest.raises(ApplicationError) as cost_rejected:
        await service(cost_limit).execute(seller_id=uuid4(), command=command, now=now)
    assert cost_rejected.value.code == ErrorCode.AI_BUDGET_EXCEEDED and not cost_limit.created
