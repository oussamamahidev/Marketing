"""Explicit HTTP admission port double for non-Redis tests.

Preserves named quotas; never selected by environment or production composition.
Distributed atomicity/expiry/error behavior is proven with real Redis separately.
"""

from time import time
from uuid import UUID

from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode


class MemoryRateLimiter:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.counts: dict[tuple[object, ...], int] = {}

    async def check(self, *, seller_id: UUID, principal_id: UUID, ai: bool) -> None:
        minute = int(time()) // 60
        keys = [(minute, seller_id, "all"), (minute, seller_id, principal_id, "all")]
        limits = [self.settings.RATE_LIMIT_AUTHENTICATED_PER_MINUTE] * 2
        if ai:
            keys += [(minute, seller_id, "ai"), (minute, seller_id, principal_id, "ai")]
            limits += [self.settings.RATE_LIMIT_AI_ENDPOINTS_PER_MINUTE] * 2
        if any(self.counts.get(key, 0) >= limit for key, limit in zip(keys, limits, strict=True)):
            raise ApplicationError(ErrorCode.RATE_LIMITED)
        for key in keys:
            self.counts[key] = self.counts.get(key, 0) + 1
