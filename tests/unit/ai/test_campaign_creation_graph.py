"""P10 graph termination and LLM-boundary error translation tests."""

from __future__ import annotations

import json
from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from marketing_ai.ai.graphs.campaign_creation import CampaignCreationGraph, GraphLimits
from marketing_ai.application.proposals.generate_ai_proposal import _GraphCommand
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ErrorCode
from marketing_ai.domain.advertising.enums import CallToAction, CampaignObjective
from marketing_ai.domain.advertising.policies import AdvertisingPolicyConfig
from marketing_ai.domain.advertising.value_objects import Money
from marketing_ai.infrastructure.llm.provider import (
    LlmFailure,
    LlmProviderError,
    LlmRequest,
    LlmResponse,
)


def policy(settings: Settings) -> AdvertisingPolicyConfig:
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


class EligibleLoader:
    async def load(self, **kwargs: object) -> object:
        seller_id = kwargs["seller_id"]
        product_id = kwargs["product_id"]
        creative_id = kwargs["creative_id"]
        assert isinstance(seller_id, UUID)
        assert isinstance(product_id, UUID)
        assert isinstance(creative_id, UUID)
        return SimpleNamespace(
            seller_id=seller_id,
            product=SimpleNamespace(
                seller_id=seller_id,
                product_id=product_id,
                name="Product",
                gross_margin_pct=Decimal("30"),
            ),
            inventory=SimpleNamespace(
                seller_id=seller_id, product_id=product_id, available_units=20
            ),
            order_outcomes=SimpleNamespace(
                seller_id=seller_id,
                product_id=product_id,
                orders_in_sample=30,
                cancellation_rate_pct=Decimal("0"),
                return_rate_pct=Decimal("0"),
            ),
            creative=SimpleNamespace(
                seller_id=seller_id,
                creative_id=creative_id,
                name="Image",
                media_type="image",
            ),
        )


def command(settings: Settings) -> _GraphCommand:
    return _GraphCommand(
        seller_id=uuid4(),
        product_id=uuid4(),
        creative_id=uuid4(),
        objective=CampaignObjective.SALES,
        daily_budget_centimes=settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
        locations=("MA",),
        instructions="",
    )


def graph(settings: Settings, provider: object) -> CampaignCreationGraph:
    return CampaignCreationGraph(
        loader=EligibleLoader(),
        provider=provider,  # type: ignore[arg-type]
        limits=GraphLimits(
            settings.MAX_GRAPH_STEPS,
            settings.MAX_STRUCTURED_OUTPUT_RETRIES,
            settings.LLM_REQUEST_TIMEOUT_SECONDS,
            settings.MAX_INPUT_TOKENS_PER_RUN,
            settings.MAX_OUTPUT_TOKENS_PER_RUN,
        ),
        eligibility_policy=policy(settings),
    )


class FailingProvider:
    def __init__(self, failure: LlmFailure) -> None:
        self.failure = failure

    async def generate(self, request: LlmRequest) -> LlmResponse:
        raise LlmProviderError(self.failure)


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("failure", "code"),
    [
        (LlmFailure.UNAVAILABLE, ErrorCode.DEPENDENCY_UNAVAILABLE),
        (LlmFailure.TIMEOUT, ErrorCode.UPSTREAM_TIMEOUT),
        (LlmFailure.RATE_LIMITED, ErrorCode.RATE_LIMITED),
        (LlmFailure.INVALID_RESPONSE, ErrorCode.UPSTREAM_INVALID_RESPONSE),
    ],
)
async def test_provider_failures_terminate_with_distinct_codes(
    settings: Settings, failure: LlmFailure, code: ErrorCode
) -> None:
    state = await graph(settings, FailingProvider(failure)).run(command(settings))
    assert state["error_code"] == code.value
    assert "proposal" not in state


class InvalidThenValidProvider:
    def __init__(self) -> None:
        self.calls = 0

    async def generate(self, request: LlmRequest) -> LlmResponse:
        self.calls += 1
        if self.calls == 1:
            return LlmResponse("not-json", 1, 1, 1, "test-model")
        constraints = json.loads(request.user_prompt.split("\n", 1)[0].split("=", 1)[1])
        return LlmResponse(
            json.dumps(
                {
                    "objective": constraints["objective"],
                    "daily_budget_centimes": constraints["daily_budget_centimes"],
                    "currency": "MAD",
                    "targeting": {"locations": constraints["locations"]},
                    "creative_id": constraints["creative_id"],
                    "headline": "Practical value",
                    "primary_text": "Discover the product.",
                    "call_to_action": CallToAction.SHOP_NOW.value,
                    "explanation": "Catalog facts",
                    "evidence": ["catalog"],
                }
            ),
            1,
            1,
            1,
            "test-model",
        )


@pytest.mark.anyio
async def test_one_invalid_output_retries_then_clears_prior_error(settings: Settings) -> None:
    provider = InvalidThenValidProvider()
    state = await graph(settings, provider).run(command(settings))
    assert provider.calls == 2
    assert state.get("error_code") is None
    assert "proposal" in state
