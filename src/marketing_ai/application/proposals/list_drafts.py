"""List seller-owned campaign proposals with configuration-backed cursor limits."""

from dataclasses import dataclass
from uuid import UUID

from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.repositories import (
    CampaignProposalRecord,
    CampaignProposalRepository,
)


@dataclass(frozen=True)
class ProposalPagination:
    default_page_size: int
    maximum_page_size: int

    def __post_init__(self) -> None:
        if (
            isinstance(self.default_page_size, bool)
            or isinstance(self.maximum_page_size, bool)
            or not isinstance(self.default_page_size, int)
            or not isinstance(self.maximum_page_size, int)
            or not 0 < self.default_page_size <= self.maximum_page_size
        ):
            raise ValueError("Proposal pagination limits must be positive and ordered")


class ListDrafts:
    def __init__(
        self, repository: CampaignProposalRepository, pagination: ProposalPagination
    ) -> None:
        self._repository = repository
        self._pagination = pagination

    async def execute(
        self, *, seller_id: UUID, after: UUID | None, limit: int | None
    ) -> tuple[CampaignProposalRecord, ...]:
        requested_limit = self._pagination.default_page_size if limit is None else limit
        if (
            not isinstance(seller_id, UUID)
            or (after is not None and not isinstance(after, UUID))
            or isinstance(requested_limit, bool)
            or not isinstance(requested_limit, int)
            or not 1 <= requested_limit <= self._pagination.maximum_page_size
        ):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        return await self._repository.list(seller_id=seller_id, after=after, limit=requested_limit)
