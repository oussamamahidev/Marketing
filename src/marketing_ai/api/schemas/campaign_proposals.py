"""Transport schemas for manually authored campaign proposal drafts."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field

from marketing_ai.domain.advertising.enums import CampaignObjective


class CreateCampaignProposalBody(BaseModel):
    product_id: UUID
    creative_id: UUID
    ad_account_id: Annotated[str, Field(min_length=1, max_length=255)]
    goal: Annotated[str, Field(min_length=1, max_length=32)]
    budget_centimes: int
    instructions: str = ""


class CampaignProposalOut(BaseModel):
    draft_id: UUID
    product_id: UUID
    creative_id: UUID
    ad_account_id: str
    goal: str
    budget_centimes: int
    instructions: str
    status: str
    version: int
    created_at: datetime
    updated_at: datetime


class GenerateAiCampaignProposalBody(BaseModel):
    product_id: UUID
    creative_id: UUID
    ad_account_id: Annotated[str, Field(min_length=1, max_length=255)]
    objective: CampaignObjective
    daily_budget_centimes: int
    locations: tuple[str, ...] = ("MA",)
    instructions: str = ""


class AiCampaignProposalOut(CampaignProposalOut):
    ai_proposal: dict[str, object]
    ai_prompt_version: str
    ai_model_version: str
    ai_input_tokens: int
    ai_output_tokens: int
    ai_estimated_cost_centimes: int
