"""SQLAlchemy mapped models."""

from marketing_ai.infrastructure.database.models.approvals import ApprovalModel
from marketing_ai.infrastructure.database.models.campaigns import CampaignDraftModel
from marketing_ai.infrastructure.database.models.executions import CampaignExecutionModel
from marketing_ai.infrastructure.database.models.idempotency import IdempotencyRecordModel
from marketing_ai.infrastructure.database.models.meta import (
    MetaAdAccountLinkModel,
    MetaConnectionModel,
)

__all__ = [
    "ApprovalModel",
    "CampaignDraftModel",
    "CampaignExecutionModel",
    "IdempotencyRecordModel",
    "MetaAdAccountLinkModel",
    "MetaConnectionModel",
]
