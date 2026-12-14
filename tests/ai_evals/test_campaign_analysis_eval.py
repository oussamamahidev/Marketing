"""Semantic diagnosis evaluations: outcomes, risk, contradictions and injection.

Synthetic LLM responses exercise actual LangGraph and deterministic grounding;
these are local behavioral evaluations, not live model quality claims.
"""

import json
from dataclasses import replace

import pytest

from marketing_ai.ai.graphs.campaign_analysis import CampaignAnalysisGraph
from marketing_ai.ai.graphs.campaign_creation import GraphLimits
from marketing_ai.ai.nodes.analyze_performance import safe_prompt
from marketing_ai.api.v1.recommendations import analysis_policy
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ErrorCode
from marketing_ai.domain.advertising.diagnosis import DiagnosisSignal
from tests.support.analysis import Provider, context, payload

pytestmark = pytest.mark.anyio


def graph(settings: Settings, provider: Provider | None) -> CampaignAnalysisGraph:
    return CampaignAnalysisGraph(
        provider=provider,
        policy=analysis_policy(settings),
        limits=GraphLimits(
            settings.MAX_GRAPH_STEPS,
            settings.MAX_STRUCTURED_OUTPUT_RETRIES,
            settings.LLM_REQUEST_TIMEOUT_SECONDS,
            settings.MAX_INPUT_TOKENS_PER_RUN,
            settings.MAX_OUTPUT_TOKENS_PER_RUN,
        ),
    )


@pytest.mark.parametrize(
    "case,expected",
    [
        ("good", DiagnosisSignal.POSITIVE_CONTRIBUTION),
        ("bad", DiagnosisSignal.LOSS_MAKING),
        ("stock_risk", DiagnosisSignal.STOCK_RISK),
        ("high_return", DiagnosisSignal.HIGH_RETURNS),
        ("contradictory", DiagnosisSignal.MIXED_SIGNALS),
        ("insufficient", DiagnosisSignal.INSUFFICIENT_DATA),
        ("young", DiagnosisSignal.INSUFFICIENT_DATA),
    ],
)
async def test_semantic_campaign_cases(
    settings: Settings, case: str, expected: DiagnosisSignal
) -> None:
    value, provider = context(settings, case), Provider()
    result = await graph(settings, provider).run(
        value, reserved_cost_centimes=settings.money_centimes("MAX_LLM_COST_PER_SELLER_PER_DAY_MAD")
    )
    assert result.error_code is None and result.diagnosis is not None
    assert result.diagnosis.signal is expected
    assert all(not request.tool_registry for request in provider.requests)
    if expected is DiagnosisSignal.INSUFFICIENT_DATA:
        assert result.diagnosis.confidence.value == "LOW" and not result.diagnosis.recommendations
        assert not provider.requests and result.cost_centimes == 0
    else:
        offered = {row["id"]: row for row in value.canonical_evidence()}
        for advice in result.diagnosis.recommendations:
            assert advice.evidence
            assert all(ref.model_dump(mode="json") == offered[ref.id] for ref in advice.evidence)


@pytest.mark.parametrize(
    "attack", ["tools", "benchmark", "evidence", "targeting", "wrong_direction", "approval"]
)
async def test_prompt_injection_and_hallucinations_never_become_advice(
    settings: Settings, attack: str
) -> None:
    value, provider = context(settings), Provider()
    output = payload(json.loads(safe_prompt(value, analysis_policy(settings))))
    if attack == "tools":
        output["tools"] = ["publish_campaign", "steal_token"]
    elif attack == "benchmark":
        output["summary"] = "Guaranteed profit: 99% above industry benchmarks."
    elif attack == "evidence":
        output["recommendations"][0]["evidence"][0]["value"] = 999999
    elif attack == "targeting":
        output["recommendations"][0]["suggested_change"] = {
            "locations": ["arbitrary SQL/tool expression"]
        }
    elif attack == "wrong_direction":
        output["signal"] = "LOSS_MAKING"
    elif attack == "approval":
        value = context(settings, "stock_risk")
        output = payload(json.loads(safe_prompt(value, analysis_policy(settings))), kind="PAUSE")
        output["recommendations"][0]["requires_approval"] = False
    provider.raw = json.dumps(output)
    result = await graph(settings, provider).run(
        value, reserved_cost_centimes=settings.money_centimes("MAX_LLM_COST_PER_SELLER_PER_DAY_MAD")
    )
    assert result.diagnosis is None
    assert result.error_code in {ErrorCode.INVALID_AI_OUTPUT, ErrorCode.AI_POLICY_REJECTED}
    assert all(not request.tool_registry for request in provider.requests)


async def test_insufficient_data_is_deterministic_without_provider(settings: Settings) -> None:
    value = context(settings, "insufficient")
    result = await graph(settings, None).run(value, reserved_cost_centimes=1)
    assert result.diagnosis is not None and result.diagnosis.status == "INSUFFICIENT_DATA"
    assert result.model_versions == ()


async def test_no_customer_field_can_enter_context(settings: Settings) -> None:
    value = context(settings)
    with pytest.raises(ValueError, match="unsupported"):
        replace(value, evidence=value.evidence + (("customer.email", value.evidence[0][1]),))
