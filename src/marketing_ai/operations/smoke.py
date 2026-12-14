"""Read-only HTTP release probes; never write business state or export credentials.

Used by smoke_test.py and deployment supervision; tested over an actual HTTP server.
"""

from urllib.parse import urlsplit
from uuid import UUID

import requests

from marketing_ai.core.config import ConfigurationError, Settings


class SmokeFailure(RuntimeError):
    """Safe, stage-specific failure without response payload or credentials."""


def require_settings(settings: Settings, names: tuple[str, ...]) -> None:
    missing = [name for name in names if getattr(settings, name) is None]
    if missing:
        raise ConfigurationError("Missing operation configuration: " + ", ".join(missing))


def smoke_origin(value: str) -> str:
    try:
        parsed = urlsplit(value)
    except ValueError:
        raise ConfigurationError("SMOKE_BASE_URL has an invalid origin") from None
    if (
        not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or parsed.path not in ("", "/")
        or any(c.isspace() for c in value)
        or not (
            parsed.scheme == "https"
            or (parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "::1"))
        )
    ):
        raise ConfigurationError(
            "SMOKE_BASE_URL must be a trusted HTTPS or literal loopback origin"
        )
    try:
        parsed.port
    except ValueError:
        raise ConfigurationError("SMOKE_BASE_URL has an invalid port") from None
    return value.rstrip("/")


def run_smoke(settings: Settings) -> list[dict[str, str | int]]:
    require_settings(settings, ("SMOKE_BASE_URL", "SMOKE_AUTH_TOKEN", "SMOKE_TIMEOUT_SECONDS"))
    assert settings.SMOKE_BASE_URL and settings.SMOKE_AUTH_TOKEN and settings.SMOKE_TIMEOUT_SECONDS
    base = smoke_origin(settings.SMOKE_BASE_URL)
    credential = settings.SMOKE_AUTH_TOKEN.get_secret_value()
    if not credential or any(c.isspace() for c in credential):
        raise ConfigurationError("SMOKE_AUTH_TOKEN must be a single bearer credential")
    results: list[dict[str, str | int]] = []
    with requests.Session() as session:
        session.trust_env = False
        for path in ("/health/live", "/health/ready", "/api/v1/campaign-proposals"):
            headers = {"Authorization": "Bearer " + credential} if path.startswith("/api/") else {}
            try:
                response = session.get(
                    base + path,
                    headers=headers,
                    timeout=settings.SMOKE_TIMEOUT_SECONDS,
                    allow_redirects=False,
                )
                if response.status_code != 200:
                    raise SmokeFailure(f"Smoke failed: {path} HTTP {response.status_code}")
                body = response.json()
                if path.startswith("/health/"):
                    expected = "alive" if path.endswith("live") else "ready"
                    if not isinstance(body, dict) or body.get("status") != expected:
                        raise SmokeFailure(f"Smoke failed: {path} invalid health response")
                elif not isinstance(body, list):
                    raise SmokeFailure("Smoke failed: read-only proposals response is invalid")
                received_id = response.headers.get("x-request-id", "")
                request_id = str(UUID(received_id))
                if received_id != request_id:
                    raise SmokeFailure(f"Smoke failed: {path} noncanonical request ID")
            except requests.RequestException, ValueError:
                raise SmokeFailure(
                    f"Smoke failed: {path} unavailable or invalid response"
                ) from None
            results.append({"path": path, "status": 200, "request_id": request_id})
    return results
