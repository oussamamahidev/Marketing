"""Local configuration security: preserve inputs, reject unsafe files and invalid policy."""

import runpy
from collections.abc import Callable
from pathlib import Path
from typing import cast
from urllib.parse import unquote, urlsplit

import pytest
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
namespace = runpy.run_path(str(ROOT / "scripts/docker/bootstrap.py"))
bootstrap = cast(Callable[[Path, Path], None], namespace["bootstrap"])
quote = cast(Callable[[str], str], namespace["dotenv_quote"])
BootstrapError = cast(type[Exception], namespace["BootstrapError"])
DEFAULTS = ROOT / "scripts/docker/local-defaults.env"


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    (tmp_path / ".env.example").write_text((ROOT / ".env.example").read_text())
    return tmp_path


def test_fresh_clone_is_complete_private_and_repeatable(checkout: Path) -> None:
    bootstrap(checkout, DEFAULTS)
    source = checkout / ".env"
    first = source.read_bytes()
    values = dotenv_values(source, interpolate=False)
    assert all(
        values[name]
        for name in (
            "POSTGRES_PASSWORD",
            "DOCKER_LOCAL_REDIS_PASSWORD",
            "IDENTITY_JWT_HS256_SECRET",
            "META_OAUTH_STATE_SIGNING_SECRET",
            "DATABASE_URL",
            "REDIS_URL",
            "MAX_REQUEST_BODY_BYTES",
        )
    )
    assert len(values["POSTGRES_PASSWORD"] or "") >= 48
    assert source.stat().st_mode & 0o777 == 0o600
    state = checkout / ".docker-local"
    assert state.stat().st_mode & 0o777 == 0o700
    for path in state.iterdir():
        assert path.stat().st_mode & 0o777 == 0o600
    runtime = dotenv_values(state / "runtime.env", interpolate=False)
    assert "POSTGRES_PASSWORD" not in runtime
    assert "CATALOG_SERVICE_BASE_URL" not in runtime
    assert not runtime.get("META_MCP_BASE_URL")
    assert urlsplit(runtime["REDIS_URL"] or "").password
    canonical = dotenv_values(checkout / ".env.example", interpolate=False)
    for name in ("MIN_DAILY_BUDGET_MAD", "MAX_DAILY_BUDGET_MAD", "DELIVERY_COST_PER_ORDER_MAD"):
        assert values[name] == canonical[name]
    bootstrap(checkout, DEFAULTS)
    assert source.read_bytes() == first


def test_existing_business_values_and_special_characters_are_preserved(checkout: Path) -> None:
    canonical = dotenv_values(checkout / ".env.example", interpolate=False)
    material = "literal-dollar-$'quoted'\\slash#:@/% space"
    original = (
        "# Owner inputs remain intact\nENVIRONMENT=local\n"
        "POSTGRES_PASSWORD=" + quote(material) + "\n"
        "IDENTITY_JWT_HS256_SECRET=" + quote(material) + "\n"
        "DOCKER_LOCAL_REDIS_PASSWORD=" + quote(material) + "\n"
        "MAX_DAILY_BUDGET_MAD=" + str(canonical["MIN_DAILY_BUDGET_MAD"]) + "\n"
        "CORS_ALLOW_ORIGINS=[]\n"
    )
    (checkout / ".env").write_text(original)
    bootstrap(checkout, DEFAULTS)
    actual = dotenv_values(checkout / ".env", interpolate=False)
    assert actual["POSTGRES_PASSWORD"] == material
    assert actual["IDENTITY_JWT_HS256_SECRET"] == material
    assert actual["MAX_DAILY_BUDGET_MAD"] == canonical["MIN_DAILY_BUDGET_MAD"]
    assert actual["CORS_ALLOW_ORIGINS"] == "[]"
    raw = (checkout / ".docker-local/runtime.env").read_text()
    assert "IDENTITY_JWT_HS256_SECRET=" + material + "\n" in raw
    redis_line = next(
        line.split("=", 1)[1] for line in raw.splitlines() if line.startswith("REDIS_URL=")
    )
    assert unquote(urlsplit(redis_line).password or "") == material
    assert "# Owner inputs remain intact" in (checkout / ".env").read_text()


@pytest.mark.parametrize(
    "content",
    [
        "CONTENT_HUB_APPROVED_STORAGE_HOSTS=not-json\n",
        'CONTENT_HUB_APPROVED_STORAGE_HOSTS=["https://invalid.example"]\n',
        'CONTENT_HUB_APPROVED_STORAGE_HOSTS={"host":"cdn.example.org"}\n',
        "ENVIRONMENT=production\n",
        "ENVIRONMENT=staging\n",
        "ENVIRONMENT=local\nBUDGET_CHANGE_REQUIRES_APPROVAL=false\n",  # pragma: allowlist secret (synthetic invalid config)
        "ENVIRONMENT=local\nDATABASE_POOL_SIZE=invalid\n",  # pragma: allowlist secret (synthetic invalid config)
        "ENVIRONMENT=local\nDOCKER_LOCAL_API_PORT=65536\n",  # pragma: allowlist secret (synthetic invalid config)
        "ENVIRONMENT=local\nENVIRONMENT=local\n",
    ],
)
def test_invalid_configuration_fails_without_rewriting_inputs(checkout: Path, content: str) -> None:
    source = checkout / ".env"
    source.write_text(content)
    with pytest.raises(BootstrapError):
        bootstrap(checkout, DEFAULTS)
    assert source.read_text() == content
    assert not (checkout / ".docker-local/runtime.env").exists()


def test_configuration_symlinks_are_rejected(checkout: Path, tmp_path: Path) -> None:
    target = tmp_path / "protected-owner-file"
    target.write_text("ENVIRONMENT=local\n")
    (checkout / ".env").symlink_to(target)
    with pytest.raises(BootstrapError):
        bootstrap(checkout, DEFAULTS)
    assert target.read_text() == "ENVIRONMENT=local\n"


@pytest.mark.parametrize("hosts", ["", "[]", '["cdn.example.org","images.example.org"]'])
def test_storage_host_array_survives_bootstrap(checkout: Path, hosts: str) -> None:
    source = checkout / ".env"
    key = "CONTENT_HUB_APPROVED_STORAGE_HOSTS"
    source.write_text(f"{key}={hosts}\n")
    bootstrap(checkout, DEFAULTS)
    assert dotenv_values(source, interpolate=False)[key] == (hosts or "[]")
    assert key not in dotenv_values(checkout / ".docker-local/runtime.env", interpolate=False)
