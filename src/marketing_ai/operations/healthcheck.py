"""Container-local probes; do not perform migrations or advertising writes."""

import asyncio
import os
import sys
from pathlib import Path

import requests

from marketing_ai.core.config import load_settings
from marketing_ai.operations.smoke import require_settings


def main(mode: str) -> int:
    try:
        settings = load_settings()
        require_settings(settings, ("CONTAINER_HEALTHCHECK_TIMEOUT_SECONDS",))
        timeout = settings.CONTAINER_HEALTHCHECK_TIMEOUT_SECONDS
        assert timeout is not None
        if mode == "api":
            response = requests.get(
                "http://127.0.0.1:8000/health/ready", timeout=timeout, allow_redirects=False
            )
            if response.status_code != 200 or response.json().get("status") != "ready":
                return 1
        elif mode == "worker":
            from marketing_ai.infrastructure.redis.client import create_redis_client, redis_ready

            pid = int(Path("/tmp/celeryworker.pid").read_text().strip())
            if pid <= 0:
                return 1
            os.kill(pid, 0)

            async def broker_ready() -> bool:
                client = create_redis_client(settings)
                try:
                    async with asyncio.timeout(timeout):
                        return await redis_ready(client)
                finally:
                    await client.aclose()

            if not asyncio.run(broker_ready()):
                return 1
        elif mode == "beat":
            # Process liveness only; schedule/consumption still need operational monitoring.
            pid = int(Path("/tmp/celerybeat.pid").read_text().strip())
            if pid <= 0:
                return 1
            os.kill(pid, 0)
        else:
            return 1
    except Exception:
        # Health output must not contain driver errors, broker URLs or credentials.
        print("container_healthcheck_failed")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) == 2 else ""))
