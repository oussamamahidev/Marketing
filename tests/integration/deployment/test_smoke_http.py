"""Real HTTP smoke contract, including redirect refusal and safe credential handling."""

import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from uuid import uuid4

import pytest
from pydantic import ValidationError

from marketing_ai.core.config import ConfigurationError, Settings
from marketing_ai.operations.smoke import SmokeFailure, run_smoke, smoke_origin


@pytest.fixture
def server() -> Iterator[ThreadingHTTPServer]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            code = getattr(self.server, "response_code", 200)
            if (
                self.path.startswith("/api/")
                and self.headers.get("Authorization") != "Bearer synthetic-read-fixture"
            ):
                code = 401
            body: object = {"status": "alive" if self.path.endswith("live") else "ready"}
            if self.path.startswith("/api/"):
                body = []
            self.send_response(code)
            self.send_header("X-Request-ID", getattr(self.server, "request_id", str(uuid4())))
            self.send_header("Location", "https://untrusted.example/credential-sink")
            self.end_headers()
            if getattr(self.server, "invalid_json", False):
                self.wfile.write(b"{broken-json")
            elif getattr(self.server, "invalid_shape", False):
                self.wfile.write(b"[]")
            else:
                self.wfile.write(json.dumps(body).encode())

        def log_message(self, format: str, *args: object) -> None:
            pass

    http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=http.serve_forever, daemon=True)
    thread.start()
    try:
        yield http
    finally:
        http.shutdown()
        http.server_close()
        thread.join()


def configured(settings_values: dict[str, Any], server: ThreadingHTTPServer) -> Settings:
    return Settings(
        _env_file=None,
        **(
            settings_values
            | {
                "SMOKE_BASE_URL": f"http://127.0.0.1:{server.server_port}",
                "SMOKE_AUTH_TOKEN": "synthetic-read-fixture",
                "SMOKE_TIMEOUT_SECONDS": 1,
            }
        ),
    )


def test_smoke_reads_health_and_authenticated_path(
    settings_values: dict[str, Any], server: ThreadingHTTPServer
) -> None:
    result = run_smoke(configured(settings_values, server))
    assert [x["path"] for x in result] == [
        "/health/live",
        "/health/ready",
        "/api/v1/campaign-proposals",
    ]
    assert "synthetic-read-fixture" not in json.dumps(result)


@pytest.mark.parametrize("status", [302, 401, 403, 429, 500, 503])
def test_smoke_never_accepts_redirect_or_error(
    settings_values: dict[str, Any], server: ThreadingHTTPServer, status: int
) -> None:
    setattr(server, "response_code", status)
    with pytest.raises(SmokeFailure) as failure:
        run_smoke(configured(settings_values, server))
    assert "synthetic-read-fixture" not in str(failure.value)


@pytest.mark.parametrize(
    "origin",
    [
        "http://example.com",
        "https://user:secret@example.com",
        "https://example.com/path",
        "https://example.com?secret=1",
    ],
)
def test_untrusted_origin_rejected(origin: str) -> None:
    with pytest.raises(ConfigurationError):
        smoke_origin(origin)


@pytest.mark.parametrize("failure", ["invalid_json", "invalid_shape", "request_id"])
def test_malformed_success_response_rejects_promotion(
    settings_values: dict[str, Any], server: ThreadingHTTPServer, failure: str
) -> None:
    setattr(server, failure, "not-a-canonical-uuid" if failure == "request_id" else True)
    with pytest.raises(SmokeFailure):
        run_smoke(configured(settings_values, server))


def test_missing_smoke_configuration_fails_before_http(settings_values: dict[str, Any]) -> None:
    with pytest.raises(ConfigurationError, match="SMOKE_BASE_URL"):
        run_smoke(Settings(_env_file=None, **settings_values))


@pytest.mark.parametrize(
    "name",
    [
        "SMOKE_TIMEOUT_SECONDS",
        "CONTAINER_HEALTHCHECK_TIMEOUT_SECONDS",
        "CONTAINER_HEALTHCHECK_INTERVAL_SECONDS",
        "CONTAINER_HEALTHCHECK_START_PERIOD_SECONDS",
        "CONTAINER_HEALTHCHECK_RETRIES",
        "DEPLOY_VERIFICATION_TIMEOUT_SECONDS",
        "DEPLOY_HEALTH_TIMEOUT_SECONDS",
        "DEPLOY_MONITOR_WINDOW_SECONDS",
        "DEPLOY_MONITOR_INTERVAL_SECONDS",
    ],
)
def test_operational_deadlines_require_positive_explicit_values(
    settings_values: dict[str, Any], name: str
) -> None:
    assert getattr(Settings(_env_file=None, **settings_values), name) is None
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **(settings_values | {name: 0}))
    assert getattr(Settings(_env_file=None, **(settings_values | {name: 1})), name) == 1
