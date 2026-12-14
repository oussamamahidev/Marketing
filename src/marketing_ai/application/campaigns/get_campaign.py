"""Retrieve one safe seller-owned campaign view.

PURPOSE: enforce tenant scope for campaign detail reads.
RESPONSIBILITY: translate a missing seller-scoped record to a canonical error.
DEPENDENCIES: campaign read protocol and application error vocabulary.
USED BY: api.v1.campaigns.
TESTED BY: tests/api/test_campaigns.py and tests/security/test_campaign_idor.py.
"""

from __future__ import annotations

from uuid import UUID

from marketing_ai.application.campaigns.list_campaigns import (
    CampaignReadRepository,
    CampaignView,
    campaign_view,
)
from marketing_ai.core.errors import ApplicationError, ErrorCode


class GetCampaign:
    def __init__(self, repository: CampaignReadRepository) -> None:
        self._repository = repository

    async def execute(self, *, seller_id: UUID, campaign_id: UUID) -> CampaignView:
        if not isinstance(seller_id, UUID) or not isinstance(campaign_id, UUID):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        record = await self._repository.get(seller_id=seller_id, campaign_id=campaign_id)
        if record is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        return campaign_view(record)
