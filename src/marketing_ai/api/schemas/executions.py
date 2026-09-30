"""Public safe representation of a campaign publication attempt."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class CampaignExecutionOut(BaseModel):
    execution_id: UUID
    draft_id: UUID
    approval_id: UUID
    status: str
    requested_at: datetime
    updated_at: datetime | None
    external_campaign_id: str | None
    external_ad_set_id: str | None
    external_creative_id: str | None
    external_ad_id: str | None
    external_status: str | None
    failure_code: str | None
