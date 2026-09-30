"""Retrieve one campaign proposal only within its verified seller boundary."""

from uuid import UUID

from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.repositories import (
    CampaignProposalRecord,
    CampaignProposalRepository,
)


class GetDraft:
    def __init__(self, repository: CampaignProposalRepository) -> None:
        self._repository = repository

    async def execute(self, *, seller_id: UUID, draft_id: UUID) -> CampaignProposalRecord:
        draft = await self._repository.get(seller_id=seller_id, draft_id=draft_id)
        if draft is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        return draft
