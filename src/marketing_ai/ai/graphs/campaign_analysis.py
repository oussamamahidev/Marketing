"""Bounded read-only LangGraph diagnosis over previously authorized evidence.

Owns graph termination and structured retries, not persistence/authorization or
campaign actions. Uses domain policy, strict schemas and the existing LLM port;
tested by AI evaluations and unit failure/usage tests.
"""

from dataclasses import dataclass
from typing import Any, TypedDict

from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from marketing_ai.ai.analysis_schemas import CampaignDiagnosis, validate_grounding
from marketing_ai.ai.graphs.campaign_creation import GraphLimits
from marketing_ai.ai.nodes.analyze_performance import analyze_performance
from marketing_ai.ai.nodes.load_campaign_metrics import load_campaign_metrics
from marketing_ai.core.errors import ErrorCode
from marketing_ai.core.telemetry import traced
from marketing_ai.domain.advertising.diagnosis import DiagnosisContext, DiagnosisPolicy
from marketing_ai.infrastructure.llm.provider import StructuredLlmProvider
from marketing_ai.observability.metrics import AI_INVALID, safe_record


class AnalysisState(TypedDict, total=False):
    context: DiagnosisContext
    diagnosis: CampaignDiagnosis | None
    signal: object
    attempt: int
    input_tokens: int
    output_tokens: int
    cost_centimes: int
    uncertain_cost: bool
    model_versions: tuple[str, ...]
    reserved_cost_centimes: int
    error_code: str | None
    raw_output: str


@dataclass(frozen=True)
class AnalysisGraphResult:
    diagnosis: CampaignDiagnosis | None
    error_code: ErrorCode | None
    input_tokens: int
    output_tokens: int
    cost_centimes: int
    uncertain_cost: bool
    model_versions: tuple[str, ...]


class CampaignAnalysisGraph:
    def __init__(
        self,
        *,
        provider: StructuredLlmProvider | None,
        limits: GraphLimits,
        policy: DiagnosisPolicy,
    ) -> None:
        if (
            any(
                type(value) is not int or value <= 0
                for value in (
                    limits.max_steps,
                    limits.request_timeout_seconds,
                    limits.max_input_tokens,
                    limits.max_output_tokens,
                )
            )
            or type(limits.max_structured_output_retries) is not int
            or limits.max_structured_output_retries < 0
        ):
            raise ValueError("Analysis graph requires configured bounded limits")
        self.provider, self.limits, self.policy = provider, limits, policy

    @traced("graph.analysis")
    async def run(
        self, context: DiagnosisContext, *, reserved_cost_centimes: int
    ) -> AnalysisGraphResult:
        initial_state: AnalysisState = {
            "attempt": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "cost_centimes": 0,
            "uncertain_cost": False,
            "model_versions": (),
            "reserved_cost_centimes": reserved_cost_centimes,
        }
        observed: dict[str, Any] = dict(initial_state)
        graph = StateGraph(AnalysisState)

        def load(state: AnalysisState) -> dict[str, Any]:
            return dict(state) | load_campaign_metrics(context, self.policy)

        async def analyze(state: AnalysisState) -> dict[str, Any]:
            result = dict(state) | await analyze_performance(
                dict(state),
                provider=self.provider,
                context=context,
                policy=self.policy,
                max_input_tokens=self.limits.max_input_tokens,
                max_output_tokens=self.limits.max_output_tokens,
                timeout_seconds=self.limits.request_timeout_seconds,
            )
            observed.update(result)
            return result

        def validate(state: AnalysisState) -> dict[str, Any]:
            try:
                diagnosis = CampaignDiagnosis.model_validate_json(state["raw_output"])
            except ValidationError, ValueError:
                safe_record(lambda: AI_INVALID.labels("analysis").inc())
                return dict(state) | {"error_code": ErrorCode.INVALID_AI_OUTPUT.value}
            if not validate_grounding(diagnosis, context, self.policy):
                return dict(state) | {"error_code": ErrorCode.AI_POLICY_REJECTED.value}
            return dict(state) | {"diagnosis": diagnosis, "error_code": None}

        graph.add_node("load_campaign_metrics", load)
        graph.add_node("analyze_performance", analyze)
        graph.add_node("validate_grounding", validate)
        graph.add_edge(START, "load_campaign_metrics")
        graph.add_conditional_edges(
            "load_campaign_metrics",
            lambda value: END if value.get("diagnosis") is not None else "analyze_performance",
        )
        graph.add_conditional_edges(
            "analyze_performance",
            lambda value: END if value.get("error_code") is not None else "validate_grounding",
        )
        graph.add_conditional_edges(
            "validate_grounding",
            lambda value: (
                "analyze_performance"
                if value.get("error_code") == ErrorCode.INVALID_AI_OUTPUT.value
                and value["attempt"] <= self.limits.max_structured_output_retries
                else END
            ),
        )
        try:
            result = await graph.compile().ainvoke(
                initial_state, {"recursion_limit": self.limits.max_steps}
            )
        except GraphRecursionError:
            result = observed | {
                "error_code": ErrorCode.INVALID_AI_OUTPUT.value,
                "uncertain_cost": True,
            }
        code = result.get("error_code")
        return AnalysisGraphResult(
            result.get("diagnosis"),
            None if code is None else ErrorCode(code),
            result["input_tokens"],
            result["output_tokens"],
            result["cost_centimes"],
            result["uncertain_cost"],
            tuple(result["model_versions"]),
        )
