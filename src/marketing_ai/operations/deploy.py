"""Ordered Docker-host rollout with fail-stop migration and compatible image rollback."""

import time
from collections.abc import Callable
from typing import Protocol

from marketing_ai.core.config import Settings
from marketing_ai.operations.releases import Release, ReleaseError
from marketing_ai.operations.smoke import require_settings, run_smoke


class DeploymentHost(Protocol):
    def migrate(self, release: Release) -> None: ...
    def verify_schema(self, head: str) -> None: ...
    def rollout(self, image: str) -> None: ...
    def sandbox(self, release: Release) -> None: ...
    def record_success(self, release: Release) -> None: ...
    def stop_bootstrap(self) -> None: ...


def deploy_release(
    settings: Settings,
    host: DeploymentHost,
    release: Release,
    rollback_image: str | None,
    *,
    smoke: Callable[[Settings], object] = run_smoke,
    monotonic: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    require_settings(
        settings,
        (
            "DEPLOY_HEALTH_TIMEOUT_SECONDS",
            "DEPLOY_MONITOR_WINDOW_SECONDS",
            "DEPLOY_MONITOR_INTERVAL_SECONDS",
            "SMOKE_BASE_URL",
            "SMOKE_AUTH_TOKEN",
            "SMOKE_TIMEOUT_SECONDS",
        ),
    )
    window = settings.DEPLOY_MONITOR_WINDOW_SECONDS
    interval = settings.DEPLOY_MONITOR_INTERVAL_SECONDS
    assert window is not None and interval is not None
    if interval > window:
        raise ReleaseError("Monitor interval cannot exceed its window")
    # A failed migration must never stop or replace the running application.
    host.migrate(release)
    host.verify_schema(release.schema_head)
    try:
        host.rollout(release.image)
        smoke(settings)
        if settings.ENVIRONMENT != "production":
            host.sandbox(release)
        deadline = monotonic() + window
        while monotonic() < deadline:
            sleep(min(interval, max(0, deadline - monotonic())))
            smoke(settings)
        host.record_success(release)
    except Exception:
        try:
            if rollback_image is not None:
                host.rollout(rollback_image)
                smoke(settings)
            else:
                host.stop_bootstrap()
        except Exception:
            raise ReleaseError(
                "Deployment and compatible image rollback failed; operator recovery required"
            ) from None
        message = (
            "Deployment failed; bootstrap candidate stopped"
            if rollback_image is None
            else "Deployment failed; candidate not promoted, compatible image rollback completed"
        )
        raise ReleaseError(message) from None
