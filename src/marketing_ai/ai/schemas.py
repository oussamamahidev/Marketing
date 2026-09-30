"""Strict AI strategy schemas and deterministic copy policy screening."""

from __future__ import annotations

import re
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from marketing_ai.domain.advertising.enums import CallToAction, CampaignObjective


class CopyPolicyReason(StrEnum):
    PROHIBITED_CATEGORY = "PROHIBITED_CATEGORY"
    RESTRICTED_CATEGORY = "RESTRICTED_CATEGORY"
    PERSONAL_ATTRIBUTE = "PERSONAL_ATTRIBUTE"
    UNSUPPORTED_HEALTH_CLAIM = "UNSUPPORTED_HEALTH_CLAIM"
    UNSUPPORTED_FINANCIAL_CLAIM = "UNSUPPORTED_FINANCIAL_CLAIM"
    ABSOLUTE_SUPERLATIVE = "ABSOLUTE_SUPERLATIVE"


class TargetingConstraints(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    locations: list[str]

    def model_post_init(self, __context: object) -> None:
        if not self.locations or any(not value.strip() for value in self.locations):
            raise ValueError("targeting requires at least one non-empty location")


class CampaignStrategy(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    objective: CampaignObjective
    daily_budget_centimes: Annotated[StrictInt, Field(gt=0)]
    currency: Literal["MAD"]
    targeting: TargetingConstraints
    creative_id: UUID
    headline: Annotated[str, Field(min_length=1)]
    primary_text: Annotated[str, Field(min_length=1)]
    call_to_action: CallToAction
    explanation: Annotated[str, Field(min_length=1)]
    evidence: Annotated[list[str], Field(min_length=1)]


class CampaignProposal(CampaignStrategy):
    prompt_version: Annotated[str, Field(min_length=1)]
    model_version: Annotated[str, Field(min_length=1)]


def screen_ad_copy(proposal: CampaignStrategy) -> CopyPolicyReason | None:
    copy = f"{proposal.headline}\n{proposal.primary_text}".casefold()
    rules = (
        (CopyPolicyReason.PROHIBITED_CATEGORY, r"\b(weapon|gun|tobacco|adult content)\b"),
        (CopyPolicyReason.RESTRICTED_CATEGORY, r"\b(alcohol|gambling)\b"),
        (CopyPolicyReason.PERSONAL_ATTRIBUTE, r"\byou (are|have) (pregnant|overweight|diabetic)\b"),
        (CopyPolicyReason.UNSUPPORTED_HEALTH_CLAIM, r"\b(cures?|guaranteed health result)\b"),
        (
            CopyPolicyReason.UNSUPPORTED_FINANCIAL_CLAIM,
            r"\b(guaranteed (profit|returns?)|risk-free investment)\b",
        ),
        (CopyPolicyReason.ABSOLUTE_SUPERLATIVE, r"\b(best|number one|#1|guaranteed)\b"),
    )
    return next((reason for reason, pattern in rules if re.search(pattern, copy)), None)
