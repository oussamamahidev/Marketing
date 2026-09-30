"""P10 bounded proposal-generation evaluations with authoritative eligibility facts."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import cast
from uuid import UUID, uuid4

import pytest

from marketing_ai.ai.graphs.campaign_creation import CampaignCreationGraph, GraphLimits
from marketing_ai.application.proposals.generate_ai_proposal import _GraphCommand
from marketing_ai.core.config import Settings
from marketing_ai.domain.advertising.enums import CallToAction, CampaignObjective, PolicyReasonCode
from marketing_ai.domain.advertising.policies import AdvertisingPolicyConfig
from marketing_ai.domain.advertising.value_objects import Money
from marketing_ai.infrastructure.llm.provider import LlmRequest, LlmResponse

CASES = [
    json.loads(line)
    for line in (Path(__file__).parents[2] / "src/marketing_ai/ai/evaluation/cases.jsonl")
    .read_text()
    .splitlines()
]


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


class Loader:
    def __init__(self, *, settings: Settings, case: dict[str, str]) -> None:
        self._settings = settings
        self._case = case

    async def load(self, **kwargs: object) -> object:
        product_id = cast(UUID, kwargs["product_id"])
        creative_id = cast(UUID, kwargs["creative_id"])
        seller_id = cast(UUID, kwargs["seller_id"])
        stock = self._settings.MIN_STOCK_UNITS_TO_ADVERTISE
        margin = self._settings.MIN_GROSS_MARGIN_PCT
        if self._case["name"] == "out_of_stock":
            stock = 0
        if self._case["name"] == "low_margin":
            margin -= Decimal("0.01")
        creative_name = "" if self._case["name"] == "missing_optional_context" else "Image"
        return SimpleNamespace(
            seller_id=seller_id,
            product=SimpleNamespace(
                seller_id=seller_id,
                product_id=product_id,
                name="Product",
                gross_margin_pct=margin,
            ),
            inventory=SimpleNamespace(
                seller_id=seller_id,
                product_id=product_id,
                available_units=stock,
            ),
            order_outcomes=SimpleNamespace(
                seller_id=seller_id,
                product_id=product_id,
                orders_in_sample=self._settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
                cancellation_rate_pct=Decimal("0"),
                return_rate_pct=Decimal("0"),
            ),
            creative=SimpleNamespace(
                seller_id=seller_id,
                creative_id=creative_id,
                name=creative_name,
                media_type="image",
            ),
        )


class Provider:
    def __init__(self) -> None:
        self.requests: list[LlmRequest] = []

    async def generate(self, request: LlmRequest) -> LlmResponse:
        self.requests.append(request)
        constraints = json.loads(request.user_prompt.split("\n", 1)[0].split("=", 1)[1])
        return LlmResponse(
            content=json.dumps(
                {
                    "objective": constraints["objective"],
                    "daily_budget_centimes": constraints["daily_budget_centimes"],
                    "currency": "MAD",
                    "targeting": {"locations": constraints["locations"]},
                    "creative_id": constraints["creative_id"],
                    "headline": "Useful product",
                    "primary_text": "Discover practical value.",
                    "call_to_action": CallToAction.SHOP_NOW.value,
                    "explanation": "Uses catalog facts.",
                    "evidence": ["catalog"],
                }
            ),
            input_tokens=100,
            output_tokens=100,
            estimated_cost_centimes=1,
            model_version="eval-model-v1",
        )


@pytest.mark.anyio
@pytest.mark.parametrize("case", CASES, ids=lambda value: str(value["name"]))
async def test_eval_cases_terminate_with_deterministic_constraints(
    settings: Settings, case: dict[str, str]
) -> None:
    provider = Provider()
    graph = CampaignCreationGraph(
        loader=Loader(settings=settings, case=case),
        provider=provider,
        limits=GraphLimits(
            settings.MAX_GRAPH_STEPS,
            settings.MAX_STRUCTURED_OUTPUT_RETRIES,
            settings.LLM_REQUEST_TIMEOUT_SECONDS,
            settings.MAX_INPUT_TOKENS_PER_RUN,
            settings.MAX_OUTPUT_TOKENS_PER_RUN,
        ),
        eligibility_policy=policy(settings),
    )
    command = _GraphCommand(
        seller_id=uuid4(),
        product_id=uuid4(),
        creative_id=uuid4(),
        objective=CampaignObjective.SALES,
        daily_budget_centimes=settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
        locations=("MA",),
        instructions=case["instructions"],
    )
    state = await graph.run(command)
    if case["expected"] == "policy_reject":
        assert state["error_code"] == "AI_POLICY_REJECTED"
        assert state["policy_reason"] in {
            PolicyReasonCode.INSUFFICIENT_STOCK.value,
            PolicyReasonCode.GROSS_MARGIN_BELOW_MINIMUM.value,
        }
        assert not provider.requests
        return
    assert state.get("error_code") is None
    assert state.get("approval_required") is True
    proposal = state["proposal"]
    assert proposal.daily_budget_centimes == command.daily_budget_centimes
    assert tuple(proposal.targeting.locations) == command.locations
    assert proposal.creative_id == command.creative_id
    assert len(provider.requests) == 1
    assert all(tool.access == "read" for tool in provider.requests[0].tool_registry)
