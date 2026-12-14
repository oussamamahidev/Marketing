"""Safe request and response schemas for seller campaign APIs.

PURPOSE: define the small public campaign surface for P14.
RESPONSIBILITY: validate transport data and prevent accidental exposure of raw proposal/Meta fields.
DEPENDENCIES: Pydantic and application campaign status vocabulary.
USED BY: api.v1.campaigns.
TESTED BY: tests/api/test_campaigns.py and tests/security/test_campaign_idor.py.
"""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from marketing_ai.application.campaigns.list_campaigns import CampaignBusinessStatus


class CampaignOut(BaseModel):
    campaign_id: UUID
    product_id: UUID
    ad_account_id: str
    status: CampaignBusinessStatus
    created_at: datetime
    updated_at: datetime
    external_campaign_id: str | None
    external_status: str | None
    failure_code: str | None
    upstream_state_warning: Literal["UPSTREAM_STATE_UNCERTAIN"] | None


class CampaignListOut(BaseModel):
    items: tuple[CampaignOut, ...]
    next_cursor: UUID | None


class CampaignActionOut(BaseModel):
    action: Literal["PAUSE", "RESUME"]
    changed: bool
    campaign: CampaignOut
