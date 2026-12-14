"""Strict assistant transport schemas; text cannot supply tools or approval.

API validates these shapes before admission; SSE/security tests challenge them.
"""

from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from marketing_ai.application.assistant.router import AssistantCommand, AssistantIntent
from marketing_ai.application.proposals.generate_ai_proposal import GenerateAiProposalCommand
from marketing_ai.domain.advertising.enums import CampaignObjective


class ProposalInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_id: UUID
    creative_id: UUID
    ad_account_id: Annotated[str, Field(min_length=1, max_length=255)]
    objective: CampaignObjective
    daily_budget_centimes: Annotated[int, Field(strict=True)]
    locations: tuple[str, ...] = ("MA",)


class SendMessageBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    intent: AssistantIntent
    text: Annotated[str, Field(min_length=1)]
    campaign_id: UUID | None = None
    date_start: date | None = None
    date_end: date | None = None
    proposal: ProposalInput | None = None

    @model_validator(mode="after")
    def consistent(self) -> "SendMessageBody":
        if self.intent is AssistantIntent.START_PROPOSAL:
            if self.proposal is None or any(
                value is not None for value in (self.campaign_id, self.date_start, self.date_end)
            ):
                raise ValueError("Proposal input is required")
        elif self.campaign_id is None or self.proposal is not None:
            raise ValueError("Campaign input is required")
        elif self.intent is AssistantIntent.INSPECT_METRICS:
            if self.date_start is None or self.date_end is None or self.date_start >= self.date_end:
                raise ValueError("An ordered reporting range is required")
        elif self.date_start is not None or self.date_end is not None:
            raise ValueError("Dates belong to metrics requests")
        return self

    def command(self) -> AssistantCommand:
        proposal = (
            None
            if self.proposal is None
            else GenerateAiProposalCommand(
                product_id=self.proposal.product_id,
                creative_id=self.proposal.creative_id,
                ad_account_id=self.proposal.ad_account_id,
                objective=self.proposal.objective,
                daily_budget_centimes=self.proposal.daily_budget_centimes,
                locations=self.proposal.locations,
                instructions=self.text,
            )
        )
        return AssistantCommand(
            self.intent, self.text, self.campaign_id, self.date_start, self.date_end, proposal
        )


class AssistantEvent(BaseModel):
    type: Literal["status", "text", "proposal_ready", "recommendation_ready", "error", "done"]
    operation_id: UUID
    request_id: UUID
    data: dict[str, object]
