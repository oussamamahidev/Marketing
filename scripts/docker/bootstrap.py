"""Local-only private configuration bootstrap; never rotates existing credentials."""

import io
import json
import os
import re
import secrets
import sys
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import quote

from dotenv import dotenv_values
from dotenv.parser import parse_stream

from marketing_ai.core.config import Settings


class BootstrapError(RuntimeError):
    """Safe configuration error without values."""


def dotenv_quote(value: str) -> str:
    if any(c in value for c in "\r\n\0"):
        raise BootstrapError("Multiline configuration is forbidden")
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def read_values(path: Path) -> dict[str, str]:
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise BootstrapError("Configuration must be a regular non-symlink file")
    text = path.read_text() if path.exists() else ""
    seen = set()
    for binding in parse_stream(io.StringIO(text)):
        if binding.error or (binding.key is not None and binding.key in seen):
            raise BootstrapError("Invalid or duplicate configuration key")
        if binding.key is not None:
            seen.add(binding.key)
        if binding.value and any(c in binding.value for c in "\r\n\0"):
            raise BootstrapError("Multiline configuration is forbidden")
    return {
        k: v or "" for k, v in dotenv_values(stream=io.StringIO(text), interpolate=False).items()
    }


def private_write(path: Path, text: str) -> None:
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise BootstrapError("Unsafe output path")
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=".config-")
    try:
        with os.fdopen(fd, "w") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def bootstrap(root: Path, defaults: Path) -> None:
    source, state = root / ".env", root / ".docker-local"
    original = read_values(source)
    template = read_values(root / ".env.example")
    local = read_values(defaults)
    if state.is_symlink() or (state.exists() and not state.is_dir()):
        raise BootstrapError("Unsafe local state directory")
    if state.exists() and any(p.is_symlink() or not p.is_file() for p in state.iterdir()):
        raise BootstrapError("Unsafe local state entry")
    values = template | local
    values.update({k: v for k, v in original.items() if v != ""})
    if values.get("ENVIRONMENT") != "local":
        raise BootstrapError("Bootstrap supports ENVIRONMENT=local only")
    for name in (
        "POSTGRES_PASSWORD",
        "DOCKER_LOCAL_REDIS_PASSWORD",
        "IDENTITY_JWT_HS256_SECRET",
        "META_OAUTH_STATE_SIGNING_SECRET",
        "DOCKER_LOCAL_TEST_POSTGRES_PASSWORD",
    ):
        if not values.get(name):
            values[name] = secrets.token_urlsafe(48)
    try:
        port = int(values["DOCKER_LOCAL_API_PORT"])
        assert 0 < port < 65536
        assert int(values["DOCKER_LOCAL_STARTUP_TIMEOUT_SECONDS"]) > 0
        assert re.fullmatch(r"[a-z0-9][a-z0-9_-]*", values["DOCKER_LOCAL_PROJECT_NAME"])
        assert re.fullmatch(r"[a-z_][a-z0-9_]*", values["POSTGRES_USER"])
        assert re.fullmatch(r"[a-z_][a-z0-9_]*", values["POSTGRES_DB"])
        pg = (
            "postgresql+psycopg://"
            + quote(values["POSTGRES_USER"], safe="")
            + ":"
            + quote(values["POSTGRES_PASSWORD"], safe="")
            + "@postgres:5432/"
            + quote(values["POSTGRES_DB"], safe="")
        )
        redis = (
            "redis://:" + quote(values["DOCKER_LOCAL_REDIS_PASSWORD"], safe="") + "@redis:6379/0"
        )
        values["DATABASE_URL"] = original.get("DATABASE_URL") or pg
        values["REDIS_URL"] = original.get("REDIS_URL") or redis
        # Constructor arguments bypass the JSON decoding done by the environment source.
        # Keep dotenv/Compose values as strings and decode only the validation copy.
        inputs: dict[str, Any] = {k: v for k, v in values.items() if k in Settings.model_fields}
        hosts_key = "CONTENT_HUB_APPROVED_STORAGE_HOSTS"
        inputs[hosts_key] = json.loads(values.get(hosts_key) or "[]")
        Settings(_env_file=None, **inputs)
    except Exception:
        raise BootstrapError(
            "Invalid local configuration; inspect typed settings and port/project inputs"
        ) from None
    # Validate everything before modifying the owner's file. Existing nonempty lines remain byte-for-byte.
    text = source.read_text() if source.exists() else (root / ".env.example").read_text()
    for key, value in values.items():
        if original.get(key):
            continue
        replacement = key + "=" + dotenv_quote(value)
        pattern = r"(?m)^" + re.escape(key) + r"=.*$"
        if re.search(pattern, text):
            text = re.sub(pattern, lambda _: replacement, text)
        else:
            text = text.rstrip("\n") + "\n" + replacement + "\n"
    state.mkdir(mode=0o700, exist_ok=True)
    state.chmod(0o700)
    if not source.exists() or text != source.read_text():
        private_write(source, text)
    source.chmod(0o600)
    integration = {
        "CATALOG_SERVICE_BASE_URL",
        "INVENTORY_SERVICE_BASE_URL",
        "ORDERS_SERVICE_BASE_URL",
        "CONTENT_HUB_SERVICE_BASE_URL",
        "INTERNAL_SERVICE_IDENTITY",
        "INTERNAL_READ_TIMEOUT_SECONDS",
        "INTERNAL_READ_MAX_RETRIES",
        "CONTENT_HUB_APPROVED_STORAGE_HOSTS",
        "META_MCP_BASE_URL",
        "META_GRAPH_VERSION",
        "META_GRAPH_ACCOUNT_ID",
        "META_GRAPH_SELLER_ID",
        "META_GRAPH_USER_ID",
        "META_CREDENTIAL_RESOLVER_FACTORY",
        "META_TOKEN_VAULT_FACTORY",
    }
    runtime = {
        k: v
        for k, v in values.items()
        if k in Settings.model_fields
        and k not in integration
        and k != "POSTGRES_PASSWORD"
        and v != ""
    }
    runtime["DATABASE_URL"], runtime["REDIS_URL"] = pg, redis
    for k, v in runtime.items():
        if any(c in v for c in "\r\n\0"):
            raise BootstrapError("Unsafe runtime value")
    private_write(state / "runtime.env", "".join(f"{k}={v}\n" for k, v in runtime.items()))
    private_write(
        state / "postgres.env",
        "".join(
            f"{k}={values[k]}\n" for k in ("POSTGRES_USER", "POSTGRES_DB", "POSTGRES_PASSWORD")
        ),
    )
    private_write(state / "redis-password", values["DOCKER_LOCAL_REDIS_PASSWORD"])
    private_write(
        state / "redis.conf",
        'bind 0.0.0.0\nprotected-mode yes\nsave ""\nappendonly no\nmaxmemory-policy noeviction\nrequirepass '
        + json.dumps(values["DOCKER_LOCAL_REDIS_PASSWORD"])
        + "\n",
    )
    compose_keys = (
        "DOCKER_LOCAL_PROJECT_NAME",
        "DOCKER_LOCAL_API_PORT",
        "DOCKER_LOCAL_STARTUP_TIMEOUT_SECONDS",
        "CONTAINER_HEALTHCHECK_INTERVAL_SECONDS",
        "CONTAINER_HEALTHCHECK_TIMEOUT_SECONDS",
        "CONTAINER_HEALTHCHECK_START_PERIOD_SECONDS",
        "CONTAINER_HEALTHCHECK_RETRIES",
    )
    compose = {k: values[k] for k in compose_keys} | {
        "LOCAL_UID": str(os.getuid()),
        "LOCAL_GID": str(os.getgid()),
    }
    private_write(state / "compose.env", "".join(f"{k}={v}\n" for k, v in compose.items()))
    test = {k: v for k, v in runtime.items() if k in template}
    test.update(
        {
            "ENVIRONMENT": "test",
            "DATABASE_URL": "postgresql+psycopg://test:test@test-postgres:5432/postgres",
            "REDIS_URL": "redis://test-redis:6379/0",
            "P20_TEST_REDIS_URL": "redis://test-redis:6379/0",
            "P03_TEST_POSTGRES_ADMIN_URL": "postgresql://p03_admin:"
            + quote(values["DOCKER_LOCAL_TEST_POSTGRES_PASSWORD"], safe="")
            + "@test-postgres:5432/postgres",
            "IDENTITY_JWT_ISSUER": "https://identity.test.maroc-affiliate",
            "IDENTITY_JWT_AUDIENCE": "marketing-ai-test",
            "IDENTITY_JWT_HS256_SECRET": secrets.token_urlsafe(48),
            "OPENAI_ENABLED": "false",
            "META_LIVE_WRITES_ENABLED": "false",
        }
    )
    # Isolated tools never receive owner integration secrets or smoke/export credentials.
    for name in tuple(test):
        if name.startswith(
            ("OPENAI_", "LLM_", "META_OAUTH_", "OTEL_", "SENTRY_", "METRICS_", "SMOKE_")
        ):
            test.pop(name)
    private_write(state / "test.env", "".join(f"{k}={v}\n" for k, v in test.items()))
    private_write(
        state / "test-postgres.env",
        "POSTGRES_USER=p03_admin\nPOSTGRES_DB=postgres\nPOSTGRES_PASSWORD="
        + values["DOCKER_LOCAL_TEST_POSTGRES_PASSWORD"]
        + "\n",
    )


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3:
            raise BootstrapError("Usage: bootstrap.py CHECKOUT LOCAL_DEFAULTS")
        bootstrap(Path(sys.argv[1]), Path(sys.argv[2]))
        print("Local configuration validated; private files prepared.")
    except BootstrapError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1) from None
