"""Disposable Redis specifically for real P20 admission tests; no user services."""

import asyncio
import json
import os
import subprocess
from collections.abc import AsyncIterator
from urllib.parse import urlsplit

import pytest
from redis.asyncio import Redis
from redis.exceptions import ConnectionError as RedisConnectionError


def docker(*arguments: str) -> str:
    result = subprocess.run(["docker", *arguments], capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


@pytest.fixture
async def security_redis() -> AsyncIterator[Redis]:
    provided = os.environ.get("P20_TEST_REDIS_URL")
    if provided:
        parsed = urlsplit(provided)
        assert (
            parsed.scheme == "redis"
            and parsed.hostname == "test-redis"
            and parsed.port == 6379
            and parsed.path == "/0"
            and not parsed.username
            and not parsed.password
            and not parsed.query
            and not parsed.fragment
        ), "Redis test URL must target the isolated test-redis service"
        isolated = Redis.from_url(
            provided, decode_responses=True, socket_timeout=1, socket_connect_timeout=1
        )
        try:
            await isolated.flushdb()
            yield isolated
        finally:
            await isolated.flushdb()
            await isolated.aclose()
        return
    container = docker("run", "--rm", "-d", "-p", "127.0.0.1::6379", "redis:7.4-bookworm")
    client: Redis | None = None
    try:
        ports = json.loads(
            docker("inspect", "--format", "{{json .NetworkSettings.Ports}}", container)
        )
        port = ports["6379/tcp"][0]["HostPort"]
        client = Redis.from_url(
            f"redis://127.0.0.1:{port}/0",
            decode_responses=True,
            socket_timeout=1,
            socket_connect_timeout=1,
        )
        async with asyncio.timeout(20):
            while True:
                try:
                    if await client.ping():
                        break
                except OSError, RedisConnectionError:
                    pass
                await asyncio.sleep(0.05)
        yield client
    finally:
        if client is not None:
            await client.aclose()
        docker("rm", "-f", "-v", container)
