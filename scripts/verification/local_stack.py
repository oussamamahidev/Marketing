"""Destructive outage checks ONLY in a newly created disposable audit Compose project.

Copies public build inputs, never owner .env. Synthetic identity is scoped to this
fresh test stack; no provider, real account or global-control write is used.
"""

import base64
import hashlib
import hmac
import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from uuid import uuid4

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "docs/verification/evidence/current"


def main() -> None:
    project = "ma_audit_" + uuid4().hex[:12]
    checkout = Path(tempfile.mkdtemp(prefix=project + "-"))
    rows: list[dict[str, object]] = []
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    env = os.environ.copy()
    for name in ("COMPOSE_FILE", "COMPOSE_PROJECT_NAME"):
        env.pop(name, None)

    def run(args: list[str], data: str | None = None, timeout: int = 300) -> str:
        result = subprocess.run(
            args, cwd=checkout, env=env, input=data, text=True, capture_output=True, timeout=timeout
        )
        if result.returncode:
            # Never dump command output; runtime errors may contain credentials.
            print(json.dumps({"failed_command": args[:3], "exit_code": result.returncode}))
            captured = (result.stdout + result.stderr).lower()
            categories = {
                "image_download": ("failed to resolve", "pull access denied", "failed to fetch"),
                "docker_storage": (
                    "no space left",
                    "failed to extract",
                    "already exists",
                    "snapshot",
                ),
                "unhealthy_service": ("is unhealthy", "dependency failed to start"),
                "bind_conflict": ("address already in use", "port is already allocated"),
                "configuration": (
                    "invalid local configuration",
                    "bootstrap failed",
                    "missing a value",
                ),
                "network": (
                    "network is unreachable",
                    "i/o timeout",
                    "temporary failure in name resolution",
                ),
                "permission": ("permission denied", "operation not permitted"),
            }
            print(
                json.dumps(
                    {
                        "failure_categories": [
                            name
                            for name, patterns in categories.items()
                            if any(pattern in captured for pattern in patterns)
                        ]
                    }
                )
            )
            diagnostics = dc("logs", "--no-color", "worker") if "exec" in args else ""
            print(
                json.dumps(
                    {
                        "worker_unregistered_task": "Received unregistered task" in diagnostics,
                        "worker_exception_types": re.findall(
                            r"raised unexpected: ([A-Za-z_][A-Za-z_0-9]*)", diagnostics
                        ),
                        "probe_timed_out": "Worker did not consume task" in result.stderr,
                    }
                )
            )
            raise RuntimeError("Isolated audit command failed")
        return result.stdout

    def dc(*args: str, data: str | None = None) -> str:
        return run(["./scripts/dev-compose.sh", *args], data)

    try:
        for name in ("src", "migrations", "scripts"):
            shutil.copytree(
                ROOT / name, checkout / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
            )
        for name in (
            "pyproject.toml",
            "uv.lock",
            "README.md",
            "alembic.ini",
            "Dockerfile",
            "Dockerfile.dev",
            "Dockerfile.dev.dockerignore",
            ".dockerignore",
            ".env.example",
            "docker-compose.bootstrap.yml",
            "docker-compose.local.yml",
            "docker-compose.integrations.local.yml",
        ):
            shutil.copy2(ROOT / name, checkout / name)
        config = checkout / ".env"
        config.write_text(
            f"ENVIRONMENT=local\nDOCKER_LOCAL_PROJECT_NAME={project}\nDOCKER_LOCAL_API_PORT={port}\n"
        )
        config.chmod(0o600)
        started = time.monotonic()
        startup = run(["./scripts/dev-up.sh"], timeout=600)
        print(startup)
        rows.append(
            {
                "check": "fresh-start",
                "seconds": round(time.monotonic() - started, 2),
                "result": "PASS",
            }
        )
        values = dotenv_values(config, interpolate=False)
        assert values.get("OPENAI_ENABLED", "false") == "false"
        assert values.get("META_LIVE_WRITES_ENABLED", "false") == "false"
        assert not values.get("OPENAI_API_KEY") and not values.get("META_MCP_BASE_URL")
        private_before = config.read_bytes()
        run(["./scripts/dev-up.sh"], timeout=600)
        assert config.read_bytes() == private_before
        rows.append({"check": "repeat-start-preserves-config", "result": "PASS"})
        inventory = json.loads(
            dc("exec", "-T", "app", "python", "-m", "marketing_ai.operations.integration_status")
        )
        rows.append({"check": "integration-inventory", "inventory": inventory})
        seller, actor = str(uuid4()), str(uuid4())

        def token(role: str, seller_id: str = seller) -> str:
            def encode(value: object) -> str:
                return (
                    base64.urlsafe_b64encode(json.dumps(value, separators=(",", ":")).encode())
                    .rstrip(b"=")
                    .decode()
                )

            unsigned = (
                encode({"alg": "HS256", "typ": "JWT"})
                + "."
                + encode(
                    {
                        "iss": values["IDENTITY_JWT_ISSUER"],
                        "aud": values["IDENTITY_JWT_AUDIENCE"],
                        "sub": actor,
                        "seller_id": seller_id,
                        "roles": [role],
                        "permissions": [],
                        "exp": int(time.time()) + 3600,
                    }
                )
            )
            signature = hmac.new(
                str(values["IDENTITY_JWT_HS256_SECRET"]).encode(), unsigned.encode(), hashlib.sha256
            ).digest()
            return unsigned + "." + base64.urlsafe_b64encode(signature).rstrip(b"=").decode()

        manager = token("ads_admin")
        headers = checkout / "response-headers"
        body = checkout / "response-body"

        def request(
            method: str,
            path: str,
            status: int,
            bearer: str | None = manager,
            payload: dict[str, object] | None = None,
            key: str | None = None,
        ) -> str:
            options = "" if bearer is None else f'header = "Authorization: Bearer {bearer}"\n'
            args = [
                "curl",
                "--silent",
                "--show-error",
                "--max-time",
                "30",
                "--config",
                "-",
                "-D",
                str(headers),
                "-o",
                str(body),
                "-w",
                "%{http_code}",
                "-X",
                method,
                f"http://127.0.0.1:{port}{path}",
            ]
            if payload is not None:
                args += ["-H", "Content-Type: application/json", "--data", json.dumps(payload)]
            if key:
                args += ["-H", "Idempotency-Key: " + key]
            actual = int(run(args, options))
            text = body.read_text()
            rid = next(
                (
                    line.split(":", 1)[1].strip()
                    for line in headers.read_text().splitlines()
                    if line.lower().startswith("x-request-id:")
                ),
                None,
            )
            rows.append(
                {
                    "check": method + " " + path,
                    "expected": status,
                    "actual": actual,
                    "request_id": rid,
                }
            )
            assert actual == status, f"{method} {path}: expected {status}, got {actual}"
            assert rid
            return text

        request("GET", "/health/live", 200, None)
        request("GET", "/health/ready", 200, None)
        request("GET", "/api/v1/campaigns", 401, None)
        for path in (
            "/meta/connections",
            "/api/v1/campaign-proposals",
            "/api/v1/campaigns",
            "/api/v1/notifications",
        ):
            request("GET", path, 200)
        request("GET", "/meta/connections/ad-accounts", 503)
        request("GET", "/api/v1/admin/meta-write-control", 403, token("ads_viewer"))
        thread = json.loads(request("POST", "/api/v1/assistant/threads", 201))["thread_id"]
        request("GET", f"/api/v1/assistant/threads/{thread}", 404, token("ads_admin", str(uuid4())))
        message = {
            "intent": "explain_campaign",
            "text": "Isolated audit missing-resource check",
            "campaign_id": str(uuid4()),
        }
        key = str(uuid4())
        stream = request(
            "POST", f"/api/v1/assistant/threads/{thread}/messages", 200, payload=message, key=key
        )
        events = [json.loads(line[6:]) for line in stream.splitlines() if line.startswith("data: ")]
        assert [e["type"] for e in events] == ["status", "error", "done"]
        assert events[-1]["data"]["status"] == "FAILED"
        operation = events[0]["operation_id"]
        replay = request(
            "POST", f"/api/v1/assistant/threads/{thread}/messages", 200, payload=message, key=key
        )
        assert operation in replay
        saved = json.loads(
            request("GET", f"/api/v1/assistant/threads/{thread}/operations/{operation}", 200)
        )
        assert saved["failure_code"] == "RESOURCE_NOT_FOUND"
        rows.append(
            {
                "check": "durable-SSE-missing-resource-and-replay",
                "result": "PASS",
                "business_result": "FAILED as expected; no campaign exists",
            }
        )
        probe = """import time, uuid
from redis import Redis
from marketing_ai.core.config import load_settings
from marketing_ai.infrastructure.redis.client import redis_url
from marketing_ai.workers.celery_app import create_celery_app
s=load_settings(); nonce=str(uuid.uuid4()); app=create_celery_app(s)
r=Redis.from_url(redis_url(s),socket_timeout=s.REDIS_SOCKET_TIMEOUT_SECONDS)
app.send_task("marketing_ai.local_worker_probe",args=[nonce])
end=time.monotonic()+s.REDIS_LOCK_TTL_SECONDS
while time.monotonic()<end:
 if r.get("marketing-ai:local-probe:"+nonce)==b"consumed":
  r.delete("marketing-ai:local-probe:"+nonce);print("WORKER_CONSUMED");break
 time.sleep(0.2)
else: raise SystemExit("Worker did not consume task")
"""
        assert "WORKER_CONSUMED" in dc("exec", "-T", "app", "python", "-", data=probe)
        rows.append({"check": "real-worker-consumed-Redis-task", "result": "PASS"})
        dc("stop", "postgres")
        request("GET", "/health/live", 200, None)
        request("GET", "/health/ready", 503, None)
        request("GET", "/api/v1/campaigns", 503)
        dc("up", "-d", "--wait", "postgres")
        request("GET", f"/api/v1/assistant/threads/{thread}", 200)
        dc("stop", "redis")
        request("GET", "/health/live", 200, None)
        request("GET", "/api/v1/campaigns", 503)
        dc("up", "-d", "--wait", "redis")
        dc("restart", "app", "worker")
        dc("up", "-d", "--wait", "app", "worker", "beat")
        request("GET", f"/api/v1/assistant/threads/{thread}", 200)
        assert "WORKER_CONSUMED" in dc("exec", "-T", "app", "python", "-", data=probe)
        image_id = run(["docker", "inspect", project + "-app-1", "--format", "{{.Image}}"]).strip()
        rows.append(
            {"check": "restart-durability-worker-recovery", "result": "PASS", "image_id": image_id}
        )
        print(
            json.dumps(
                {
                    "result": "PASS",
                    "scope": "isolated real Docker/API/SQL/Redis/Celery; synthetic identity; no external providers",
                }
            )
        )
    finally:
        if (checkout / ".docker-local/compose.env").exists():
            dc("down", "--volumes", "--remove-orphans")
        EVIDENCE.mkdir(parents=True, exist_ok=True)
        (EVIDENCE / "isolated-stack.json").write_text(json.dumps(rows, indent=2) + "\n")
        shutil.rmtree(checkout)


if __name__ == "__main__":
    main()
