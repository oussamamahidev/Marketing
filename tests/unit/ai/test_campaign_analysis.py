"""Analysis boundaries, exact budget policy, retries and durable safe failures."""

import asyncio
import json
from dataclasses import replace
from datetime import date, timedelta
from fractions import Fraction
from uuid import uuid4

import pytest

from marketing_ai.ai.graphs.campaign_analysis import CampaignAnalysisGraph
from marketing_ai.ai.graphs.campaign_creation import GraphLimits
from marketing_ai.ai.nodes.analyze_performance import safe_prompt
from marketing_ai.api.v1.analytics import limits as analytics_limits
from marketing_ai.api.v1.recommendations import analysis_limits, analysis_policy
from marketing_ai.application.analytics.metrics import AnalyticsWindow
from marketing_ai.application.recommendations.analyze_campaign import AnalyzeCampaign
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.analytics import Metric
from marketing_ai.domain.advertising.diagnosis import (
    DiagnosisSignal,
    RecommendationType,
    budget_suggestion_allowed,
    classify,
)
from marketing_ai.infrastructure.llm.provider import LlmFailure, LlmRequest, LlmResponse
from tests.ai_evals.test_campaign_analysis_eval import graph
from tests.support.analysis import MemoryRecommendations, Provider, context, payload

pytestmark = pytest.mark.anyio


def usecase(
    settings: Settings, repository: MemoryRecommendations, provider: Provider
) -> AnalyzeCampaign:
    return AnalyzeCampaign(
        repository=repository,
        context=repository,
        transaction=repository,
        graph=graph(settings, provider),
        limits=analysis_limits(settings),
        window_limits=analytics_limits(settings),
    )


async def execute(
    service: AnalyzeCampaign, repository: MemoryRecommendations, key: str = "analysis-key"
) -> object:
    value = repository.context
    return await service.execute(
        seller_id=value.campaign.seller_id,
        actor_id=uuid4(),
        campaign_id=value.campaign.campaign_id,
        window=AnalyticsWindow(
            date.fromisoformat(value.date_start), date.fromisoformat(value.date_end)
        ),
        idempotency_key=key,
        now=value.as_of,
    )


@pytest.mark.parametrize("offset", [-1, 0, 1])
async def test_exact_campaign_age_boundary(settings: Settings, offset: int) -> None:
    value = context(settings)
    value = replace(
        value,
        campaign=replace(
            value.campaign,
            published_at=value.as_of
            - timedelta(days=settings.MIN_DAYS_BEFORE_PERFORMANCE_JUDGEMENT, microseconds=offset),
        ),
    )
    assert (classify(value, analysis_policy(settings)) is DiagnosisSignal.INSUFFICIENT_DATA) is (
        offset < 0
    )


@pytest.mark.parametrize("offset", [-1, 0, 1])
async def test_stock_and_return_policy_boundaries(settings: Settings, offset: int) -> None:
    value = context(settings)
    values = dict(value.evidence)
    values["stock.available_units"] = Metric(settings.STOCK_FLOOR_TO_AUTO_PAUSE + offset, "units")
    stock = replace(value, evidence=tuple(values.items()))
    assert (classify(stock, analysis_policy(settings)) is DiagnosisSignal.STOCK_RISK) is (
        offset <= 0
    )
    values["stock.available_units"] = Metric(settings.MIN_STOCK_UNITS_TO_ADVERTISE, "units")
    values["metrics.return_rate_pct"] = Metric(
        Fraction(settings.MAX_ACCEPTABLE_RETURN_RATE_PCT) + offset, "percent"
    )
    returns = replace(value, evidence=tuple(values.items()))
    assert (classify(returns, analysis_policy(settings)) is DiagnosisSignal.HIGH_RETURNS) is (
        offset > 0
    )


@pytest.mark.parametrize("bound", ["below_minimum", "minimum", "maximum", "above_maximum"])
async def test_budget_floor_ceiling_and_direction(settings: Settings, bound: str) -> None:
    value, policy = context(settings, "bad"), analysis_policy(settings)
    current = policy.maximum_budget_centimes + 1
    value = replace(
        value,
        campaign=replace(
            value.campaign,
            current_budget_centimes=current,
            seller_active_budget_centimes=current,
            last_budget_change_at=value.as_of
            - timedelta(hours=policy.minimum_hours_between_changes),
        ),
    )
    proposed = {
        "below_minimum": policy.minimum_budget_centimes - 1,
        "minimum": policy.minimum_budget_centimes,
        "maximum": policy.maximum_budget_centimes,
        "above_maximum": policy.maximum_budget_centimes + 1,
    }[bound]
    assert budget_suggestion_allowed(value, policy, RecommendationType.REDUCE_BUDGET, proposed) is (
        bound in {"minimum", "maximum"}
    )


@pytest.mark.parametrize("offset", [-1, 0, 1])
async def test_budget_increase_and_seller_ceiling_are_exact(
    settings: Settings, offset: int
) -> None:
    value, policy = context(settings), analysis_policy(settings)
    current = policy.minimum_budget_centimes
    maximum_increase = int(current * policy.maximum_increase_pct / 100)
    proposal = current + maximum_increase + offset
    value = replace(
        value,
        campaign=replace(
            value.campaign,
            current_budget_centimes=current,
            seller_active_budget_centimes=current,
            last_budget_change_at=value.as_of
            - timedelta(hours=policy.minimum_hours_between_changes),
        ),
    )
    assert budget_suggestion_allowed(
        value, policy, RecommendationType.INCREASE_BUDGET, proposal
    ) is (offset <= 0)
    value = replace(
        value,
        campaign=replace(
            value.campaign,
            seller_active_budget_centimes=policy.seller_budget_ceiling_centimes
            - maximum_increase
            + offset,
        ),
    )
    assert budget_suggestion_allowed(
        value, policy, RecommendationType.INCREASE_BUDGET, current + maximum_increase
    ) is (offset <= 0)


async def test_unknown_budget_history_and_impossible_pauses_rejected(settings: Settings) -> None:
    value, provider = context(settings, "stock_risk"), Provider()
    value = replace(value, campaign=replace(value.campaign, external_status="PAUSED"))
    provider.raw = json.dumps(
        payload(json.loads(safe_prompt(value, analysis_policy(settings))), kind="PAUSE")
    )
    result = await graph(settings, provider).run(value, reserved_cost_centimes=10)
    assert result.error_code is ErrorCode.AI_POLICY_REJECTED
    assert not budget_suggestion_allowed(
        value,
        analysis_policy(settings),
        RecommendationType.INCREASE_BUDGET,
        settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
    )


async def test_invalid_json_retries_account_all_calls(settings: Settings) -> None:
    provider = Provider()
    provider.raw = "not JSON"
    result = await graph(settings, provider).run(
        context(settings),
        reserved_cost_centimes=settings.money_centimes("MAX_LLM_COST_PER_SELLER_PER_DAY_MAD"),
    )
    calls = settings.MAX_STRUCTURED_OUTPUT_RETRIES + 1
    assert result.error_code is ErrorCode.INVALID_AI_OUTPUT
    assert len(provider.requests) == calls and result.cost_centimes == calls
    assert result.input_tokens == result.output_tokens == calls * 100


async def test_retry_respects_total_run_tokens(settings: Settings) -> None:
    class FullInputProvider(Provider):
        async def generate(self, request: LlmRequest) -> LlmResponse:
            self.requests.append(request)
            return LlmResponse("invalid", request.max_input_tokens, 1, 1, "full-input-model")

    provider = FullInputProvider()
    result = await graph(settings, provider).run(context(settings), reserved_cost_centimes=10)
    assert result.error_code is ErrorCode.INVALID_AI_OUTPUT and len(provider.requests) == 1
    assert result.input_tokens == settings.MAX_INPUT_TOKENS_PER_RUN


@pytest.mark.parametrize(
    "failure,code",
    [
        (LlmFailure.TIMEOUT, ErrorCode.UPSTREAM_TIMEOUT),
        (LlmFailure.UNAVAILABLE, ErrorCode.DEPENDENCY_UNAVAILABLE),
        (LlmFailure.RATE_LIMITED, ErrorCode.RATE_LIMITED),
        (LlmFailure.INVALID_RESPONSE, ErrorCode.UPSTREAM_INVALID_RESPONSE),
    ],
)
async def test_failure_is_durable_and_does_not_rerun(
    settings: Settings, failure: LlmFailure, code: ErrorCode
) -> None:
    repository, provider = MemoryRecommendations(context(settings)), Provider()
    provider.failure = failure
    service = usecase(settings, repository, provider)
    with pytest.raises(ApplicationError) as error:
        await execute(service, repository)
    assert error.value.code is code
    row = next(iter(repository.runs.values()))
    assert row.status == "FAILED" and row.diagnosis is None
    assert row.cost_centimes == settings.money_centimes("MAX_LLM_COST_PER_SELLER_PER_DAY_MAD")
    with pytest.raises(ApplicationError):
        await execute(service, repository)
    assert len(provider.requests) == 1


async def test_replay_does_not_call_model_or_replace_evidence(settings: Settings) -> None:
    repository, provider = MemoryRecommendations(context(settings)), Provider()
    service = usecase(settings, repository, provider)
    first = await execute(service, repository)
    second = await execute(service, repository)
    assert isinstance(first, tuple) and isinstance(second, tuple)
    assert first[0] == second[0] and first[1] is True and second[1] is False
    assert len(provider.requests) == 1 and repository.commits == 2


async def test_cancellation_preserves_unknown_charge_without_advice(settings: Settings) -> None:
    started = asyncio.Event()

    class BlockingProvider(Provider):
        async def generate(self, request: LlmRequest) -> LlmResponse:
            self.requests.append(request)
            started.set()
            await asyncio.Event().wait()
            raise AssertionError("cancel expected")

    repository, provider = MemoryRecommendations(context(settings)), BlockingProvider()
    task = asyncio.create_task(execute(usecase(settings, repository, provider), repository))
    await started.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    row = next(iter(repository.runs.values()))
    assert row.status == "FAILED" and row.diagnosis is None
    assert row.cost_centimes == settings.money_centimes("MAX_LLM_COST_PER_SELLER_PER_DAY_MAD")


async def test_graph_step_ceiling_cannot_loop(settings: Settings) -> None:
    limits = GraphLimits(
        1,
        settings.MAX_STRUCTURED_OUTPUT_RETRIES,
        settings.LLM_REQUEST_TIMEOUT_SECONDS,
        settings.MAX_INPUT_TOKENS_PER_RUN,
        settings.MAX_OUTPUT_TOKENS_PER_RUN,
    )
    result = await CampaignAnalysisGraph(
        provider=Provider(), limits=limits, policy=analysis_policy(settings)
    ).run(context(settings), reserved_cost_centimes=1)
    assert result.error_code is ErrorCode.INVALID_AI_OUTPUT


async def test_exhausted_known_cost_stops_before_another_paid_retry(settings: Settings) -> None:
    provider = Provider()
    provider.raw = "invalid"
    result = await graph(settings, provider).run(context(settings), reserved_cost_centimes=1)
    assert result.error_code is ErrorCode.AI_BUDGET_EXCEEDED
    assert len(provider.requests) == 1 and result.cost_centimes == 1
    assert not result.uncertain_cost


@pytest.mark.parametrize("attack", ["negative", "boolean", "tokens", "model"])
async def test_malformed_provider_usage_never_becomes_advice(
    settings: Settings, attack: str
) -> None:
    class BadUsageProvider(Provider):
        async def generate(self, request: LlmRequest) -> LlmResponse:
            response = await super().generate(request)
            if attack == "negative":
                return replace(response, estimated_cost_centimes=-1)
            if attack == "boolean":
                return replace(response, input_tokens=True)
            if attack == "tokens":
                return replace(response, output_tokens=request.max_output_tokens + 1)
            return replace(response, model_version="")

    result = await graph(settings, BadUsageProvider()).run(
        context(settings), reserved_cost_centimes=10
    )
    assert result.error_code is ErrorCode.UPSTREAM_INVALID_RESPONSE
    assert result.diagnosis is None and result.uncertain_cost


async def test_actual_deadline_cancels_provider_that_ignores_timeout(settings: Settings) -> None:
    stopped = asyncio.Event()

    class SlowProvider(Provider):
        async def generate(self, request: LlmRequest) -> LlmResponse:
            self.requests.append(request)
            try:
                await asyncio.Event().wait()
            finally:
                stopped.set()
            raise AssertionError("deadline must cancel this call")

    provider = SlowProvider()
    original = graph(settings, provider)
    bounded = CampaignAnalysisGraph(
        provider=provider,
        limits=replace(original.limits, request_timeout_seconds=1),
        policy=original.policy,
    )
    result = await bounded.run(context(settings), reserved_cost_centimes=10)
    assert result.error_code is ErrorCode.UPSTREAM_TIMEOUT
    assert stopped.is_set() and result.uncertain_cost and len(provider.requests) == 1


async def test_missing_provider_does_not_claim_a_charge_or_advice(settings: Settings) -> None:
    original = graph(settings, Provider())
    result = await CampaignAnalysisGraph(
        provider=None, limits=original.limits, policy=original.policy
    ).run(context(settings), reserved_cost_centimes=10)
    assert result.error_code is ErrorCode.DEPENDENCY_UNAVAILABLE
    assert result.cost_centimes == 0 and not result.uncertain_cost and result.diagnosis is None


async def test_changed_state_discards_paid_advice(settings: Settings) -> None:
    repository = MemoryRecommendations(context(settings))

    class ChangedProvider(Provider):
        async def generate(self, request: LlmRequest) -> LlmResponse:
            result = await super().generate(request)
            repository.context = replace(
                repository.context,
                campaign=replace(repository.context.campaign, fingerprint="changed-binding"),
            )
            return result

    provider = ChangedProvider()
    with pytest.raises(ApplicationError) as error:
        await execute(usecase(settings, repository, provider), repository)
    assert error.value.code is ErrorCode.STATE_CONFLICT
    row = next(iter(repository.runs.values()))
    assert row.status == "FAILED" and row.diagnosis is None and row.cost_centimes == provider.cost


@pytest.mark.parametrize("conflict", ["changed_window", "expired"])
async def test_idempotency_conflict_never_repeats_provider(
    settings: Settings, conflict: str
) -> None:
    repository, provider = MemoryRecommendations(context(settings)), Provider()
    service = usecase(settings, repository, provider)
    await execute(service, repository)
    key = next(iter(repository.runs))
    if conflict == "expired":
        repository.runs[key] = replace(repository.runs[key], expires_at=repository.context.as_of)
    else:
        repository.context = replace(
            repository.context,
            date_start=(
                date.fromisoformat(repository.context.date_start) - timedelta(days=1)
            ).isoformat(),
        )
    with pytest.raises(ApplicationError) as error:
        await execute(service, repository)
    assert error.value.code is ErrorCode.STATE_CONFLICT and len(provider.requests) == 1


@pytest.mark.parametrize("offset", [-1, 0, 1])
async def test_budget_change_interval_is_enforced_in_model_output(
    settings: Settings, offset: int
) -> None:
    value, policy = context(settings), analysis_policy(settings)
    current = policy.minimum_budget_centimes
    suggested = current + 1
    facts = replace(
        value.campaign,
        current_budget_centimes=current,
        seller_active_budget_centimes=current,
        last_budget_change_at=value.as_of
        - timedelta(hours=policy.minimum_hours_between_changes, microseconds=offset),
    )
    evidence = dict(value.evidence)
    evidence["budget.current_centimes"] = Metric(current, "centimes")
    evidence["budget.seller_active_centimes"] = Metric(current, "centimes")
    value = replace(value, campaign=facts, evidence=tuple(evidence.items()))
    prompt = json.loads(safe_prompt(value, policy))
    output = payload(prompt, kind="INCREASE_BUDGET")
    output["recommendations"][0] |= {
        "requires_approval": True,
        "suggested_change": {"daily_budget_centimes": suggested},
        "evidence": prompt["evidence"],
    }
    provider = Provider()
    provider.raw = json.dumps(output)
    result = await graph(settings, provider).run(value, reserved_cost_centimes=10)
    assert (result.error_code is ErrorCode.AI_POLICY_REJECTED) is (offset < 0)
    if offset >= 0:
        assert result.diagnosis is not None
        assert result.diagnosis.recommendations[0].requires_approval
        # Valid advice with falsified budget evidence must still be refused.
        evidence["budget.current_centimes"] = Metric(current + 1, "centimes")
        mismatch = replace(value, evidence=tuple(evidence.items()))
        changed = json.loads(safe_prompt(mismatch, policy))
        output["recommendations"][0]["evidence"] = changed["evidence"]
        provider.raw = json.dumps(output)
        assert (
            await graph(settings, provider).run(mismatch, reserved_cost_centimes=10)
        ).error_code is ErrorCode.AI_POLICY_REJECTED


async def test_safe_lifecycle_events_exclude_model_content(
    settings: Settings, caplog: pytest.LogCaptureFixture
) -> None:
    from marketing_ai.core.logging import SafeFormatter

    repository, provider = MemoryRecommendations(context(settings)), Provider()
    caplog.set_level("INFO", logger="marketing_ai.application.recommendations.analyze_campaign")
    await execute(usecase(settings, repository, provider), repository)
    records = [record for record in caplog.records if record.msg.startswith("campaign_analysis_")]
    assert [record.msg for record in records] == [
        "campaign_analysis_reserved",
        "campaign_analysis_complete",
    ]
    formatted = [json.loads(SafeFormatter(json_output=True).format(record)) for record in records]
    assert [item["event"] for item in formatted] == [record.msg for record in records]
    assert all("request_id" in item and "correlation_id" in item for item in formatted)
    assert all("prompt" not in item and "seller_id" not in item for item in formatted)
