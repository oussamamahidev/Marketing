"""Prove orchestration stops on migration errors and restores compatible images."""

import hashlib
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from marketing_ai.core.config import Settings
from marketing_ai.operations.deploy import deploy_release
from marketing_ai.operations.releases import (
    CompatibilityReview,
    HostInputs,
    Release,
    ReleaseError,
    SandboxChecks,
    SandboxReceipt,
    validate_release,
)

IMAGE = "ghcr.io/example/marketing-ai@sha256:" + "a" * 64
PREVIOUS = "ghcr.io/example/marketing-ai@sha256:" + "b" * 64


class Host:
    def __init__(self, failure: str | None = None) -> None:
        self.calls: list[str] = []
        self.failure = failure

    def migrate(self, release: Release) -> None:
        self.calls.append("migrate")
        if self.failure == "migrate":
            raise ReleaseError("migration rejected")

    def verify_schema(self, head: str) -> None:
        self.calls.append("verify-schema")

    def rollout(self, image: str) -> None:
        self.calls.append("rollback" if image == PREVIOUS else "rollout")

    def sandbox(self, release: Release) -> None:
        self.calls.append("sandbox")
        if self.failure == "sandbox":
            raise ReleaseError("sandbox rejected")

    def record_success(self, release: Release) -> None:
        self.calls.append("record")

    def stop_bootstrap(self) -> None:
        self.calls.append("stop-bootstrap")


@pytest.fixture
def operation_settings(settings_values: dict[str, Any]) -> Settings:
    return Settings(
        _env_file=None,
        **(
            settings_values
            | {
                "SMOKE_BASE_URL": "http://127.0.0.1:8000",
                "SMOKE_AUTH_TOKEN": "synthetic-fixture",
                "SMOKE_TIMEOUT_SECONDS": 1,
                "DEPLOY_HEALTH_TIMEOUT_SECONDS": 1,
                "DEPLOY_MONITOR_WINDOW_SECONDS": 1,
                "DEPLOY_MONITOR_INTERVAL_SECONDS": 1,
            }
        ),
    )


@pytest.fixture
def release() -> Release:
    return Release(
        image=IMAGE, source_sha="c" * 40, schema_head="0011_audit_notifications", ci_run_id=1
    )


def test_migration_failure_never_rolls_out(operation_settings: Settings, release: Release) -> None:
    host = Host("migrate")
    with pytest.raises(ReleaseError):
        deploy_release(operation_settings, host, release, PREVIOUS, smoke=lambda _: None)
    assert host.calls == ["migrate"]


@pytest.mark.parametrize("failed_stage", ["smoke", "sandbox"])
def test_failed_release_restores_previous_without_downgrade(
    operation_settings: Settings, release: Release, failed_stage: str
) -> None:
    host = Host("sandbox" if failed_stage == "sandbox" else None)
    calls = 0

    def smoke(_: Settings) -> None:
        nonlocal calls
        calls += 1
        if calls == 1 and failed_stage == "smoke":
            raise ReleaseError("smoke rejected")

    with pytest.raises(ReleaseError, match="rollback completed"):
        deploy_release(operation_settings, host, release, PREVIOUS, smoke=smoke)
    assert host.calls[-1] == "rollback"
    assert "record" not in host.calls
    assert host.calls.count("migrate") == 1


def test_monitor_failure_rejects_promotion(operation_settings: Settings, release: Release) -> None:
    host = Host()
    clock = [0.0]
    calls = 0

    def smoke(_: Settings) -> None:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise ReleaseError("monitor observation rejected")

    def sleep(seconds: float) -> None:
        clock[0] += seconds

    with pytest.raises(ReleaseError):
        deploy_release(
            operation_settings,
            host,
            release,
            PREVIOUS,
            smoke=smoke,
            monotonic=lambda: clock[0],
            sleep=sleep,
        )
    assert host.calls[-1] == "rollback" and "record" not in host.calls


def test_review_rejects_incompatible_rollback_before_mutation(release: Release) -> None:
    review = CompatibilityReview(
        source_sha=release.source_sha,
        target_head=release.schema_head,
        allowed_current_heads=[release.schema_head],
        rollback_image=PREVIOUS,
        rollback_supported_heads=[],
        migration_phase="expand",
        reviewed_revision_hashes={},
        reviewer="release-reviewer",
    )
    with pytest.raises(ReleaseError, match="post-migration schema"):
        validate_release(
            release,
            review,
            "example/marketing-ai",
            release.schema_head,
            PREVIOUS,
            Path("migrations/versions"),
        )


def test_review_rejects_changed_migration_bytes(release: Release, tmp_path: Path) -> None:
    (tmp_path / "revision.py").write_text(
        'revision="0011_audit_notifications"\ndown_revision="previous"\ndef upgrade(): pass\n'
    )
    review = CompatibilityReview(
        source_sha=release.source_sha,
        target_head=release.schema_head,
        allowed_current_heads=["previous"],
        rollback_image=PREVIOUS,
        rollback_supported_heads=[release.schema_head],
        migration_phase="expand",
        reviewed_revision_hashes={},
        reviewer="release-reviewer",
    )
    with pytest.raises(ReleaseError, match="exact reviewed"):
        validate_release(release, review, "example/marketing-ai", "previous", PREVIOUS, tmp_path)


def test_staging_receipt_requires_every_critical_scenario(release: Release) -> None:
    checks = {name: "PASS" for name in SandboxChecks.model_fields}
    accepted = SandboxReceipt.model_validate(
        {"image": release.image, "zero_spend": True, "checks": checks}
    )
    accepted.verify_image(release.image)
    with pytest.raises(ReleaseError, match="different image"):
        accepted.verify_image(PREVIOUS)
    for name in checks:
        with pytest.raises(ValidationError):
            SandboxReceipt.model_validate(
                {"image": release.image, "zero_spend": True, "checks": checks | {name: "FAIL"}}
            )
    with pytest.raises(ValidationError):
        SandboxReceipt.model_validate({"image": release.image, "zero_spend": True, "checks": {}})
    with pytest.raises(ValidationError):
        SandboxReceipt.model_validate(
            {"image": release.image, "zero_spend": False, "checks": checks}
        )


def test_production_reuses_staging_without_financial_sandbox_actions(
    operation_settings: Settings, release: Release
) -> None:
    host = Host()
    clock = [0.0]

    def sleep(seconds: float) -> None:
        clock[0] += seconds

    deploy_release(
        operation_settings.model_copy(update={"ENVIRONMENT": "production"}),
        host,
        release,
        PREVIOUS,
        smoke=lambda _: None,
        monotonic=lambda: clock[0],
        sleep=sleep,
    )
    assert host.calls == ["migrate", "verify-schema", "rollout", "record"]


@pytest.mark.parametrize(
    ("name", "bad"),
    [
        ("DEPLOY_IMAGE", "ghcr.io/example/marketing-ai:latest"),
        ("DEPLOY_ENVIRONMENT", "local"),
        ("DEPLOY_PROJECT", "invalid project;command"),
        ("DEPLOY_BIND_PORT", "0"),
        ("GITHUB_REPOSITORY", "untrusted/repo;command"),
    ],
)
def test_host_metadata_rejects_untrusted_release_inputs(
    tmp_path: Path, name: str, bad: str
) -> None:
    values = {
        "GITHUB_REPOSITORY": "example/marketing-ai",
        "DEPLOY_IMAGE": IMAGE,
        "DEPLOY_ENVIRONMENT": "production",
        "DEPLOY_PROJECT": "isolated-release",
        "DEPLOY_BIND_PORT": "8000",
        "DEPLOY_RUNTIME_ENV_FILE": str(tmp_path / "runtime"),
        "DEPLOY_SMOKE_ENV_FILE": str(tmp_path / "smoke"),
        "DEPLOY_STATE_DIR": str(tmp_path),
        "DEPLOY_COMPATIBILITY_FILE": str(tmp_path / "review"),
        "DEPLOY_RELEASE_FILE": str(tmp_path / "candidate"),
        "GH_TOKEN": "synthetic-never-forwarded-ci-credential",
    }
    inputs = HostInputs.from_environment(values)
    assert "synthetic-never-forwarded-ci-credential" not in repr(inputs)
    with pytest.raises(ValidationError):
        HostInputs.from_environment(values | {name: bad})
    with pytest.raises(ValidationError, match="sandbox"):
        HostInputs.from_environment(values | {"DEPLOY_ENVIRONMENT": "staging"})


@pytest.mark.parametrize("destructive", [False, True])
def test_unknown_or_destructive_migration_cannot_pass_exact_review(
    release: Release, tmp_path: Path, destructive: bool
) -> None:
    path = tmp_path / "revision.py"
    path.write_text(
        'revision="0011_audit_notifications"\ndown_revision="previous"\n'
        'def upgrade(): op.drop_table("durable_evidence")\n'
    )
    review = CompatibilityReview(
        source_sha=release.source_sha,
        target_head=release.schema_head,
        allowed_current_heads=["previous"],
        rollback_image=PREVIOUS,
        rollback_supported_heads=[release.schema_head],
        migration_phase="expand",
        reviewed_revision_hashes={
            release.schema_head: hashlib.sha256(path.read_bytes()).hexdigest()
        },
        reviewer="release-reviewer",
    )
    if not destructive:
        path.unlink()
    with pytest.raises(ReleaseError, match="destructive|unknown"):
        validate_release(release, review, "example/marketing-ai", "previous", PREVIOUS, tmp_path)


def test_failed_bootstrap_stops_candidate_and_never_claims_image_rollback(
    operation_settings: Settings, release: Release
) -> None:
    host = Host()

    def rejected_smoke(_: Settings) -> None:
        raise ReleaseError("bootstrap smoke rejected")

    with pytest.raises(ReleaseError, match="bootstrap candidate stopped"):
        deploy_release(operation_settings, host, release, None, smoke=rejected_smoke)
    assert host.calls == ["migrate", "verify-schema", "rollout", "stop-bootstrap"]


def test_failed_receipt_write_keeps_previous_accepted_state(
    operation_settings: Settings,
    release: Release,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    previous_record = state / "release-success.json"
    previous_record.write_text('{"image":"previous-accepted-release"}')
    original = previous_record.read_bytes()
    monkeypatch.chdir(tmp_path)
    # A real filesystem publication failure, without mocking the state-writing code.
    (tmp_path / "staging-result.json").mkdir()
    # The configured importlib pytest mode does not install the scripts namespace.
    spec = spec_from_file_location(
        "p22_deployment_cli", Path(__file__).resolve().parents[3] / "scripts/deploy.py"
    )
    assert spec is not None and spec.loader is not None
    cli = module_from_spec(spec)
    spec.loader.exec_module(cli)
    host = cli.DockerHost(
        operation_settings.model_copy(update={"ENVIRONMENT": "staging"}),
        tmp_path / "private-runtime",
        state,
        "11111111-1111-4111-8111-111111111111",
    )
    with pytest.raises(IsADirectoryError):
        host.record_success(release)
    assert previous_record.read_bytes() == original
