"""LangGraph state for one bounded, non-autonomous proposal generation run."""

from __future__ import annotations

from typing import TypedDict

from marketing_ai.ai.schemas import CampaignProposal
from marketing_ai.infrastructure.llm.provider import LlmResponse


class CampaignCreationState(TypedDict, total=False):
    command: object
    context: object
    raw_output: str
    response: LlmResponse
    proposal: CampaignProposal
    attempt: int
    error_code: str | None
    policy_reason: str | None
    approval_required: bool
