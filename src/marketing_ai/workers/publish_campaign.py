"""Worker orchestration for one prepared publication; queue delivery remains infrastructure-owned."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime
from uuid import UUID

from marketing_ai.application.campaigns.publish import PublishCampaign
from marketing_ai.domain.advertising.entities import CampaignExecution


async def run_publication(
    *,
    service: PublishCampaign,
    commit: Callable[[], Awaitable[None]],
    seller_id: UUID,
    execution_id: UUID,
    now: datetime,
) -> CampaignExecution:
    """Claim durably before calling Meta, then persist its final safe state."""
    claim = await service.claim(seller_id=seller_id, execution_id=execution_id, now=now)
    await commit()
    if not claim.claimed:
        return claim.execution
    result = await service.dispatch(seller_id=seller_id, execution_id=execution_id, now=now)
    await commit()
    return result
