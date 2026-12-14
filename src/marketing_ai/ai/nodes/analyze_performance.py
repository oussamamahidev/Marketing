"""Bounded structured provider call over allowlisted aggregate evidence.

Owns timeout, usage accounting and safe error translation, not finance or writes.
Uses the existing LLM port/metrics; the analysis graph and failure evaluations
exercise it without provider network access.
"""

import asyncio
import json
from pathlib import Path
from time import perf_counter
from typing import Any

from marketing_ai.ai.analysis_schemas import CampaignDiagnosis, caveats
from marketing_ai.core.errors import ErrorCode
from marketing_ai.domain.advertising.diagnosis import (
    CAUSES,
    SUMMARIES,
    DiagnosisContext,
    DiagnosisPolicy,
    allowed_types,
    classify,
    signal_evidence,
)
from marketing_ai.infrastructure.llm.metrics import REQUEST_DURATION, REQUESTS
from marketing_ai.infrastructure.llm.provider import (
    LlmFailure,
    LlmProviderError,
    LlmRequest,
    LlmResponse,
    StructuredLlmProvider,
)

PROMPT_VERSION = "p17-campaign-analysis-v1"
SYSTEM_PROMPT = Path(__file__).parents[1].joinpath("prompts/campaign_analysis.md").read_text()


def safe_prompt(context: DiagnosisContext, policy: DiagnosisPolicy) -> str:
    signal = classify(context, policy)
    return json.dumps(
        {
            "signal": signal.value,
            "summary": SUMMARIES[signal],
            "cause_statement": CAUSES.get(signal),
            "required_evidence_ids": signal_evidence(signal),
            "evidence": context.canonical_evidence(),
            "caveats": caveats(context),
            "allowed_recommendation_types": sorted(kind.value for kind in allowed_types(signal)),
            "constraints": {
                "minimum_budget_centimes": policy.minimum_budget_centimes,
                "maximum_budget_centimes": policy.maximum_budget_centimes,
                "seller_budget_ceiling_centimes": policy.seller_budget_ceiling_centimes,
                "maximum_increase_pct": str(policy.maximum_increase_pct),
                "minimum_hours_between_changes": policy.minimum_hours_between_changes,
            },
            "response_schema": CampaignDiagnosis.model_json_schema(),
        },
        sort_keys=True,
        separators=(",", ":"),
    )


async def analyze_performance(
    state: dict[str, Any],
    *,
    provider: StructuredLlmProvider | None,
    context: DiagnosisContext,
    policy: DiagnosisPolicy,
    max_input_tokens: int,
    max_output_tokens: int,
    timeout_seconds: int,
) -> dict[str, Any]:
    if provider is None:
        return {"error_code": ErrorCode.DEPENDENCY_UNAVAILABLE.value}
    if state["cost_centimes"] >= state["reserved_cost_centimes"]:
        return {"error_code": ErrorCode.AI_BUDGET_EXCEEDED.value}
    prompt = safe_prompt(context, policy)
    remaining_input = max_input_tokens - state["input_tokens"]
    remaining_output = max_output_tokens - state["output_tokens"]
    # UTF-8 byte count is a conservative input bound, not a provider tokenizer claim.
    if len((SYSTEM_PROMPT + prompt).encode()) > remaining_input or remaining_output <= 0:
        return {"error_code": ErrorCode.INVALID_AI_OUTPUT.value}
    request = LlmRequest(
        SYSTEM_PROMPT, prompt, remaining_input, remaining_output, timeout_seconds, ()
    )
    started, outcome = perf_counter(), "failure"
    update: dict[str, Any] = {"attempt": state["attempt"] + 1, "uncertain_cost": True}
    try:
        async with asyncio.timeout(timeout_seconds):
            response = await provider.generate(request)
        if (
            not isinstance(response, LlmResponse)
            or not isinstance(response.content, str)
            or not isinstance(response.model_version, str)
            or not response.model_version.strip()
            or len(response.model_version) > 128
            or any(
                type(value) is not int or value < 0
                for value in (
                    response.input_tokens,
                    response.output_tokens,
                    response.estimated_cost_centimes,
                )
            )
            or response.input_tokens > remaining_input
            or response.output_tokens > remaining_output
        ):
            update["error_code"] = ErrorCode.UPSTREAM_INVALID_RESPONSE.value
            return update
        update |= {
            "input_tokens": state["input_tokens"] + response.input_tokens,
            "output_tokens": state["output_tokens"] + response.output_tokens,
            "cost_centimes": state["cost_centimes"] + response.estimated_cost_centimes,
            "model_versions": tuple(
                sorted(set(state["model_versions"]) | {response.model_version})
            ),
            "uncertain_cost": False,
        }
        if update["cost_centimes"] > state["reserved_cost_centimes"]:
            update["error_code"] = ErrorCode.AI_BUDGET_EXCEEDED.value
            update["uncertain_cost"] = True
            return update
        # This derived transport envelope bounds hostile JSON before parsing.
        if len(response.content.encode()) > max_output_tokens * 4:
            update["error_code"] = ErrorCode.INVALID_AI_OUTPUT.value
            return update
        update |= {"raw_output": response.content, "error_code": None}
        outcome = "success"
        return update
    except TimeoutError:
        update["error_code"] = ErrorCode.UPSTREAM_TIMEOUT.value
        return update
    except LlmProviderError as error:
        update["error_code"] = {
            LlmFailure.TIMEOUT: ErrorCode.UPSTREAM_TIMEOUT,
            LlmFailure.UNAVAILABLE: ErrorCode.DEPENDENCY_UNAVAILABLE,
            LlmFailure.RATE_LIMITED: ErrorCode.RATE_LIMITED,
            LlmFailure.INVALID_RESPONSE: ErrorCode.UPSTREAM_INVALID_RESPONSE,
        }[error.failure].value
        return update
    except asyncio.CancelledError:
        raise
    except Exception:
        update["error_code"] = ErrorCode.DEPENDENCY_UNAVAILABLE.value
        return update
    finally:
        REQUESTS.labels(outcome).inc()
        REQUEST_DURATION.labels(outcome).observe(perf_counter() - started)
