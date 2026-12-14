"""Ephemeral owner-token leases and atomic seller/account rate budgets.

Locks reduce duplicate reads; snapshot uniqueness is enforced by PostgreSQL.
Only fixed Lua scripts run, never seller-provided scripts. Used by sync workers;
tested by campaign sync, outage, and real Redis tests.
"""

from collections.abc import AsyncIterator, Awaitable
from contextlib import asynccontextmanager
from datetime import datetime
from decimal import Decimal
from hashlib import sha256
from secrets import token_hex
from typing import cast

from redis.asyncio import Redis
from redis.exceptions import RedisError

from marketing_ai.application.campaigns.sync_performance import SyncTarget
from marketing_ai.core.errors import ApplicationError, ErrorCode

_RELEASE = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
    return redis.call('DEL', KEYS[1])
end
return 0
"""
_RATE = """
local seller = tonumber(redis.call('GET', KEYS[1]) or '0')
local account = tonumber(redis.call('GET', KEYS[2]) or '0')
local cap = tonumber(ARGV[1])
if seller >= cap or account >= cap then return 0 end
redis.call('INCR', KEYS[1])
redis.call('INCR', KEYS[2])
redis.call('EXPIRE', KEYS[1], ARGV[2])
redis.call('EXPIRE', KEYS[2], ARGV[2])
return 1
"""


def buffered_request_capacity(requests_per_minute: int, buffer_pct: Decimal) -> int:
    """Floor the exact buffered quota independently of the ambient Decimal context."""
    numerator, denominator = buffer_pct.as_integer_ratio()
    return requests_per_minute * (100 * denominator - numerator) // (100 * denominator)


class RedisSyncCoordination:
    def __init__(
        self, *, client: Redis, lock_ttl_seconds: int, requests_per_minute: int, buffer_pct: Decimal
    ) -> None:
        self.client = client
        self.lock_ttl_seconds = lock_ttl_seconds
        self.capacity = buffered_request_capacity(requests_per_minute, buffer_pct)
        if lock_ttl_seconds <= 0 or self.capacity <= 0:
            raise ValueError("Sync lease/rate capacity must remain positive after buffer")

    @asynccontextmanager
    async def lease(self, *, target: SyncTarget, bucket: datetime) -> AsyncIterator[bool]:
        key = f"sync:lease:{target.seller_id}:{target.campaign_id}:{int(bucket.timestamp())}"
        token = token_hex()
        try:
            acquired = bool(await self.client.set(key, token, nx=True, ex=self.lock_ttl_seconds))
        except RedisError, OSError:
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
        try:
            yield acquired
        finally:
            if acquired:
                try:
                    await cast(Awaitable[object], self.client.eval(_RELEASE, 1, key, token))
                except RedisError, OSError:
                    # Expiry is sufficient; do not mask a committed snapshot/read error.
                    pass

    async def check_rate(self, *, target: SyncTarget, now: datetime) -> None:
        # Seconds per minute is a unit conversion, not an invented policy cadence.
        window = int(now.timestamp()) // 60
        account = sha256(target.external_account_id.encode()).hexdigest()
        try:
            allowed = await cast(
                Awaitable[object],
                self.client.eval(
                    _RATE,
                    2,
                    f"sync:rate:seller:{target.seller_id}:{window}",
                    f"sync:rate:account:{target.seller_id}:{account}:{window}",
                    str(self.capacity),
                    "60",
                ),
            )
        except RedisError, OSError:
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
        if allowed != 1:
            raise ApplicationError(ErrorCode.RATE_LIMITED)
