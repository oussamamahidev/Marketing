"""Parse untrusted model JSON then apply deterministic policy and constraint checks."""

from __future__ import annotations

from pydantic import ValidationError

from marketing_ai.ai.schemas import CampaignProposal, CampaignStrategy, screen_ad_copy
from marketing_ai.core.errors import ErrorCode
from marketing_ai.infrastructure.llm.provider import LlmResponse


def validate_proposal(state: dict[str, object], *, prompt_version: str) -> dict[str, object]:
    try:
        strategy = CampaignStrategy.model_validate_json(str(state["raw_output"]))
    except KeyError, ValidationError, ValueError:
        return {"error_code": ErrorCode.INVALID_AI_OUTPUT.value}
    command = state["command"]
    expected = (
        strategy.objective == getattr(command, "objective")
        and strategy.daily_budget_centimes == getattr(command, "daily_budget_centimes")
        and tuple(strategy.targeting.locations) == getattr(command, "locations")
        and strategy.creative_id == getattr(command, "creative_id")
    )
    if not expected:
        return {"error_code": ErrorCode.INVALID_AI_OUTPUT.value}
    reason = screen_ad_copy(strategy)
    if reason is not None:
        return {"error_code": ErrorCode.AI_POLICY_REJECTED.value, "policy_reason": reason.value}
    response = state["response"]
    if not isinstance(response, LlmResponse):
        return {"error_code": ErrorCode.INVALID_AI_OUTPUT.value}
    proposal = CampaignProposal.model_validate(
        strategy.model_dump()
        | {"prompt_version": prompt_version, "model_version": response.model_version}
    )
    return {"proposal": proposal, "error_code": None, "policy_reason": None}
