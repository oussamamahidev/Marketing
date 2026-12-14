"""P20 verified identity admission, failure translation and real Redis atomicity."""

import asyncio
from typing import Any, cast
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from httpx2 import AsyncClient
from redis.asyncio import Redis
from redis.exceptions import ConnectionError

from marketing_ai.api.dependencies import get_rate_limiter
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.main import create_app
from marketing_ai.security.rate_limit import (
    RedisRateLimiter,
    UnavailableRateLimiter,
    is_ai_request,
)
from tests.api.test_authentication import protected_endpoint, signed_identity


class EvalClient:
    def __init__(self, result: object = 1, error: Exception | None = None) -> None:
        self.result, self.error = result, error
        self.calls: list[tuple[object, ...]] = []

    async def eval(self, *args: object) -> object:
        self.calls.append(args)
        if self.error is not None:
            raise self.error
        return self.result


def limiter(settings: Settings, client: object) -> RedisRateLimiter:
    return RedisRateLimiter(
        client=cast(Redis, client),
        authenticated_per_minute=settings.RATE_LIMIT_AUTHENTICATED_PER_MINUTE,
        ai_per_minute=settings.RATE_LIMIT_AI_ENDPOINTS_PER_MINUTE,
        timeout_seconds=1,  # Isolated test watchdog, not deployment configuration.
    )


@pytest.mark.anyio
async def test_named_limits_and_verified_keys(settings: Settings) -> None:
    client = EvalClient()
    seller, user = uuid4(), uuid4()
    await limiter(settings, client).check(seller_id=seller, principal_id=user, ai=True)
    args = client.calls[0]
    assert args[1] == 4
    assert all(f"{{{seller}}}" in str(key) for key in args[2:6])
    assert str(user) in str(args[3])
    assert args[6:] == tuple(
        str(value)
        for value in (
            settings.RATE_LIMIT_AUTHENTICATED_PER_MINUTE,
            settings.RATE_LIMIT_AUTHENTICATED_PER_MINUTE,
            settings.RATE_LIMIT_AI_ENDPOINTS_PER_MINUTE,
            settings.RATE_LIMIT_AI_ENDPOINTS_PER_MINUTE,
        )
    )


@pytest.mark.anyio
@pytest.mark.parametrize("result", [None, True, "1", [], 2, -1])
async def test_malformed_redis_reply_fails_closed(settings: Settings, result: object) -> None:
    with pytest.raises(ApplicationError) as failure:
        await limiter(settings, EvalClient(result)).check(
            seller_id=uuid4(), principal_id=uuid4(), ai=True
        )
    assert failure.value.code == ErrorCode.DEPENDENCY_UNAVAILABLE


@pytest.mark.anyio
@pytest.mark.parametrize("error", [ConnectionError("credential-canary"), OSError(), TimeoutError()])
async def test_redis_failure_is_safe(settings: Settings, error: Exception) -> None:
    with pytest.raises(ApplicationError) as failure:
        await limiter(settings, EvalClient(error=error)).check(
            seller_id=uuid4(), principal_id=uuid4(), ai=False
        )
    assert failure.value.code == ErrorCode.DEPENDENCY_UNAVAILABLE
    assert "credential-canary" not in str(failure.value)


@pytest.mark.anyio
async def test_limiter_actual_deadline_and_cancellation(settings: Settings) -> None:
    class Hung(EvalClient):
        async def eval(self, *args: object) -> object:
            await asyncio.Event().wait()
            return 1

    rate = limiter(settings, Hung())
    with pytest.raises(ApplicationError) as failure:
        await rate.check(seller_id=uuid4(), principal_id=uuid4(), ai=True)
    assert failure.value.code == ErrorCode.DEPENDENCY_UNAVAILABLE
    task = asyncio.create_task(rate.check(seller_id=uuid4(), principal_id=uuid4(), ai=True))
    await asyncio.sleep(0)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


@pytest.mark.anyio
async def test_limit_and_unavailable_errors_have_request_ids(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    protected_endpoint(app)
    app.dependency_overrides[get_rate_limiter] = lambda: limiter(settings, EvalClient(0))
    token = signed_identity(settings)
    response = await client.get("/_p04/protected", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "RATE_LIMITED"
    UUID(response.json()["request_id"])
    assert token not in response.text
    app.dependency_overrides[get_rate_limiter] = UnavailableRateLimiter
    response = await client.get("/_p04/protected", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "DEPENDENCY_UNAVAILABLE"
    assert (await client.get("/_p04/protected")).status_code == 401


@pytest.mark.parametrize(
    "route_path",
    [
        "/api/v1/campaign-proposals/generate",
        "/api/v1/campaigns/{campaign_id}/analyze",
        "/api/v1/assistant/threads/{thread_id}/messages",
    ],
)
def test_all_ai_routes_share_ai_quota(route_path: str) -> None:
    assert is_ai_request(method="POST", route_path=route_path)
    assert not is_ai_request(method="GET", route_path=route_path)
    assert not is_ai_request(method="POST", route_path="/api/v1/campaign-proposals")


@pytest.mark.anyio
async def test_dependency_classifies_real_ai_route_before_service(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    seen: list[bool] = []

    class Capture:
        async def check(self, *, seller_id: UUID, principal_id: UUID, ai: bool) -> None:
            seen.append(ai)
            raise ApplicationError(ErrorCode.RATE_LIMITED)

    app.dependency_overrides[get_rate_limiter] = Capture
    headers = {"Authorization": f"Bearer {signed_identity(settings, roles=['ads_admin'])}"}
    for path in (
        "/api/v1/campaign-proposals/generate",
        f"/api/v1/campaigns/{uuid4()}/analyze",
        f"/api/v1/assistant/threads/{uuid4()}/messages",
    ):
        assert (await client.post(path, json={}, headers=headers)).status_code == 429
    assert seen == [True, True, True]


@pytest.mark.anyio
@pytest.mark.container
async def test_real_redis_concurrent_quota_isolation_and_expiry(
    security_redis: Redis, settings: Settings
) -> None:
    rate = limiter(settings, security_redis)
    seller, user = uuid4(), uuid4()
    capacity = settings.RATE_LIMIT_AI_ENDPOINTS_PER_MINUTE
    # Run away from the calendar minute boundary so the test measures one window.
    now = await security_redis.time()
    if int(now[0]) % 60 >= 58:
        await asyncio.sleep(60 - int(now[0]) % 60)

    async def attempt(who: UUID) -> bool:
        try:
            await rate.check(seller_id=seller, principal_id=who, ai=True)
        except ApplicationError as error:
            assert error.code == ErrorCode.RATE_LIMITED
            return False
        return True

    results = await asyncio.gather(*(attempt(uuid4()) for _ in range(capacity + 1)))
    assert sum(results) == capacity
    assert not await attempt(user)
    await rate.check(seller_id=uuid4(), principal_id=user, ai=True)
    # The separate authenticated bucket remains usable after AI exhaustion.
    await rate.check(seller_id=seller, principal_id=user, ai=False)
    keys = await security_redis.keys(f"http:admit:{{{seller}}}:*")
    assert keys and all([0 < await security_redis.ttl(key) <= 60 for key in keys])
    ai_keys = [key for key in keys if ":ai:seller:" in key]
    assert len(ai_keys) == 1
    assert int(await security_redis.get(ai_keys[0])) == capacity
    # Force expiry of this isolated window to prove counters are ephemeral.
    for key in keys:
        await security_redis.expire(key, 1)
    await asyncio.sleep(1.1)
    await rate.check(seller_id=seller, principal_id=user, ai=True)


@pytest.mark.anyio
@pytest.mark.container
async def test_real_authenticated_boundary_and_corrupt_counter_fail_closed(
    security_redis: Redis, settings: Settings
) -> None:
    rate = limiter(settings, security_redis)
    seller, user = uuid4(), uuid4()
    now = await security_redis.time()
    if int(now[0]) % 60 >= 58:
        await asyncio.sleep(60 - int(now[0]) % 60)
    for _ in range(settings.RATE_LIMIT_AUTHENTICATED_PER_MINUTE):
        await rate.check(seller_id=seller, principal_id=user, ai=False)
    for who in (user, uuid4()):
        with pytest.raises(ApplicationError) as failure:
            await rate.check(seller_id=seller, principal_id=who, ai=False)
        assert failure.value.code == ErrorCode.RATE_LIMITED
    await rate.check(seller_id=uuid4(), principal_id=user, ai=False)
    corrupt_seller = uuid4()
    minute = int((await security_redis.time())[0]) // 60
    await security_redis.set(
        f"http:admit:{{{corrupt_seller}}}:all:seller:{minute}", "corrupt", ex=60
    )
    with pytest.raises(ApplicationError) as unavailable:
        await rate.check(seller_id=corrupt_seller, principal_id=user, ai=False)
    assert unavailable.value.code == ErrorCode.DEPENDENCY_UNAVAILABLE


@pytest.mark.anyio
@pytest.mark.parametrize("kind", ["create", "approve", "publish", "pause", "resume"])
async def test_sensitive_routes_cannot_bypass_admission(
    app: FastAPI, client: AsyncClient, settings: Settings, kind: str
) -> None:
    draft, approval = uuid4(), uuid4()
    paths = {
        "create": "/api/v1/campaign-proposals",
        "approve": f"/api/v1/campaign-proposals/{draft}/approvals/{approval}/decision",
        "publish": f"/api/v1/campaign-proposals/{draft}/publish",
        "pause": f"/api/v1/campaigns/{draft}/pause",
        "resume": f"/api/v1/campaigns/{draft}/resume",
    }
    app.dependency_overrides[get_rate_limiter] = UnavailableRateLimiter
    response = await client.post(
        paths[kind],
        json={},
        headers={"Authorization": f"Bearer {signed_identity(settings, roles=['ads_admin'])}"},
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "DEPENDENCY_UNAVAILABLE"


@pytest.mark.anyio
@pytest.mark.container
async def test_default_lifespan_real_redis_http_and_seller_isolation(
    security_redis: Redis, settings_values: dict[str, Any]
) -> None:
    from httpx2 import ASGITransport

    connection = security_redis.connection_pool.connection_kwargs
    settings = Settings(
        _env_file=None,
        **(
            settings_values
            | {
                "REDIS_URL": f"redis://{connection['host']}:{connection['port']}/0",
                "REDIS_SOCKET_TIMEOUT_SECONDS": 1,
            }
        ),
    )
    app = create_app(settings)
    protected_endpoint(app)
    now = await security_redis.time()
    if int(now[0]) % 60 >= 58:
        await asyncio.sleep(60 - int(now[0]) % 60)
    async with app.router.lifespan_context(app):
        async with AsyncClient(
            transport=ASGITransport(app), base_url="http://testserver"
        ) as client:
            token = signed_identity(settings)
            for _ in range(settings.RATE_LIMIT_AUTHENTICATED_PER_MINUTE):
                response = await client.get(
                    "/_p04/protected", headers={"Authorization": f"Bearer {token}"}
                )
                assert response.status_code == 200
            limited = await client.get(
                "/_p04/protected", headers={"Authorization": f"Bearer {token}"}
            )
            assert limited.status_code == 429
            assert limited.json()["error"]["code"] == "RATE_LIMITED"
            unrelated = signed_identity(settings, seller_id=str(uuid4()))
            response = await client.get(
                "/_p04/protected", headers={"Authorization": f"Bearer {unrelated}"}
            )
            assert response.status_code == 200
            assert (await client.get("/health/live")).status_code == 200


@pytest.mark.anyio
async def test_duplicate_authorization_is_rejected_before_admission(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    protected_endpoint(app)
    eval_client = EvalClient()
    app.dependency_overrides[get_rate_limiter] = lambda: limiter(settings, eval_client)
    token = signed_identity(settings)
    response = await client.get(
        "/_p04/protected",
        headers=[("Authorization", f"Bearer {token}"), ("Authorization", f"Bearer {token}")],
    )
    assert response.status_code == 401
    assert eval_client.calls == []


@pytest.mark.anyio
@pytest.mark.container
@pytest.mark.parametrize("invalid", ["-1", "00", "+1", "1.5", "corrupt"])
async def test_invalid_late_counter_denies_without_changing_other_buckets(
    security_redis: Redis, settings: Settings, invalid: str
) -> None:
    now = await security_redis.time()
    if int(now[0]) % 60 >= 58:
        await asyncio.sleep(60 - int(now[0]) % 60)
    minute = int((await security_redis.time())[0]) // 60
    seller, user = uuid4(), uuid4()
    namespace = f"http:admit:{{{seller}}}"
    keys = [
        f"{namespace}:all:seller:{minute}",
        f"{namespace}:all:user:{user}:{minute}",
        f"{namespace}:ai:seller:{minute}",
        f"{namespace}:ai:user:{user}:{minute}",
    ]
    # Seed every bucket so a partial Lua write is visible after a failed call.
    for key in keys:
        await security_redis.set(key, "0", ex=60)
    await security_redis.set(keys[-1], invalid, ex=60)
    before = await security_redis.mget(keys)
    with pytest.raises(ApplicationError) as failure:
        await limiter(settings, security_redis).check(seller_id=seller, principal_id=user, ai=True)
    assert failure.value.code == ErrorCode.DEPENDENCY_UNAVAILABLE
    assert await security_redis.mget(keys) == before
