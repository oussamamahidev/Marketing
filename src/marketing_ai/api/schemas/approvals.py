"""Safe transport schemas for seller-scoped exact-payload approval decisions."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class ApprovalDecisionBody(BaseModel):
    decision: Literal["APPROVE", "REJECT"]


class ApprovalOut(BaseModel):
    approval_id: UUID
    draft_id: UUID
    proposal_version: int
    payload_hash: str
    status: str
    requested_by: UUID
    requested_at: datetime
    expires_at: datetime
    decided_by: UUID | None
    decided_at: datetime | None
