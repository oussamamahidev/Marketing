"""Bounded keyset reads of persisted owned advisory diagnoses, never actions."""

from dataclasses import dataclass
from uuid import UUID

from marketing_ai.application.recommendations.contracts import (
    AnalysisLimits,
    AnalysisRun,
    RecommendationRepository,
)
from marketing_ai.core.errors import ApplicationError, ErrorCode


@dataclass(frozen=True)
class RecommendationPage:
    items: tuple[AnalysisRun, ...]
    next_cursor: UUID | None


class ListRecommendations:
    def __init__(self, repository: RecommendationRepository, limits: AnalysisLimits) -> None:
        self.repository, self.limits = repository, limits

    async def execute(
        self,
        *,
        seller_id: UUID,
        campaign_id: UUID,
        cursor: UUID | None = None,
        limit: int | None = None,
    ) -> RecommendationPage:
        size = self.limits.default_page_size if limit is None else limit
        if (
            not isinstance(seller_id, UUID)
            or not isinstance(campaign_id, UUID)
            or (cursor is not None and not isinstance(cursor, UUID))
            or type(size) is not int
            or not 0 < size <= self.limits.maximum_page_size
        ):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        if (
            await self.repository.campaign_facts(seller_id=seller_id, campaign_id=campaign_id)
            is None
        ):
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        rows = await self.repository.list(
            seller_id=seller_id, campaign_id=campaign_id, cursor=cursor, limit=size + 1
        )
        if any(row.seller_id != seller_id or row.campaign_id != campaign_id for row in rows):
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        selected = rows[:size]
        return RecommendationPage(selected, selected[-1].run_id if len(rows) > size else None)
