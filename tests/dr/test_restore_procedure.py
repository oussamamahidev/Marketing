"""P23 actual encrypted snapshot restore plus adversarial recovery boundaries.

Owns isolated synthetic evidence; never reads developer .env, providers or volumes.
Uses disposable PostgreSQL/GPG keys; default tests cover fail-closed input checks.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from pydantic import SecretStr
from sqlalchemy.engine import URL, make_url

from marketing_ai.core.config import Settings
from marketing_ai.infrastructure.database.models.campaigns import CampaignDraftModel
from marketing_ai.infrastructure.database.session import Database
from marketing_ai.operations.recovery import (
    BackupManifest,
    Commands,
    RecoveryFailure,
    application_smoke,
    canonical_constraint,
    capture_backup,
    check_objectives,
    decrypt_bundle,
    private_path,
    verify_database,
    verify_restore,
)

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("offset", [-1, 0, 1])
def test_rpo_boundary(settings: Settings, offset: int) -> None:
    incident = datetime.now(UTC)
    point = incident - timedelta(seconds=settings.RPO_MINUTES * 60 + offset)
    if offset > 0:
        with pytest.raises(RecoveryFailure, match="RPO_EXCEEDED"):
            check_objectives(
                settings, incident_at=incident, recovery_point=point, elapsed_seconds=0
            )
    else:
        check_objectives(settings, incident_at=incident, recovery_point=point, elapsed_seconds=0)


@pytest.mark.parametrize("offset", [-1, 0, 1])
def test_rto_boundary(settings: Settings, offset: int) -> None:
    incident = datetime.now(UTC)
    elapsed = settings.RTO_MINUTES * 60 + offset
    if offset > 0:
        with pytest.raises(RecoveryFailure, match="RTO_EXCEEDED"):
            check_objectives(
                settings, incident_at=incident, recovery_point=incident, elapsed_seconds=elapsed
            )
    else:
        check_objectives(
            settings, incident_at=incident, recovery_point=incident, elapsed_seconds=elapsed
        )


def test_future_recovery_point_rejected(settings: Settings) -> None:
    incident = datetime.now(UTC)
    with pytest.raises(RecoveryFailure, match="RPO_EXCEEDED"):
        check_objectives(
            settings,
            incident_at=incident,
            recovery_point=incident + timedelta(seconds=1),
            elapsed_seconds=0,
        )


def test_missing_watchdog_rejected_before_commands(settings: Settings) -> None:
    with pytest.raises(RecoveryFailure, match="RESTORE_COMMAND_TIMEOUT_REQUIRED"):
        Commands(settings.model_copy(update={"RESTORE_COMMAND_TIMEOUT_SECONDS": None}))


@pytest.mark.parametrize("mode", ["public", "missing", "symlink"])
def test_unsafe_inputs_rejected(tmp_path: Path, mode: str) -> None:
    path = tmp_path / "input"
    if mode == "public":
        path.write_text("synthetic")
        path.chmod(0o644)
    elif mode == "symlink":
        original = tmp_path / "original"
        original.write_text("synthetic")
        original.chmod(0o600)
        path.symlink_to(original)
    with pytest.raises(RecoveryFailure, match="PRIVATE_INPUT_REQUIRED"):
        private_path(path)


def test_unpinned_image_rejected_before_backup_access(settings: Settings, tmp_path: Path) -> None:
    with pytest.raises(RecoveryFailure, match="PINNED_POSTGRES_IMAGE_REQUIRED"):
        verify_restore(
            settings,
            backup=tmp_path / "absent",
            keyring=tmp_path,
            trusted_signer="A" * 40,
            postgres_image="postgres:latest",
            incident_at=datetime.now(UTC),
            migrations=ROOT / "migrations",
        )


def test_expired_rto_rejected_before_backup_access(settings: Settings, tmp_path: Path) -> None:
    with pytest.raises(RecoveryFailure, match="RTO_EXCEEDED"):
        verify_restore(
            settings,
            backup=tmp_path / "absent",
            keyring=tmp_path,
            trusted_signer="A" * 40,
            postgres_image="postgres@sha256:" + "a" * 64,
            incident_at=datetime.now(UTC) - timedelta(minutes=settings.RTO_MINUTES, seconds=1),
            migrations=ROOT / "migrations",
        )


def test_command_timeout_has_safe_error(
    settings: Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    policy = settings.model_copy(
        update={"RESTORE_COMMAND_TIMEOUT_SECONDS": 1}
    )  # Synthetic watchdog.
    with pytest.raises(RecoveryFailure, match="DEPENDENCY_TIMEOUT"):
        Commands(policy).run("restore", [sys.executable, "-c", "import time; time.sleep(5)"])
    event = json.loads(capsys.readouterr().out)
    assert event["outcome"] == "failure" and event["request_id"] == event["correlation_id"]


@pytest.fixture
def dr_settings(settings_values: dict[str, Any], postgres_url: URL) -> Settings:
    return Settings(
        _env_file=None,
        **(
            settings_values
            | {
                "DATABASE_URL": postgres_url.render_as_string(hide_password=False),
                "RESTORE_COMMAND_TIMEOUT_SECONDS": "45",
                "DATABASE_READINESS_TIMEOUT_SECONDS": "20",
            }
        ),
    )


@pytest.fixture
def migrated_dr(dr_settings: Settings, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Settings:
    for name, value in dr_settings.model_dump(mode="json").items():
        if isinstance(value, (list, tuple)):
            value = json.dumps(value)
        if value is not None:
            monkeypatch.setenv(name, str(value))
    monkeypatch.setenv("DATABASE_URL", dr_settings.DATABASE_URL.get_secret_value())
    monkeypatch.setenv(
        "IDENTITY_JWT_HS256_SECRET", dr_settings.IDENTITY_JWT_HS256_SECRET.get_secret_value()
    )
    monkeypatch.setenv(
        "META_OAUTH_STATE_SIGNING_SECRET",
        dr_settings.META_OAUTH_STATE_SIGNING_SECRET.get_secret_value()
        if dr_settings.META_OAUTH_STATE_SIGNING_SECRET
        else "",
    )
    monkeypatch.chdir(tmp_path)
    config = Config()
    config.set_main_option("script_location", str(ROOT / "migrations"))
    command.upgrade(config, "head")
    return dr_settings


@pytest.fixture
def backup_evidence(
    migrated_dr: Settings,
    tmp_path: Path,
    postgres_admin_url: URL,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[tuple[Settings, Path, Path, str, BackupManifest]]:
    settings = migrated_dr
    keyring = tmp_path / "keys"
    keyring.mkdir(mode=0o700)
    runner = Commands(settings)
    runner.run(
        "encrypt",
        [
            "gpg",
            "--homedir",
            str(keyring),
            "--batch",
            "--pinentry-mode",
            "loopback",
            "--passphrase",
            "",
            "--quick-generate-key",
            "P23 Synthetic Restore <p23@example.invalid>",
            "default",
            "default",
            "0",
        ],
    )
    keys = runner.run(
        "encrypt", ["gpg", "--homedir", str(keyring), "--with-colons", "--list-secret-keys"]
    ).decode()
    fingerprint = next(line.split(":")[9] for line in keys.splitlines() if line.startswith("fpr:"))
    seller, draft = uuid4(), uuid4()

    async def seed() -> None:
        database = Database(settings)
        try:
            async with database.session() as session, session.begin():
                now = datetime.now(UTC)
                session.add(
                    CampaignDraftModel(
                        draft_id=draft,
                        seller_id=seller,
                        product_id=uuid4(),
                        creative_id=uuid4(),
                        ad_account_id="act_synthetic",
                        goal="SALES",
                        budget_centimes=settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
                        instructions="synthetic restore witness",
                        status="DRAFT",
                        version=1,
                        payload_digest="a" * 64,
                        created_at=now,
                        updated_at=now,
                    )
                )
        finally:
            await database.close()

    asyncio.run(seed())
    # Locate only the session-owned test container via its generated mapped port.
    names = (
        runner.run(
            "dump",
            ["docker", "ps", "--filter", "ancestor=postgres:17-bookworm", "--format", "{{.ID}}"],
        )
        .decode()
        .splitlines()
    )
    container = next(
        name
        for name in names
        if str(postgres_admin_url.port)
        in runner.run("dump", ["docker", "port", name, "5432/tcp"]).decode()
    )
    # Hosted runners may have an older pg_dump than this PostgreSQL 17 source.
    # Route the CLI's real client call to this fixture-owned server's matching
    # binary, without installing packages or mocking dump data/snapshot semantics.
    client_dir = tmp_path / "client"
    client_dir.mkdir(mode=0o700)
    wrapper = client_dir / "pg_dump"
    wrapper.write_text(
        "#!"
        + sys.executable
        + "\n"
        + "import os, subprocess, sys\nfrom pathlib import Path\n"
        + "values=dict(line.split('=',1) for line in Path(os.environ['PGSERVICEFILE']).read_text().splitlines() if line and not line.startswith('['))\n"
        + "argv=['docker','exec','-e','PGPASSWORD',"
        + repr(container)
        + ",'pg_dump','-h','127.0.0.1','-U',values['user'],'-d',values['dbname'],*sys.argv[1:]]\n"
        + "raise SystemExit(subprocess.call(argv,env=os.environ.copy() | {'PGPASSWORD':values['password']}))\n"
    )
    wrapper.chmod(0o700)
    monkeypatch.setenv("PATH", str(client_dir) + os.pathsep + os.environ.get("PATH", ""))
    backup = tmp_path / "backup.gpg"
    tmp_path.chmod(0o700)
    # Docker pg_dump client reads the same exported snapshot as the host connection.
    capture_backup(
        settings,
        output=backup,
        keyring=keyring,
        signing_key=fingerprint,
        recipient=fingerprint,
        seller_id=seller,
        draft_id=draft,
        pg_dump=[
            "docker",
            "exec",
            "-e",
            "PGPASSWORD",
            container,
            "pg_dump",
            "-h",
            "127.0.0.1",
            "-U",
            "p03_test",
            "-d",
            str(make_url(settings.DATABASE_URL.get_secret_value()).database),
        ],
    )
    work = tmp_path / "decrypted"
    work.mkdir(mode=0o700)
    manifest = decrypt_bundle(
        runner, backup=backup, keyring=keyring, trusted_signer=fingerprint, work=work
    )
    yield settings, backup, keyring, fingerprint, manifest
    runner.run("encrypt", ["gpgconf", "--homedir", str(keyring), "--kill", "all"])


@pytest.mark.database
def test_actual_signed_encrypted_backup_restores_and_application_reads(
    backup_evidence: tuple[Settings, Path, Path, str, BackupManifest],
) -> None:
    settings, backup, keyring, fingerprint, manifest = backup_evidence
    image = json.loads(
        Commands(settings).run(
            "sandbox_start",
            [
                "docker",
                "image",
                "inspect",
                "postgres:17-bookworm",
                "--format",
                "{{json .RepoDigests}}",
            ],
        )
    )[0]
    # Live URL is deliberately unreachable: verifier must use only its owned sandbox.
    policy = settings.model_copy(
        update={"DATABASE_URL": SecretStr("postgresql+psycopg://unused:unused@127.0.0.1:1/never")}
    )
    receipt = verify_restore(
        policy,
        backup=backup,
        keyring=keyring,
        trusted_signer=fingerprint,
        postgres_image=image,
        incident_at=datetime.now(UTC),
        migrations=ROOT / "migrations",
    )
    assert receipt["status"] == "PASS"
    assert receipt["table_counts"] == manifest.table_counts
    assert "readonly_tenant_repository" in str(receipt["checks"])
    print(json.dumps({"event": "verified_disposable_restore_receipt", "receipt": receipt}))
    assert (
        Commands(settings).run(
            "sandbox_cleanup",
            ["docker", "ps", "-a", "--filter", "name=p23-restore-", "--format", "{{.Names}}"],
        )
        == b""
    )
    # Backup capture and independent restore never change source snapshot counts.
    verify_database(settings, manifest)


@pytest.mark.database
@pytest.mark.parametrize(
    "fault",
    [
        "wrong_signer",
        "corrupt_ciphertext",
        "counts",
        "constraint",
        "audit_trigger",
        "audit_function",
        "index",
        "column_default",
        "smoke",
        "missing_record",
    ],
)
def test_restore_rejects_corruption_and_inconsistent_state(
    backup_evidence: tuple[Settings, Path, Path, str, BackupManifest], fault: str, tmp_path: Path
) -> None:
    settings, backup, keyring, fingerprint, manifest = backup_evidence
    if fault in {"wrong_signer", "corrupt_ciphertext"}:
        if fault == "corrupt_ciphertext":
            data = bytearray(backup.read_bytes())
            data[len(data) // 2] ^= 1
            backup.write_bytes(data)
        with pytest.raises(RecoveryFailure):
            decrypt_bundle(
                Commands(settings),
                backup=backup,
                keyring=keyring,
                trusted_signer="0" * 40 if fault == "wrong_signer" else fingerprint,
                work=tmp_path,
            )
        return
    if fault == "counts":
        manifest = manifest.model_copy(
            update={
                "table_counts": manifest.table_counts
                | {"campaign_drafts": manifest.table_counts["campaign_drafts"] + 1}
            }
        )
    elif fault == "smoke":
        manifest = manifest.model_copy(
            update={
                "smoke": manifest.smoke.model_copy(
                    update={"budget_centimes": manifest.smoke.budget_centimes + 1}
                )
            }
        )
    elif fault == "missing_record":
        manifest = manifest.model_copy(
            update={"smoke": manifest.smoke.model_copy(update={"draft_id": uuid4()})}
        )
    else:
        url = make_url(settings.DATABASE_URL.get_secret_value())
        with psycopg.connect(
            url.set(drivername="postgresql").render_as_string(hide_password=False)
        ) as connection:
            if fault == "constraint":
                connection.execute(
                    "ALTER TABLE campaign_drafts DROP CONSTRAINT ck_campaign_drafts_campaign_draft_budget_positive"
                )
            elif fault == "audit_function":
                connection.execute(
                    "CREATE OR REPLACE FUNCTION reject_audit_mutation() RETURNS trigger "
                    "LANGUAGE plpgsql AS $$ BEGIN RETURN OLD; END; $$"
                )
            elif fault == "index":
                connection.execute("DROP INDEX ix_campaign_drafts_seller_id")
            elif fault == "column_default":
                connection.execute("ALTER TABLE campaign_drafts ALTER COLUMN version SET DEFAULT 1")
            else:
                connection.execute("ALTER TABLE audit_events DISABLE TRIGGER audit_no_mutation")
    with pytest.raises(RecoveryFailure):
        verify_database(settings, manifest)


@pytest.mark.database
def test_readonly_application_smoke_rejects_write_permissions(
    backup_evidence: tuple[Settings, Path, Path, str, BackupManifest],
) -> None:
    settings, _, _, _, manifest = backup_evidence
    asyncio.run(application_smoke(settings, manifest))
    url = make_url(settings.DATABASE_URL.get_secret_value())
    with psycopg.connect(
        url.set(drivername="postgresql").render_as_string(hide_password=False)
    ) as connection:
        connection.execute("SET TRANSACTION READ ONLY")
        with pytest.raises(psycopg.errors.ReadOnlySqlTransaction):
            connection.execute("UPDATE campaign_drafts SET version=version+1")


def test_pg_dump_equivalent_constraint_casts_preserve_policy() -> None:
    before = "CHECK (((role)::text = ANY ((ARRAY['user'::character varying, 'assistant'::character varying])::text[])))"
    after = "CHECK (((role)::text = ANY (ARRAY[('user'::character varying)::text, ('assistant'::character varying)::text])))"
    assert canonical_constraint(before) == canonical_constraint(after)
    assert canonical_constraint(before) != canonical_constraint(after.replace("assistant", "admin"))
    assert canonical_constraint("CHECK (budget_centimes > 0)") != canonical_constraint(
        "CHECK (budget_centimes >= 0)"
    )


def test_whole_recovery_watchdog_bounds_python_work() -> None:
    import time

    from marketing_ai.operations.recovery import recovery_deadline

    # Synthetic subsecond watchdog proves synchronous work cannot evade the budget.
    with pytest.raises(RecoveryFailure, match="RTO_EXCEEDED"):
        with recovery_deadline(0.02):
            time.sleep(1)


def test_helper_failure_withholds_stderr_and_service_secrets(
    settings: Settings, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("IDENTITY_JWT_HS256_SECRET", "synthetic-private-marker")
    policy = settings.model_copy(update={"RESTORE_COMMAND_TIMEOUT_SECONDS": 2})
    helper = "import os,sys; assert 'IDENTITY_JWT_HS256_SECRET' not in os.environ; print('unsafe-driver-detail',file=sys.stderr); sys.exit(1)"
    with pytest.raises(RecoveryFailure, match="DEPENDENCY_COMMAND_FAILED"):
        Commands(policy).run("restore", [sys.executable, "-c", helper])
    output = capsys.readouterr()
    assert "unsafe-driver-detail" not in output.out + output.err
    assert "synthetic-private-marker" not in output.out + output.err


def write_private_config(settings: Settings, path: Path) -> None:
    values = settings.model_dump(mode="json")
    for name in type(settings).model_fields:
        value = getattr(settings, name)
        if isinstance(value, SecretStr):
            values[name] = value.get_secret_value()
    path.write_text(
        "".join(
            f"{name}={json.dumps(value)}\n" for name, value in values.items() if value is not None
        )
    )
    path.chmod(0o600)


def pg_image(settings: Settings) -> str:
    return str(
        json.loads(
            Commands(settings).run(
                "sandbox_start",
                [
                    "docker",
                    "image",
                    "inspect",
                    "postgres:17-bookworm",
                    "--format",
                    "{{json .RepoDigests}} ",
                ],
            )
        )[0]
    )


@pytest.mark.database
def test_operator_cli_creates_and_restores_a_real_backup(
    backup_evidence: tuple[Settings, Path, Path, str, BackupManifest], tmp_path: Path
) -> None:
    import subprocess

    settings, _, keyring, signer, manifest = backup_evidence
    config = tmp_path / "operator.env"
    write_private_config(settings, config)
    backup = tmp_path / "operator-backup.gpg"
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            str(ROOT / "scripts/create_backup.py"),
            "--config-file",
            str(config),
            "--output",
            str(backup),
            "--keyring",
            str(keyring),
            "--signing-key",
            signer,
            "--recipient",
            signer,
            "--seller-id",
            str(manifest.smoke.seller_id),
            "--draft-id",
            str(manifest.smoke.draft_id),
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout
    assert json.loads(result.stdout.splitlines()[-1])["status"] == "CAPTURED_UNVERIFIED"
    assert backup.stat().st_mode & 0o077 == 0
    argv = [
        sys.executable,
        "-B",
        str(ROOT / "scripts/verify_restore.py"),
        "--config-file",
        str(config),
        "--backup",
        str(backup),
        "--keyring",
        str(keyring),
        "--trusted-signer",
        signer,
        "--postgres-image",
        pg_image(settings),
        "--incident-at",
        datetime.now(UTC).isoformat(),
    ]
    result = subprocess.run(argv, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout
    receipt = json.loads(result.stdout.splitlines()[-1])
    assert receipt["status"] == "PASS"
    assert receipt["table_counts"] == manifest.table_counts
    events = [json.loads(line) for line in result.stdout.splitlines() if line.startswith("{")]
    assert {event["request_id"] for event in events} == {receipt["request_id"]}
    assert settings.DATABASE_URL.get_secret_value() not in result.stdout + result.stderr
    # Retrying verification creates another isolated target, not another campaign.
    result = subprocess.run(argv, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout
    assert json.loads(result.stdout.splitlines()[-1])["table_counts"] == manifest.table_counts


@pytest.mark.database
def test_concurrent_capture_preserves_exactly_one_completed_backup(
    backup_evidence: tuple[Settings, Path, Path, str, BackupManifest],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import os
    import threading
    from concurrent.futures import ThreadPoolExecutor

    settings, _, keyring, signer, manifest = backup_evidence
    output = tmp_path / "concurrent.gpg"
    original = os.link
    barrier = threading.Barrier(2)

    def publish(src: Path, dst: Path) -> None:
        barrier.wait(timeout=30)  # Isolated harness watchdog.
        original(src, dst)

    monkeypatch.setattr(os, "link", publish)

    def capture() -> str:
        try:
            capture_backup(
                settings,
                output=output,
                keyring=keyring,
                signing_key=signer,
                recipient=signer,
                seller_id=manifest.smoke.seller_id,
                draft_id=manifest.smoke.draft_id,
            )
            return "CAPTURED_UNVERIFIED"
        except RecoveryFailure as failure:
            return str(failure)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: capture(), range(2)))
    assert sorted(results) == ["CAPTURED_UNVERIFIED", "OUTPUT_ALREADY_EXISTS"]
    work = tmp_path / "concurrent-decrypt"
    work.mkdir(mode=0o700)
    recovered = decrypt_bundle(
        Commands(settings), backup=output, keyring=keyring, trusted_signer=signer, work=work
    )
    assert recovered.table_counts == manifest.table_counts
    receipt = verify_restore(
        settings,
        backup=output,
        keyring=keyring,
        trusted_signer=signer,
        postgres_image=pg_image(settings),
        incident_at=datetime.now(UTC),
        migrations=ROOT / "migrations",
    )
    assert receipt["status"] == "PASS"


@pytest.mark.database
@pytest.mark.parametrize("fault", ["malformed_dump", "cancelled", "sigterm", "deadline"])
def test_partial_restore_or_cancellation_cleans_owned_sandbox(
    backup_evidence: tuple[Settings, Path, Path, str, BackupManifest],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fault: str,
) -> None:
    settings, backup, keyring, signer, manifest = backup_evidence
    original = Commands.run
    owned: list[str] = []

    def command(self: Commands, stage: str, argv: list[str], **kwargs: Any) -> bytes:
        if stage == "sandbox_start" and "--name" in argv:
            owned.append(argv[argv.index("--name") + 1])
        if fault == "cancelled" and stage == "sandbox_copy":
            raise KeyboardInterrupt
        if fault in {"sigterm", "deadline"} and stage == "sandbox_copy":
            import signal

            signal.raise_signal(signal.SIGTERM if fault == "sigterm" else signal.SIGALRM)
        if fault == "malformed_dump" and stage == "restore":
            original(
                self,
                "sandbox_copy",
                ["docker", "exec", argv[2], "sh", "-c", "printf malformed > /tmp/database.dump"],
            )
        return original(self, stage, argv, **kwargs)

    monkeypatch.setattr(Commands, "run", command)
    expected = KeyboardInterrupt if fault == "cancelled" else RecoveryFailure
    from marketing_ai.operations.recovery import interruptible_recovery

    with interruptible_recovery(), pytest.raises(expected):
        verify_restore(
            settings,
            backup=backup,
            keyring=keyring,
            trusted_signer=signer,
            postgres_image=pg_image(settings),
            incident_at=datetime.now(UTC),
            migrations=ROOT / "migrations",
        )
    assert len(owned) == 1
    names = Commands(settings).run(
        "sandbox_cleanup",
        ["docker", "ps", "-a", "--filter", "name=" + owned[0], "--format", "{{.Names}}"],
    )
    assert names == b""
    verify_database(settings, manifest)


def test_operator_cli_rejects_bad_config_without_leaking_input(tmp_path: Path) -> None:
    import subprocess

    config = tmp_path / "broken.env"
    config.write_text("DATABASE_URL=unsafe-private-config-marker\n")
    config.chmod(0o600)
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            str(ROOT / "scripts/verify_restore.py"),
            "--config-file",
            str(config),
            "--backup",
            str(tmp_path / "missing"),
            "--keyring",
            str(tmp_path),
            "--trusted-signer",
            "A" * 40,
            "--postgres-image",
            "postgres@sha256:" + "a" * 64,
            "--incident-at",
            datetime.now(UTC).isoformat(),
        ],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 1
    assert json.loads(result.stdout)["status"] == "FAIL"
    assert "unsafe-private-config-marker" not in result.stdout + result.stderr


@pytest.mark.database
def test_dump_and_counts_share_snapshot_during_concurrent_source_commit(
    backup_evidence: tuple[Settings, Path, Path, str, BackupManifest],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings, _, keyring, signer, witness = backup_evidence
    original = Commands.run
    committed: list[bool] = []

    def dump(self: Commands, stage: str, argv: list[str], **kwargs: Any) -> bytes:
        if stage == "dump" and "--snapshot" in argv:
            url = make_url(settings.DATABASE_URL.get_secret_value())
            with psycopg.connect(
                url.set(drivername="postgresql").render_as_string(hide_password=False)
            ) as connection:
                connection.execute(
                    "INSERT INTO campaign_drafts (draft_id,seller_id,product_id,creative_id,ad_account_id,goal,budget_centimes,instructions,status,version,payload_digest,created_at,updated_at) SELECT %s,seller_id,product_id,creative_id,ad_account_id,goal,budget_centimes,instructions,status,version,payload_digest,created_at,updated_at FROM campaign_drafts WHERE seller_id=%s AND draft_id=%s",
                    (uuid4(), witness.smoke.seller_id, witness.smoke.draft_id),
                )
            committed.append(True)
        return original(self, stage, argv, **kwargs)

    monkeypatch.setattr(Commands, "run", dump)
    backup = tmp_path / "concurrent-source.gpg"
    capture_backup(
        settings,
        output=backup,
        keyring=keyring,
        signing_key=signer,
        recipient=signer,
        seller_id=witness.smoke.seller_id,
        draft_id=witness.smoke.draft_id,
    )
    assert committed == [True]
    receipt = verify_restore(
        settings,
        backup=backup,
        keyring=keyring,
        trusted_signer=signer,
        postgres_image=pg_image(settings),
        incident_at=datetime.now(UTC),
        migrations=ROOT / "migrations",
    )
    assert receipt["table_counts"] == witness.table_counts  # New commit is outside snapshot.
    url = make_url(settings.DATABASE_URL.get_secret_value())
    with psycopg.connect(
        url.set(drivername="postgresql").render_as_string(hide_password=False)
    ) as connection:
        count = connection.execute("SELECT count(*) FROM campaign_drafts").fetchone()
        assert count == (witness.table_counts["campaign_drafts"] + 1,)


@pytest.mark.database
@pytest.mark.parametrize("fault", ["archive_paths", "checksum", "old_head"])
def test_signed_malformed_artifacts_fail_before_sandbox_creation(
    backup_evidence: tuple[Settings, Path, Path, str, BackupManifest],
    tmp_path: Path,
    fault: str,
) -> None:
    import tarfile

    from marketing_ai.operations.recovery import require_schema_head

    settings, _, keyring, signer, manifest = backup_evidence
    if fault == "old_head":
        with pytest.raises(RecoveryFailure, match="SCHEMA_REVISION_MISMATCH"):
            require_schema_head(
                manifest.model_copy(update={"schema_head": "0001_persistence_foundation"}),
                ROOT / "migrations",
            )
        return
    work = tmp_path / "bad-input"
    work.mkdir(mode=0o700)
    (work / "manifest.json").write_text(manifest.model_dump_json())
    (work / "database.dump").write_bytes(b"invalid custom dump")
    bundle = work / "input.tar"
    with tarfile.open(bundle, "w") as archive:
        archive.add(work / "manifest.json", arcname="manifest.json")
        archive.add(
            work / "database.dump",
            arcname="../database.dump" if fault == "archive_paths" else "database.dump",
        )
    backup = work / "bad.gpg"
    Commands(settings).run(
        "encrypt",
        [
            "gpg",
            "--homedir",
            str(keyring),
            "--batch",
            "--pinentry-mode",
            "error",
            "--trust-model",
            "always",
            "--local-user",
            signer,
            "--recipient",
            signer,
            "--output",
            str(backup),
            "--sign",
            "--encrypt",
            str(bundle),
        ],
    )
    backup.chmod(0o600)
    decoded = work / "decoded"
    decoded.mkdir(mode=0o700)
    expected = "INVALID_BACKUP_BUNDLE" if fault == "archive_paths" else "BACKUP_CHECKSUM_MISMATCH"
    with pytest.raises(RecoveryFailure, match=expected):
        decrypt_bundle(
            Commands(settings), backup=backup, keyring=keyring, trusted_signer=signer, work=decoded
        )
    assert (work / "database.dump").read_bytes() == b"invalid custom dump"


def test_remote_docker_is_rejected_before_backup_decryption(
    settings: Settings, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("DOCKER_CONTEXT", raising=False)
    monkeypatch.setenv("DOCKER_HOST", "tcp://untrusted.example.invalid:2375")
    policy = settings.model_copy(update={"RESTORE_COMMAND_TIMEOUT_SECONDS": 2})
    with pytest.raises(RecoveryFailure, match="LOCAL_DOCKER_REQUIRED"):
        verify_restore(
            policy,
            backup=tmp_path / "absent",
            keyring=tmp_path,
            trusted_signer="A" * 40,
            postgres_image="postgres@sha256:" + "a" * 64,
            incident_at=datetime.now(UTC),
            migrations=ROOT / "migrations",
        )


@pytest.mark.database
def test_expired_backup_signing_key_fails_closed(
    backup_evidence: tuple[Settings, Path, Path, str, BackupManifest],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings, backup, keyring, signer, _ = backup_evidence
    runner = Commands(settings)
    # Synthetic GPG expiry/clock only; no deployment key-lifetime policy is chosen.
    runner.run(
        "encrypt", ["gpg", "--homedir", str(keyring), "--batch", "--quick-set-expire", signer, "1d"]
    )
    original = Commands.run
    fake_clock = str(int((datetime.now(UTC) + timedelta(days=2)).timestamp())) + "!"

    def command(self: Commands, stage: str, argv: list[str], **kwargs: Any) -> bytes:
        if stage == "decrypt":
            argv = [argv[0], "--faked-system-time", fake_clock, *argv[1:]]
        return original(self, stage, argv, **kwargs)

    monkeypatch.setattr(Commands, "run", command)
    with pytest.raises(RecoveryFailure):
        decrypt_bundle(runner, backup=backup, keyring=keyring, trusted_signer=signer, work=tmp_path)


@pytest.mark.database
@pytest.mark.parametrize("key_kind", ["primary", "subkey"])
def test_capture_pins_reviewed_signing_key_with_signing_subkeys_present(
    backup_evidence: tuple[Settings, Path, Path, str, BackupManifest],
    tmp_path: Path,
    key_kind: str,
) -> None:
    settings, _, keyring, primary, manifest = backup_evidence
    runner = Commands(settings)
    # Actual GPG key selection, not a simulated status record. No key-lifetime
    # policy is selected: these are temporary, synthetic test keys only.
    runner.run(
        "encrypt",
        [
            "gpg",
            "--homedir",
            str(keyring),
            "--batch",
            "--pinentry-mode",
            "loopback",
            "--passphrase",
            "",
            "--quick-add-key",
            primary,
            "ed25519",
            "sign",
            "0",
        ],
    )
    listing = (
        runner.run(
            "encrypt", ["gpg", "--homedir", str(keyring), "--with-colons", "--list-secret-keys"]
        )
        .decode()
        .splitlines()
    )
    reviewed = primary
    if key_kind == "subkey":
        for index, line in enumerate(listing):
            if line.startswith("ssb:") and "s" in line.split(":")[11]:
                reviewed = listing[index + 1].split(":")[9]
                break
        assert reviewed != primary
        # A newer alternative must not replace the explicitly reviewed subkey.
        runner.run(
            "encrypt",
            [
                "gpg",
                "--homedir",
                str(keyring),
                "--batch",
                "--pinentry-mode",
                "loopback",
                "--passphrase",
                "",
                "--quick-add-key",
                primary,
                "ed25519",
                "sign",
                "0",
            ],
        )
    output = tmp_path / "pinned-key.gpg"
    capture_backup(
        settings,
        output=output,
        keyring=keyring,
        signing_key=reviewed,
        recipient=primary,
        seller_id=manifest.smoke.seller_id,
        draft_id=manifest.smoke.draft_id,
    )
    decoded = tmp_path / "pinned-decoded"
    decoded.mkdir(mode=0o700)
    evidence = decrypt_bundle(
        runner,
        backup=output,
        keyring=keyring,
        trusted_signer=reviewed,
        work=decoded,
    )
    assert evidence.table_counts == manifest.table_counts
    assert (
        verify_restore(
            settings,
            backup=output,
            keyring=keyring,
            trusted_signer=reviewed,
            postgres_image=pg_image(settings),
            incident_at=datetime.now(UTC),
            migrations=ROOT / "migrations",
        )["status"]
        == "PASS"
    )


@pytest.mark.parametrize(
    "fault",
    [
        "missing_seller",
        "invalid_draft",
        "zero_budget",
        "zero_version",
        "boolean_count",
        "fractional_count",
        "negative_count",
        "empty_counts",
        "naive_time",
        "extra_field",
    ],
)
def test_manifest_rejects_invalid_identifiers_and_schema(fault: str, settings: Settings) -> None:
    from pydantic import ValidationError

    value: dict[str, Any] = {
        "format": "maroc-affiliate-pg-custom-v1",
        "recovery_point": datetime.now(UTC).isoformat(),
        "schema_head": "0011_audit_notifications",
        "dump_sha256": "a" * 64,
        "schema_sha256": "b" * 64,
        "table_counts": {"campaign_drafts": 1},
        "smoke": {
            "seller_id": str(uuid4()),
            "draft_id": str(uuid4()),
            "budget_centimes": settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
            "version": 1,
            "status": "DRAFT",
            "payload_digest": "c" * 64,
        },
    }
    if fault == "missing_seller":
        del value["smoke"]["seller_id"]
    elif fault == "invalid_draft":
        value["smoke"]["draft_id"] = "not-a-uuid"
    elif fault == "zero_budget":
        value["smoke"]["budget_centimes"] = 0
    elif fault == "zero_version":
        value["smoke"]["version"] = 0
    elif fault == "boolean_count":
        value["table_counts"]["campaign_drafts"] = True
    elif fault == "fractional_count":
        value["table_counts"]["campaign_drafts"] = 1.5
    elif fault == "negative_count":
        value["table_counts"]["campaign_drafts"] = -1
    elif fault == "empty_counts":
        value["table_counts"] = {}
    elif fault == "naive_time":
        value["recovery_point"] = datetime.now(UTC).replace(tzinfo=None).isoformat()
    elif fault == "extra_field":
        value["unknown"] = "not-allowed"
    with pytest.raises(ValidationError):
        BackupManifest.model_validate_json(json.dumps(value))


@pytest.mark.database
@pytest.mark.parametrize("fault", ["unsigned", "plaintext", "missing_decryption_key", "revoked"])
def test_backup_authentication_requires_encryption_signature_and_available_keys(
    backup_evidence: tuple[Settings, Path, Path, str, BackupManifest],
    tmp_path: Path,
    fault: str,
) -> None:
    settings, backup, keyring, signer, _ = backup_evidence
    runner = Commands(settings)
    verify_keyring = keyring
    if fault in {"unsigned", "plaintext"}:
        backup = tmp_path / (fault + ".gpg")
        runner.run(
            "encrypt",
            [
                "gpg",
                "--homedir",
                str(keyring),
                "--batch",
                "--pinentry-mode",
                "error",
                "--trust-model",
                "always",
                "--local-user",
                signer + "!",
                "--recipient",
                signer,
                "--output",
                str(backup),
                "--encrypt" if fault == "unsigned" else "--sign",
                str(tmp_path / "decrypted" / "bundle.tar"),
            ],
        )
        backup.chmod(0o600)
    elif fault == "missing_decryption_key":
        verify_keyring = tmp_path / "public-only-keys"
        verify_keyring.mkdir(mode=0o700)
        public = runner.run("encrypt", ["gpg", "--homedir", str(keyring), "--export", signer])
        runner.run(
            "encrypt",
            ["gpg", "--homedir", str(verify_keyring), "--batch", "--import"],
            input=public,
        )
    else:
        # Import the actual synthetic key's generated revocation certificate.
        certificate = (keyring / "openpgp-revocs.d" / (signer + ".rev")).read_text()
        runner.run(
            "encrypt",
            ["gpg", "--homedir", str(keyring), "--batch", "--import"],
            input=certificate.replace(":-----BEGIN", "-----BEGIN").encode(),
        )
    decoded = tmp_path / "rejected-decoded"
    decoded.mkdir(mode=0o700)
    try:
        with pytest.raises(RecoveryFailure):
            decrypt_bundle(
                runner,
                backup=backup,
                keyring=verify_keyring,
                trusted_signer=signer,
                work=decoded,
            )
    finally:
        if verify_keyring != keyring:
            runner.run("encrypt", ["gpgconf", "--homedir", str(verify_keyring), "--kill", "all"])
    assert not (decoded / "database.dump").exists()


@pytest.mark.database
@pytest.mark.parametrize("fault", ["symlink", "duplicate"])
def test_signed_archive_rejects_links_and_duplicate_members(
    backup_evidence: tuple[Settings, Path, Path, str, BackupManifest],
    tmp_path: Path,
    fault: str,
) -> None:
    import tarfile

    settings, _, keyring, signer, _ = backup_evidence
    bundle = tmp_path / "hostile.tar"
    with tarfile.open(bundle, "w") as archive:
        archive.add(tmp_path / "decrypted" / "manifest.json", arcname="manifest.json")
        if fault == "symlink":
            member = tarfile.TarInfo("database.dump")
            member.type = tarfile.SYMTYPE
            member.linkname = "../outside"
            archive.addfile(member)
        else:
            archive.add(tmp_path / "decrypted" / "manifest.json", arcname="manifest.json")
    backup = tmp_path / "hostile.gpg"
    runner = Commands(settings)
    runner.run(
        "encrypt",
        [
            "gpg",
            "--homedir",
            str(keyring),
            "--batch",
            "--pinentry-mode",
            "error",
            "--trust-model",
            "always",
            "--local-user",
            signer + "!",
            "--recipient",
            signer,
            "--output",
            str(backup),
            "--sign",
            "--encrypt",
            str(bundle),
        ],
    )
    backup.chmod(0o600)
    decoded = tmp_path / "hostile-decoded"
    decoded.mkdir(mode=0o700)
    with pytest.raises(RecoveryFailure, match="INVALID_BACKUP_BUNDLE"):
        decrypt_bundle(
            runner,
            backup=backup,
            keyring=keyring,
            trusted_signer=signer,
            work=decoded,
        )
    assert not (decoded / "manifest.json").exists()
    assert not (tmp_path / "outside").exists()


@pytest.mark.database
def test_cleanup_failure_cannot_return_pass_and_leaves_owned_resource_identifiable(
    backup_evidence: tuple[Settings, Path, Path, str, BackupManifest],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings, backup, keyring, signer, manifest = backup_evidence
    original = Commands.run
    owned: list[str] = []
    request_id = uuid4()

    def failed_cleanup(self: Commands, stage: str, argv: list[str], **kwargs: Any) -> bytes:
        if stage == "sandbox_start" and "--name" in argv:
            owned.append(argv[argv.index("--name") + 1])
        if stage == "sandbox_cleanup":
            raise RecoveryFailure("DEPENDENCY_COMMAND_FAILED")
        return original(self, stage, argv, **kwargs)

    monkeypatch.setattr(Commands, "run", failed_cleanup)
    try:
        with pytest.raises(RecoveryFailure, match="DEPENDENCY_COMMAND_FAILED"):
            verify_restore(
                settings,
                backup=backup,
                keyring=keyring,
                trusted_signer=signer,
                postgres_image=pg_image(settings),
                incident_at=datetime.now(UTC),
                migrations=ROOT / "migrations",
                request_id=request_id,
            )
        assert len(owned) == 1
        labels = original(
            Commands(settings),
            "sandbox_environment",
            [
                "docker",
                "inspect",
                "--format",
                '{{index .Config.Labels "marketing-ai.recovery"}}',
                owned[0],
            ],
        )
        assert labels.decode().strip() == str(request_id)
    finally:
        for container in owned:
            original(Commands(settings), "sandbox_cleanup", ["docker", "rm", "-f", container])
    verify_database(settings, manifest)
