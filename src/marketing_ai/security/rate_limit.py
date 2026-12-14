"""Distributed HTTP admission for verified tenants and principals.

Owns ephemeral quotas, never authentication, permissions or monetary budgets.
Used by API dependencies; tested by security/test_rate_limits and real Redis.
"""

import asyncio
import logging
from collections.abc import Awaitable
from time import perf_counter
from typing import Protocol, cast
from uuid import UUID

from prometheus_client import Counter, Histogram
from redis.asyncio import Redis
from redis.exceptions import RedisError

from marketing_ai.core.errors import ApplicationError, ErrorCode

logger = logging.getLogger(__name__)
ADMISSIONS = Counter("http_admission_total", "Verified HTTP admission", ("kind", "outcome"))
LATENCY = Histogram("http_admission_seconds", "Redis admission latency", ("kind",))


class RateLimiter(Protocol):
    async def check(self, *, seller_id: UUID, principal_id: UUID, ai: bool) -> None: ...


class UnavailableRateLimiter:
    async def check(self, *, seller_id: UUID, principal_id: UUID, ai: bool) -> None:
        ADMISSIONS.labels("ai" if ai else "authenticated", "unavailable").inc()
        logger.warning("http_admission_unavailable")
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)


# Redis time determines the UTC minute. All checks and increments are atomic;
# denied requests do not consume another quota. Expiry ends at the minute boundary.
# Lua errors do not roll back writes, so validate counters before incrementing any.
# Hash tags keep a seller's keys in one slot if Redis Cluster is introduced later.
ADMIT_SCRIPT = """
local now = tonumber(redis.call('TIME')[1])
local bucket = math.floor(now / 60)
local ttl = 60 - (now % 60)
for i, prefix in ipairs(KEYS) do
    local count = redis.call('GET', prefix .. ':' .. bucket)
    if count and count ~= '0' and not string.match(count, '^[1-9]%d*$') then
        return redis.error_reply('Invalid admission counter')
    end
    if count and tonumber(count) >= tonumber(ARGV[i]) then return 0 end
end
for i, prefix in ipairs(KEYS) do
    local key = prefix .. ':' .. bucket
    redis.call('INCR', key)
    redis.call('EXPIRE', key, ttl)
end
return 1
"""


class RedisRateLimiter:
    def __init__(
        self,
        *,
        client: Redis,
        authenticated_per_minute: int,
        ai_per_minute: int,
        timeout_seconds: int,
    ) -> None:
        if any(
            type(value) is not int or value <= 0
            for value in (authenticated_per_minute, ai_per_minute, timeout_seconds)
        ):
            raise ValueError("Rate admission requires explicit positive configuration")
        self.client = client
        self.authenticated_per_minute = authenticated_per_minute
        self.ai_per_minute = ai_per_minute
        self.timeout_seconds = timeout_seconds

    async def check(self, *, seller_id: UUID, principal_id: UUID, ai: bool) -> None:
        if not isinstance(seller_id, UUID) or not isinstance(principal_id, UUID):
            raise ValueError("Admission requires verified UUID identities")
        namespace = f"http:admit:{{{seller_id}}}"
        keys = [f"{namespace}:all:seller", f"{namespace}:all:user:{principal_id}"]
        limits = [self.authenticated_per_minute] * len(keys)
        if ai:
            keys += [f"{namespace}:ai:seller", f"{namespace}:ai:user:{principal_id}"]
            limits += [self.ai_per_minute] * 2
        kind = "ai" if ai else "authenticated"
        started = perf_counter()
        outcome = "unavailable"
        try:
            try:
                async with asyncio.timeout(self.timeout_seconds):
                    result = await cast(
                        Awaitable[object],
                        self.client.eval(
                            ADMIT_SCRIPT, len(keys), *keys, *(str(value) for value in limits)
                        ),
                    )
                if type(result) is not int or result not in {0, 1}:
                    raise ValueError("Invalid admission result")
            except RedisError, OSError, TimeoutError, ValueError, TypeError:
                logger.warning("http_admission_unavailable")
                raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
            if result == 0:
                outcome = "limited"
                logger.info("http_admission_limited")
                raise ApplicationError(ErrorCode.RATE_LIMITED)
            outcome = "admitted"
        except asyncio.CancelledError:
            outcome = "cancelled"
            raise
        finally:
            ADMISSIONS.labels(kind, outcome).inc()
            LATENCY.labels(kind).observe(perf_counter() - started)


def is_ai_request(*, method: str, route_path: str) -> bool:
    """Classify resolved route templates, never seller text or user-supplied IDs."""
    return method == "POST" and route_path in {
        "/api/v1/campaign-proposals/generate",
        "/api/v1/campaigns/{campaign_id}/analyze",
        "/api/v1/assistant/threads/{thread_id}/messages",
    }
