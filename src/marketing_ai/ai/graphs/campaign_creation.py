"""Bounded LangGraph workflow: load context, strategize, validate, terminate."""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph

from marketing_ai.ai.nodes.approval import approval_boundary
from marketing_ai.ai.nodes.load_context import AuthorizedContextLoader, load_context
from marketing_ai.ai.nodes.strategy import PROMPT_VERSION, SYSTEM_PROMPT, strategy
from marketing_ai.ai.nodes.validate_proposal import validate_proposal
from marketing_ai.ai.state import CampaignCreationState
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.core.telemetry import traced
from marketing_ai.domain.advertising.policies import AdvertisingPolicyConfig
from marketing_ai.infrastructure.llm.provider import (
    READ_ONLY_TOOL_REGISTRY,
    LlmFailure,
    LlmProviderError,
    LlmRequest,
    StructuredLlmProvider,
)
from marketing_ai.observability.metrics import AI_INVALID, safe_record


@dataclass(frozen=True)
class GraphLimits:
    max_steps: int
    max_structured_output_retries: int
    request_timeout_seconds: int
    max_input_tokens: int
    max_output_tokens: int


class CampaignCreationGraph:
    def __init__(
        self,
        *,
        loader: AuthorizedContextLoader,
        provider: StructuredLlmProvider,
        limits: GraphLimits,
        eligibility_policy: AdvertisingPolicyConfig,
    ) -> None:
        self._limits = limits
        request = LlmRequest(
            SYSTEM_PROMPT,
            "",
            limits.max_input_tokens,
            limits.max_output_tokens,
            limits.request_timeout_seconds,
            READ_ONLY_TOOL_REGISTRY,
        )
        graph = StateGraph(CampaignCreationState)

        async def run_load_context(state: CampaignCreationState) -> dict[str, object]:
            return await load_context(cast(dict[str, object], state), loader, eligibility_policy)

        graph.add_node("load_context", run_load_context)

        async def run_strategy(state: CampaignCreationState) -> dict[str, object]:
            try:
                return await strategy(
                    cast(dict[str, object], state), provider=provider, request=request
                )
            except LlmProviderError as error:
                code = {
                    LlmFailure.UNAVAILABLE: ErrorCode.DEPENDENCY_UNAVAILABLE,
                    LlmFailure.TIMEOUT: ErrorCode.UPSTREAM_TIMEOUT,
                    LlmFailure.RATE_LIMITED: ErrorCode.RATE_LIMITED,
                    LlmFailure.INVALID_RESPONSE: ErrorCode.UPSTREAM_INVALID_RESPONSE,
                }[error.failure]
                return {"error_code": code.value}

        graph.add_node("strategy", run_strategy)
        graph.add_node("approval", lambda state: approval_boundary(cast(dict[str, object], state)))

        def run_validation(state: CampaignCreationState) -> dict[str, object]:
            result = validate_proposal(
                cast(dict[str, object], state), prompt_version=PROMPT_VERSION
            )
            if result.get("error_code") == ErrorCode.INVALID_AI_OUTPUT.value:
                safe_record(lambda: AI_INVALID.labels("proposal").inc())
            return result

        graph.add_node("validate", run_validation)
        graph.add_edge(START, "load_context")

        def after_load_context(state: CampaignCreationState) -> str:
            return END if state.get("error_code") is not None else "strategy"

        def after_strategy(state: CampaignCreationState) -> str:
            return END if state.get("error_code") is not None else "validate"

        def after_validation(state: CampaignCreationState) -> str:
            if (
                state.get("error_code") == ErrorCode.INVALID_AI_OUTPUT.value
                and state.get("attempt", 0) <= limits.max_structured_output_retries
            ):
                return "strategy"
            return END if state.get("error_code") is not None else "approval"

        graph.add_conditional_edges(
            "load_context", after_load_context, {"strategy": "strategy", END: END}
        )
        graph.add_conditional_edges("strategy", after_strategy, {"validate": "validate", END: END})
        graph.add_conditional_edges(
            "validate", after_validation, {"strategy": "strategy", "approval": "approval", END: END}
        )
        graph.add_edge("approval", END)
        self._graph = graph.compile()

    @traced("graph.proposal")
    async def run(self, command: object) -> CampaignCreationState:
        try:
            return cast(
                CampaignCreationState,
                await self._graph.ainvoke(
                    {"command": command, "attempt": 0}, {"recursion_limit": self._limits.max_steps}
                ),
            )
        except GraphRecursionError:
            raise ApplicationError(ErrorCode.INVALID_AI_OUTPUT) from None
