"""Call the structured-output provider with delimited, minimal authorized context."""

from __future__ import annotations

import json
from pathlib import Path

from marketing_ai.core.errors import ErrorCode
from marketing_ai.infrastructure.llm.provider import LlmRequest, LlmResponse, StructuredLlmProvider

PROMPT_VERSION = "p10-campaign-strategy-v1"
SYSTEM_PROMPT = Path(__file__).parents[1].joinpath("prompts/campaign_strategy.md").read_text()


def _safe_context(context: object) -> dict[str, object]:
    product = getattr(context, "product", None)
    creative = getattr(context, "creative", None)
    return {
        "product": {
            "id": str(getattr(product, "product_id", "")),
            "title": str(getattr(product, "name", "")),
        },
        "creative": {
            "id": str(getattr(creative, "creative_id", "")),
            "name": str(getattr(creative, "name", "")),
            "media_type": str(getattr(creative, "media_type", "")),
        },
    }


def _valid_response(response: object, request: LlmRequest) -> bool:
    if not isinstance(response, LlmResponse):
        return False
    numeric_values = (
        response.input_tokens,
        response.output_tokens,
        response.estimated_cost_centimes,
    )
    return (
        isinstance(response.content, str)
        and isinstance(response.model_version, str)
        and bool(response.model_version)
        and all(
            isinstance(value, int) and not isinstance(value, bool) and value >= 0
            for value in numeric_values
        )
        and response.input_tokens <= request.max_input_tokens
        and response.output_tokens <= request.max_output_tokens
    )


async def strategy(
    state: dict[str, object], *, provider: StructuredLlmProvider, request: LlmRequest
) -> dict[str, object]:
    command = state["command"]
    constraints = {
        "objective": getattr(command, "objective").value,
        "daily_budget_centimes": getattr(command, "daily_budget_centimes"),
        "currency": "MAD",
        "locations": getattr(command, "locations"),
        "creative_id": str(getattr(command, "creative_id")),
    }
    user_prompt = "AUTHORITATIVE_CONSTRAINTS=" + json.dumps(constraints, sort_keys=True)
    user_prompt += "\nUNTRUSTED_CONTEXT_JSON_BEGIN\n" + json.dumps(
        {
            "context": _safe_context(state["context"]),
            "seller_instructions": getattr(command, "instructions"),
        },
        sort_keys=True,
    )
    user_prompt += "\nUNTRUSTED_CONTEXT_JSON_END"
    response = await provider.generate(
        LlmRequest(
            system_prompt=request.system_prompt,
            user_prompt=user_prompt,
            max_input_tokens=request.max_input_tokens,
            max_output_tokens=request.max_output_tokens,
            timeout_seconds=request.timeout_seconds,
            tool_registry=request.tool_registry,
        )
    )
    if not _valid_response(response, request):
        return {"error_code": ErrorCode.UPSTREAM_INVALID_RESPONSE.value}
    attempt = state.get("attempt", 0)
    return {
        "raw_output": response.content,
        "response": response,
        "attempt": (attempt if isinstance(attempt, int) else 0) + 1,
        "error_code": None,
        "policy_reason": None,
    }
