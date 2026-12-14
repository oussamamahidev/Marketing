"""Lazy, bounded Redis connections for broker-adjacent ephemeral operations.

Application lifespan and task composition own and close each client. No import
I/O, persistent business state, or plaintext credential logging. Tested by P15 resilience.
"""

from typing import cast
from urllib.parse import urlsplit

from redis.asyncio import Redis
from redis.exceptions import RedisError

from marketing_ai.core.config import ConfigurationError, Settings


def redis_url(settings: Settings) -> str:
    value = None if settings.REDIS_URL is None else settings.REDIS_URL.get_secret_value()
    try:
        parsed = urlsplit(value or "")
        valid = (
            parsed.scheme in {"redis", "rediss"}
            and bool(parsed.hostname)
            and not parsed.query
            and not parsed.fragment
            and (not parsed.path or parsed.path[1:].isdigit())
            and (parsed.port is None or 0 < parsed.port <= 65535)
        )
        if settings.ENVIRONMENT in {"staging", "production"}:
            valid = (
                valid and parsed.scheme == "rediss" and bool(parsed.username and parsed.password)
            )
    except ValueError:
        valid = False
    if not valid or not value:
        raise ConfigurationError("REDIS_URL: invalid or missing protected Redis URL")
    return value


def create_redis_client(settings: Settings) -> Redis:
    if settings.REDIS_SOCKET_TIMEOUT_SECONDS is None:
        raise ConfigurationError("REDIS_SOCKET_TIMEOUT_SECONDS: required for Redis integration")
    return cast(
        Redis,
        Redis.from_url(
            redis_url(settings),
            decode_responses=True,
            socket_timeout=settings.REDIS_SOCKET_TIMEOUT_SECONDS,
            socket_connect_timeout=settings.REDIS_SOCKET_TIMEOUT_SECONDS,
            retry_on_timeout=False,
        ),
    )


async def redis_ready(client: Redis) -> bool:
    try:
        return (await client.ping()) is True
    except RedisError, OSError:
        return False
