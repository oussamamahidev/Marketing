"""Local-only, nonce-keyed queue receipt. No business writes or provider calls."""

from uuid import UUID

from celery import shared_task
from redis import Redis

from marketing_ai.core.config import load_settings
from marketing_ai.infrastructure.redis.client import redis_url


# The worker app can already be finalized when --include imports this module.
# Importing celery_app.app would create another app through module __getattr__.
@shared_task(name="marketing_ai.local_worker_probe", ignore_result=True)
def local_worker_probe(nonce: str) -> None:
    nonce = str(UUID(nonce))
    settings = load_settings()
    if settings.ENVIRONMENT != "local":
        raise ValueError("Local diagnostic is unavailable outside local environment")
    timeout = settings.REDIS_SOCKET_TIMEOUT_SECONDS
    lifetime = settings.REDIS_LOCK_TTL_SECONDS
    if timeout is None or lifetime is None:
        raise ValueError("Local diagnostic requires explicit Redis bounds")
    with Redis.from_url(
        redis_url(settings), socket_timeout=timeout, socket_connect_timeout=timeout
    ) as client:
        client.set("marketing-ai:local-probe:" + nonce, "consumed", ex=lifetime)
