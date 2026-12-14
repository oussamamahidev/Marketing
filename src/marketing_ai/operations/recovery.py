"""Encrypted backup verification in an owned, network-disabled PostgreSQL sandbox.

Owns backup evidence and isolated verification, never incident cutover or Meta writes.
Depends on typed configuration, PostgreSQL and the existing tenant repository.
Used by scripts/create_backup.py and scripts/verify_restore.py; tested by tests/dr.
"""

from __future__ import annotations

import asyncio
import hashlib
import importlib
import json
import os
import re
import secrets
import signal
import subprocess
import tarfile
import tempfile
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from types import FrameType
from typing import Annotated, Any, Literal
from uuid import UUID, uuid4

import psycopg
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from prometheus_client import Counter, Histogram
from psycopg.conninfo import conninfo_to_dict
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import text
from sqlalchemy.engine import URL, make_url

from marketing_ai.core.config import Settings
from marketing_ai.infrastructure.database.base import Base
from marketing_ai.infrastructure.database.migrations import single_head
from marketing_ai.infrastructure.database.repositories.campaign_drafts import (
    CampaignDraftRepository,
)
from marketing_ai.infrastructure.database.session import Database

OPERATIONS = Counter(
    "marketing_ai_recovery_operations_total", "Recovery outcomes", ["operation", "outcome"]
)
DURATION = Histogram(
    "marketing_ai_recovery_duration_seconds",
    "Recovery operation duration",
    ["operation", "outcome"],
)


RECOVERY_CODES = frozenset(
    {
        "APPLICATION_SMOKE_FAILED",
        "BACKUP_AUTHENTICATION_FAILED",
        "BACKUP_CAPTURE_FAILED",
        "BACKUP_CHECKSUM_MISMATCH",
        "CRITICAL_STATE_MISSING",
        "DEPENDENCY_COMMAND_FAILED",
        "DEPENDENCY_TIMEOUT",
        "EXISTING_PROCESS_WATCHDOG",
        "INVALID_BACKUP_BUNDLE",
        "INVALID_BACKUP_CONNECTION",
        "INVALID_KEY_FINGERPRINT",
        "LOCAL_DOCKER_REQUIRED",
        "INVALID_RECOVERY_TIME",
        "ORM_SCHEMA_MISMATCH",
        "OUTPUT_ALREADY_EXISTS",
        "PINNED_POSTGRES_IMAGE_REQUIRED",
        "PRIVATE_INPUT_REQUIRED",
        "READ_ONLY_SMOKE_REQUIRED",
        "RECOVERY_CANCELLED",
        "RECOVERY_VERIFICATION_FAILED",
        "RESTORE_COMMAND_TIMEOUT_REQUIRED",
        "RPO_EXCEEDED",
        "RTO_EXCEEDED",
        "SCHEMA_INTEGRITY_FAILED",
        "SCHEMA_REVISION_MISMATCH",
        "SMOKE_RECORD_NOT_FOUND",
        "SNAPSHOT_UNAVAILABLE",
        "TABLE_COUNT_MISMATCH",
        "TENANT_SMOKE_FAILED",
    }
)


class RecoveryFailure(RuntimeError):
    """Finite safe code; raw command output and database errors never escape."""

    def __init__(self, code: str) -> None:
        if code not in RECOVERY_CODES:
            raise ValueError("Unknown recovery error code")
        super().__init__(code)


class SmokeRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    seller_id: UUID
    draft_id: UUID
    budget_centimes: int = Field(gt=0)
    version: int = Field(gt=0)
    status: str
    payload_digest: str = Field(pattern=r"^[a-f0-9]{64}$")


class BackupManifest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    format: Literal["maroc-affiliate-pg-custom-v1"]
    recovery_point: datetime
    schema_head: str
    dump_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    schema_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    table_counts: dict[str, Annotated[int, Field(strict=True, ge=0)]]
    smoke: SmokeRecord

    @field_validator("recovery_point")
    @classmethod
    def aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("UTC-aware recovery point required")
        return value.astimezone(UTC)

    @field_validator("table_counts")
    @classmethod
    def counts(cls, value: dict[str, int]) -> dict[str, int]:
        if not value or any(
            not re.fullmatch(r"[a-z_]+", name) or n < 0 for name, n in value.items()
        ):
            raise ValueError("Invalid table counts")
        return value


@contextmanager
def recovery_deadline(seconds: float) -> Iterator[None]:
    """Linux watchdog also covers Python and synchronous SQL; cleanup is separate."""
    if seconds <= 0:
        raise RecoveryFailure("RTO_EXCEEDED")
    if signal.getitimer(signal.ITIMER_REAL)[0]:
        raise RecoveryFailure("EXISTING_PROCESS_WATCHDOG")
    previous = signal.getsignal(signal.SIGALRM)

    def expired(signum: int, frame: FrameType | None) -> None:
        raise RecoveryFailure("RTO_EXCEEDED")

    signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


@contextmanager
def interruptible_recovery() -> Iterator[None]:
    """SIGTERM/SIGINT follow normal cleanup instead of killing mid-restore."""
    signals = (signal.SIGTERM, signal.SIGINT)
    previous = {sig: signal.getsignal(sig) for sig in signals}

    def cancelled(signum: int, frame: FrameType | None) -> None:
        raise RecoveryFailure("RECOVERY_CANCELLED")

    for sig in signals:
        signal.signal(sig, cancelled)
    try:
        yield
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


def private_path(path: Path, *, directory: bool = False) -> Path:
    if path.is_symlink() or (not path.is_dir() if directory else not path.is_file()):
        raise RecoveryFailure("PRIVATE_INPUT_REQUIRED")
    if path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o077:
        raise RecoveryFailure("PRIVATE_INPUT_REQUIRED")
    return path.resolve()


def fingerprint(value: str) -> str:
    if not re.fullmatch(r"(?:[A-F0-9]{40}|[A-F0-9]{64})", value):
        raise RecoveryFailure("INVALID_KEY_FINGERPRINT")
    return value


def file_hash(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def table_counts(connection: psycopg.Connection[Any]) -> dict[str, int]:
    from psycopg import sql

    names = connection.execute(
        "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename"
    ).fetchall()
    counts: dict[str, int] = {}
    for (name,) in names:
        row = connection.execute(
            sql.SQL("SELECT count(*) FROM public.{}").format(sql.Identifier(name))
        ).fetchone()
        if row is None:
            raise RecoveryFailure("TABLE_COUNT_MISMATCH")
        counts[name] = int(row[0])
    return counts


def canonical_constraint(definition: str) -> str:
    """pg_dump round-trip moves literal VARCHAR-array casts to each TEXT element.

    Normalize only that proven equivalent representation; preserve every literal,
    operator, bound and all other SQL. Never strip casts/whitespace generically.
    """
    pattern = r"\(ARRAY\[((?:'(?:[^']|'')*'::character varying(?:, )?)+)\]\)::text\[\]"

    def expand(match: re.Match[str]) -> str:
        items = re.findall(r"'(?:[^']|'')*'::character varying", match.group(1))
        return "ARRAY[" + ", ".join("(" + item + ")::text" for item in items) + "]"

    return re.sub(pattern, expand, definition)


def schema_hash(connection: psycopg.Connection[Any]) -> str:
    # Include columns/defaults, constraints, indexes, trigger modes/bodies and functions.
    queries = (
        "SELECT c.relname,a.attname,format_type(a.atttypid,a.atttypmod),a.attnotnull,a.attidentity,a.attgenerated,pg_get_expr(d.adbin,d.adrelid) FROM pg_attribute a JOIN pg_class c ON c.oid=a.attrelid JOIN pg_namespace n ON n.oid=c.relnamespace LEFT JOIN pg_attrdef d ON d.adrelid=c.oid AND d.adnum=a.attnum WHERE n.nspname='public' AND c.relkind IN ('r','p') AND a.attnum>0 AND NOT a.attisdropped ORDER BY c.relname,a.attnum",
        "SELECT c.relname,k.conname,k.contype,pg_get_constraintdef(k.oid),k.convalidated FROM pg_constraint k JOIN pg_class c ON c.oid=k.conrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' ORDER BY c.relname,k.conname",
        "SELECT tablename,indexname,indexdef FROM pg_indexes WHERE schemaname='public' ORDER BY tablename,indexname",
        "SELECT c.relname,t.tgname,t.tgenabled,pg_get_triggerdef(t.oid) FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND NOT t.tgisinternal ORDER BY c.relname,t.tgname",
        "SELECT p.proname,pg_get_function_identity_arguments(p.oid),pg_get_functiondef(p.oid) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='public' ORDER BY p.proname,pg_get_function_identity_arguments(p.oid)",
    )
    rows = [connection.execute(query).fetchall() for query in queries]
    rows[1] = [
        (table, name, kind, canonical_constraint(definition), validated)
        for table, name, kind, definition, validated in rows[1]
    ]
    return hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()


class Commands:
    def __init__(
        self, settings: Settings, *, deadline: float | None = None, request_id: UUID | None = None
    ) -> None:
        if settings.RESTORE_COMMAND_TIMEOUT_SECONDS is None:
            raise RecoveryFailure("RESTORE_COMMAND_TIMEOUT_REQUIRED")
        self.timeout = settings.RESTORE_COMMAND_TIMEOUT_SECONDS
        self.deadline = deadline
        self.request_id = str(request_id or uuid4())

    @contextmanager
    def observe(self, stage: str) -> Iterator[None]:
        started = time.monotonic()
        outcome = "failure"
        try:
            yield
            outcome = "success"
        finally:
            elapsed = time.monotonic() - started
            OPERATIONS.labels(stage, outcome).inc()
            DURATION.labels(stage, outcome).observe(elapsed)
            print(
                json.dumps(
                    {
                        "event": "recovery_operation",
                        "operation": stage,
                        "outcome": outcome,
                        "duration_seconds": elapsed,
                        "request_id": self.request_id,
                        "correlation_id": self.request_id,
                    }
                )
            )

    def run(
        self,
        stage: str,
        argv: list[str],
        *,
        output: Any = subprocess.PIPE,
        input: bytes | None = None,
        env: dict[str, str] | None = None,
    ) -> bytes:
        started = time.monotonic()
        outcome = "failure"
        try:
            timeout = float(self.timeout)
            if self.deadline is not None:
                timeout = min(timeout, self.deadline - started)
            if timeout <= 0:
                raise RecoveryFailure("RTO_EXCEEDED")
            # Never forward GitHub/LLM/service secrets to helper subprocesses.
            child_env = {
                k: v
                for k, v in os.environ.items()
                if k
                in {
                    "PATH",
                    "HOME",
                    "LANG",
                    "LC_ALL",
                    "DOCKER_HOST",
                    "DOCKER_CONTEXT",
                    "DOCKER_CONFIG",
                    "XDG_RUNTIME_DIR",
                }
            }
            result = subprocess.run(
                argv,
                input=input,
                stdout=output,
                stderr=subprocess.PIPE,
                env=child_env | (env or {}),
                timeout=timeout,
            )
            if result.returncode:
                raise RecoveryFailure("DEPENDENCY_COMMAND_FAILED")
            outcome = "success"
            return result.stdout or b""
        except subprocess.TimeoutExpired:
            raise RecoveryFailure("DEPENDENCY_TIMEOUT") from None
        finally:
            elapsed = time.monotonic() - started
            OPERATIONS.labels(stage, outcome).inc()
            DURATION.labels(stage, outcome).observe(elapsed)
            print(
                json.dumps(
                    {
                        "event": "recovery_operation",
                        "operation": stage,
                        "outcome": outcome,
                        "duration_seconds": elapsed,
                        "request_id": self.request_id,
                        "correlation_id": self.request_id,
                    }
                )
            )


def check_objectives(
    settings: Settings, *, incident_at: datetime, recovery_point: datetime, elapsed_seconds: float
) -> float:
    if incident_at.tzinfo is None or recovery_point.tzinfo is None:
        raise RecoveryFailure("INVALID_RECOVERY_TIME")
    loss = (incident_at - recovery_point).total_seconds()
    if loss < 0 or loss > settings.RPO_MINUTES * 60:
        raise RecoveryFailure("RPO_EXCEEDED")
    if elapsed_seconds < 0 or elapsed_seconds > settings.RTO_MINUTES * 60:
        raise RecoveryFailure("RTO_EXCEEDED")
    return loss


def require_schema_head(manifest: BackupManifest, migrations: Path) -> None:
    config = Config()
    config.set_main_option("script_location", str(migrations))
    if manifest.schema_head != single_head(config):
        raise RecoveryFailure("SCHEMA_REVISION_MISMATCH")


def decrypt_bundle(
    commands: Commands, *, backup: Path, keyring: Path, trusted_signer: str, work: Path
) -> BackupManifest:
    private_path(backup)
    private_path(keyring, directory=True)
    fingerprint(trusted_signer)
    bundle = work / "bundle.tar"
    status = commands.run(
        "decrypt",
        [
            "gpg",
            "--homedir",
            str(keyring),
            "--batch",
            "--no-auto-key-retrieve",
            "--pinentry-mode",
            "error",
            "--status-fd",
            "1",
            "--output",
            str(bundle),
            "--decrypt",
            str(backup),
        ],
    )
    signatures = re.findall(rb"\[GNUPG:\] VALIDSIG ([A-F0-9]+) .*", status)
    # GPG may return zero and VALIDSIG even when a credential is expired/revoked.
    status_codes = {
        line.split()[1]
        for line in status.splitlines()
        if line.startswith(b"[GNUPG:] ") and len(line.split()) >= 2
    }
    rejected = {
        b"BADSIG",
        b"ERRSIG",
        b"EXPSIG",
        b"EXPKEYSIG",
        b"REVKEYSIG",
        b"KEYREVOKED",
        b"KEYEXPIRED",
        b"SIGEXPIRED",
        b"DECRYPTION_FAILED",
        b"BADMDC",
        b"NODATA",
    }
    # Require integrity-protected encryption AND one current reviewed signature.
    if (
        status_codes & rejected
        or b"[GNUPG:] DECRYPTION_OKAY" not in status
        or b"[GNUPG:] DECRYPTION_INFO 0 " in status
        or signatures != [trusted_signer.encode()]
    ):
        raise RecoveryFailure("BACKUP_AUTHENTICATION_FAILED")
    with tarfile.open(bundle, "r:") as archive:
        members = archive.getmembers()
        if (
            len(members) != 2
            or {m.name for m in members} != {"manifest.json", "database.dump"}
            or any(not m.isfile() for m in members)
        ):
            raise RecoveryFailure("INVALID_BACKUP_BUNDLE")
        # No archive-controlled paths, symlinks or extraction attributes.
        for member in members:
            source = archive.extractfile(member)
            if source is None:
                raise RecoveryFailure("INVALID_BACKUP_BUNDLE")
            with source, (work / member.name).open("wb") as target:
                import shutil

                shutil.copyfileobj(source, target)
    manifest = BackupManifest.model_validate_json((work / "manifest.json").read_bytes())
    if file_hash(work / "database.dump") != manifest.dump_sha256:
        raise RecoveryFailure("BACKUP_CHECKSUM_MISMATCH")
    return manifest


def capture_backup(
    settings: Settings,
    *,
    output: Path,
    keyring: Path,
    signing_key: str,
    recipient: str,
    seller_id: UUID,
    draft_id: UUID,
    pg_dump: list[str] | None = None,
    request_id: UUID | None = None,
) -> None:
    """Read-only exported snapshot keeps dump, counts and smoke evidence consistent.

    pg_dump command injection is a trusted test seam; public CLI always uses pg_dump.
    Capture is not verified-backup acceptance until verify_restore succeeds.
    """
    commands = Commands(settings, request_id=request_id)
    private_path(keyring, directory=True)
    fingerprint(signing_key)
    fingerprint(recipient)
    private_path(output.parent, directory=True)
    if output.exists() or output.is_symlink():
        raise RecoveryFailure("OUTPUT_ALREADY_EXISTS")
    url = make_url(settings.DATABASE_URL.get_secret_value())
    conninfo = url.set(drivername="postgresql").render_as_string(hide_password=False)
    with tempfile.TemporaryDirectory(prefix="p23-capture-", dir=output.parent) as tmp:
        work = Path(tmp)
        dump = work / "database.dump"
        parameters = {
            key: str(value)
            for key, value in conninfo_to_dict(conninfo).items()
            if value is not None
        }
        if any("\n" in value or "\r" in value for value in parameters.values()):
            raise RecoveryFailure("INVALID_BACKUP_CONNECTION")
        service_file = work / "pg_service.conf"
        service_file.write_text(
            "[p23_backup]\n" + "".join(f"{key}={value}\n" for key, value in parameters.items())
        )
        service_file.chmod(0o600)
        # Preserve libpq TLS/query settings; never silently drop verify-full/cert paths.
        with psycopg.connect(
            conninfo, connect_timeout=settings.DATABASE_CONNECT_TIMEOUT_SECONDS
        ) as connection:
            connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            connection.execute(
                "SELECT set_config('statement_timeout', %s, true)", (str(commands.timeout * 1000),)
            )
            snapshot_row = connection.execute(
                "SELECT pg_export_snapshot(), transaction_timestamp()"
            ).fetchone()
            if snapshot_row is None:
                raise RecoveryFailure("SNAPSHOT_UNAVAILABLE")
            snapshot, point = snapshot_row
            counts = table_counts(connection)
            schema = schema_hash(connection)
            row = connection.execute(
                "SELECT budget_centimes,version,status,payload_digest FROM campaign_drafts WHERE seller_id=%s AND draft_id=%s",
                (seller_id, draft_id),
            ).fetchone()
            if row is None:
                raise RecoveryFailure("SMOKE_RECORD_NOT_FOUND")
            head = connection.execute("SELECT version_num FROM alembic_version").fetchall()
            if len(head) != 1:
                raise RecoveryFailure("SCHEMA_REVISION_MISMATCH")
            # Export time is a conservative point for the snapshot (never dump completion).
            with dump.open("wb") as stream:
                commands.run(
                    "dump",
                    (pg_dump or ["pg_dump"])
                    + ["--format=custom", "--no-owner", "--no-acl", "--snapshot", snapshot],
                    output=stream,
                    env={
                        "PGSERVICEFILE": str(service_file),
                        "PGSERVICE": "p23_backup",
                        # Explicit secret environment only for the trusted Docker test seam.
                        "PGPASSWORD": str(url.password),
                    },
                )
            manifest = BackupManifest(
                format="maroc-affiliate-pg-custom-v1",
                recovery_point=point,
                schema_head=head[0][0],
                dump_sha256=file_hash(dump),
                schema_sha256=schema,
                table_counts=counts,
                smoke=SmokeRecord(
                    seller_id=seller_id,
                    draft_id=draft_id,
                    budget_centimes=row[0],
                    version=row[1],
                    status=row[2],
                    payload_digest=row[3],
                ),
            )
        (work / "manifest.json").write_text(manifest.model_dump_json())
        bundle = work / "bundle.tar"
        with tarfile.open(bundle, "w") as archive:
            for name in ("manifest.json", "database.dump"):
                archive.add(work / name, arcname=name)
        # Publish exclusively after successful encryption. Competing captures cannot
        # overwrite/delete another run's completed artifact, even after a race.
        encrypted = work / "artifact.gpg"
        commands.run(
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
                signing_key + "!",  # Pin the reviewed key; do not auto-select a subkey.
                "--recipient",
                recipient,
                "--output",
                str(encrypted),
                "--sign",
                "--encrypt",
                str(bundle),
            ],
        )
        encrypted.chmod(0o600)
        try:
            os.link(encrypted, output)
        except FileExistsError:
            raise RecoveryFailure("OUTPUT_ALREADY_EXISTS") from None


async def application_smoke(settings: Settings, manifest: BackupManifest) -> None:
    database = Database(settings)
    try:
        async with asyncio.timeout(settings.DATABASE_READINESS_TIMEOUT_SECONDS):
            async with database.session() as session, session.begin():
                await session.execute(text("SET TRANSACTION READ ONLY"))
                if not await session.scalar(
                    text("SELECT current_setting('transaction_read_only') = 'on'")
                ):
                    raise RecoveryFailure("READ_ONLY_SMOKE_REQUIRED")
                record = await CampaignDraftRepository(session).get(
                    seller_id=manifest.smoke.seller_id, draft_id=manifest.smoke.draft_id
                )
                if record is None or (
                    record.budget_centimes,
                    record.version,
                    record.status,
                    record.payload_digest,
                ) != (
                    manifest.smoke.budget_centimes,
                    manifest.smoke.version,
                    manifest.smoke.status,
                    manifest.smoke.payload_digest,
                ):
                    raise RecoveryFailure("APPLICATION_SMOKE_FAILED")
                other = uuid4()
                while other == manifest.smoke.seller_id:
                    other = uuid4()
                if (
                    await CampaignDraftRepository(session).get(
                        seller_id=other, draft_id=manifest.smoke.draft_id
                    )
                    is not None
                ):
                    raise RecoveryFailure("TENANT_SMOKE_FAILED")
    finally:
        await database.close()


def verify_database(settings: Settings, manifest: BackupManifest) -> None:
    url = make_url(settings.DATABASE_URL.get_secret_value())
    with psycopg.connect(
        url.set(drivername="postgresql").render_as_string(hide_password=False),
        connect_timeout=settings.DATABASE_CONNECT_TIMEOUT_SECONDS,
    ) as connection:
        connection.execute("SET TRANSACTION READ ONLY")
        connection.execute(
            "SELECT set_config('statement_timeout', %s, true)",
            (str(settings.DATABASE_READINESS_TIMEOUT_SECONDS * 1000),),
        )
        if connection.execute("SELECT version_num FROM alembic_version").fetchall() != [
            (manifest.schema_head,)
        ]:
            raise RecoveryFailure("SCHEMA_REVISION_MISMATCH")
        if table_counts(connection) != manifest.table_counts:
            raise RecoveryFailure("TABLE_COUNT_MISMATCH")
        if (
            manifest.table_counts.get("campaign_drafts", 0) <= 0
            or manifest.table_counts.get("audit_events", 0) <= 0
            or manifest.table_counts.get("write_controls") != 1
        ):
            raise RecoveryFailure("CRITICAL_STATE_MISSING")
        if schema_hash(connection) != manifest.schema_sha256:
            raise RecoveryFailure("SCHEMA_INTEGRITY_FAILED")
    for name in (
        "analytics",
        "approvals",
        "assistant",
        "audit",
        "campaigns",
        "executions",
        "idempotency",
        "meta",
        "notifications",
        "performance",
        "recommendations",
    ):
        importlib.import_module("marketing_ai.infrastructure.database.models." + name)

    async def metadata_check() -> None:
        database = Database(settings)
        try:
            async with asyncio.timeout(settings.DATABASE_READINESS_TIMEOUT_SECONDS):
                async with database.engine.connect() as connection:
                    diffs = await connection.run_sync(
                        lambda c: compare_metadata(
                            MigrationContext.configure(c, opts={"compare_type": True}),
                            Base.metadata,
                        )
                    )
                    if diffs:
                        raise RecoveryFailure("ORM_SCHEMA_MISMATCH")
        finally:
            await database.close()

    asyncio.run(metadata_check())
    asyncio.run(application_smoke(settings, manifest))


def require_local_docker(commands: Commands) -> None:
    """Shared Unix socket and plaintext restore copy require a local daemon."""
    context = os.environ.get("DOCKER_CONTEXT")
    host = os.environ.get("DOCKER_HOST") if not context else None
    if host is None:
        argv = ["docker", "context", "inspect"]
        if context:
            argv.append(context)
        argv += ["--format", "{{json .Endpoints.docker.Host}}"]
        host = json.loads(commands.run("sandbox_environment", argv))
    if not isinstance(host, str) or not host.startswith("unix:///"):
        raise RecoveryFailure("LOCAL_DOCKER_REQUIRED")


def verify_restore(
    settings: Settings,
    *,
    backup: Path,
    keyring: Path,
    trusted_signer: str,
    postgres_image: str,
    incident_at: datetime,
    migrations: Path,
    request_id: UUID | None = None,
) -> dict[str, object]:
    """Accepts NO existing target URL. Configured live DB is never contacted."""
    started = time.monotonic()
    if incident_at.tzinfo is None:
        raise RecoveryFailure("INVALID_RECOVERY_TIME")
    pre_elapsed = (datetime.now(UTC) - incident_at).total_seconds()
    if pre_elapsed < 0 or pre_elapsed > settings.RTO_MINUTES * 60:
        raise RecoveryFailure("RTO_EXCEEDED")
    if not re.fullmatch(r"postgres@sha256:[a-f0-9]{64}", postgres_image):
        raise RecoveryFailure("PINNED_POSTGRES_IMAGE_REQUIRED")
    commands = Commands(
        settings, deadline=started + settings.RTO_MINUTES * 60 - pre_elapsed, request_id=request_id
    )
    container = "p23-restore-" + uuid4().hex
    owned = False
    manifest: BackupManifest | None = None
    with tempfile.TemporaryDirectory(prefix="p23-restore-") as tmp:
        work = Path(tmp)
        try:
            with recovery_deadline(
                settings.RTO_MINUTES * 60 - pre_elapsed - (time.monotonic() - started)
            ):
                require_local_docker(commands)
                with commands.observe("authenticate_backup"):
                    manifest = decrypt_bundle(
                        commands,
                        backup=backup,
                        keyring=keyring,
                        trusted_signer=trusted_signer,
                        work=work,
                    )
                require_schema_head(manifest, migrations)
                check_objectives(
                    settings,
                    incident_at=incident_at,
                    recovery_point=manifest.recovery_point,
                    elapsed_seconds=pre_elapsed + time.monotonic() - started,
                )
                socket = work / "socket"
                socket.mkdir(mode=0o777)
                socket.chmod(
                    0o777
                )  # Private 0700 parent; PostgreSQL container UID needs this mount.
                password = secrets.token_urlsafe()
                envfile = work / "postgres.env"
                envfile.write_text(
                    "POSTGRES_USER=p23_owner\nPOSTGRES_PASSWORD="
                    + password
                    + "\nPOSTGRES_DB=p23_restored\nPGHOST=/dr-socket\n"
                )
                envfile.chmod(0o600)
                # --network none prevents dump functions/foreign servers contacting providers.
                # Only this UUID container and tmpfs are removed; no named volumes or ports.
                owned = True  # A timed-out docker run may still have created this name.
                commands.run(
                    "sandbox_start",
                    [
                        "docker",
                        "run",
                        "--pull=never",
                        "--name",
                        container,
                        "--network",
                        "none",
                        "--label",
                        "marketing-ai.recovery=" + commands.request_id,
                        "--env-file",
                        str(envfile),
                        "--tmpfs",
                        "/var/lib/postgresql/data:rw",
                        "--mount",
                        "type=bind,src=" + str(socket) + ",dst=/dr-socket",
                        "-d",
                        postgres_image,
                        "postgres",
                        "-c",
                        "unix_socket_directories=/var/run/postgresql,/dr-socket",
                        "-c",
                        "listen_addresses=",
                    ],
                )
                # pg_isready exit 1/2 is expected during initialization, bounded by watchdog.
                commands.run(
                    "sandbox_ready",
                    [
                        "docker",
                        "exec",
                        container,
                        "sh",
                        "-c",
                        'until [ "$(cat /proc/1/comm)" = postgres ] && pg_isready -h /dr-socket -U p23_owner -d p23_restored >/dev/null 2>&1; do sleep "$1"; done',
                        "dr-ready",
                        str(settings.DATABASE_CONNECT_TIMEOUT_SECONDS),
                    ],
                )
                commands.run(
                    "sandbox_copy",
                    [
                        "docker",
                        "cp",
                        str(work / "database.dump"),
                        container + ":/tmp/database.dump",
                    ],
                )
                commands.run(
                    "restore",
                    [
                        "docker",
                        "exec",
                        container,
                        "pg_restore",
                        "-h",
                        "/dr-socket",
                        "-U",
                        "p23_owner",
                        "-d",
                        "p23_restored",
                        "--no-owner",
                        "--no-acl",
                        "--exit-on-error",
                        "--single-transaction",
                        "/tmp/database.dump",
                    ],
                )
                sandbox_url = URL.create(
                    "postgresql+psycopg",
                    username="p23_owner",
                    password=password,
                    host="localhost",
                    database="p23_restored",
                    query={"host": str(socket)},
                )
                conninfo = sandbox_url.set(drivername="postgresql").render_as_string(
                    hide_password=False
                )
                with psycopg.connect(
                    conninfo,
                    connect_timeout=settings.DATABASE_CONNECT_TIMEOUT_SECONDS,
                    autocommit=True,
                ) as connection:
                    connection.execute(
                        "CREATE ROLE p23_reader LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE"
                    )
                    connection.execute("GRANT CONNECT ON DATABASE p23_restored TO p23_reader")
                    connection.execute("GRANT USAGE ON SCHEMA public TO p23_reader")
                    connection.execute("GRANT SELECT ON ALL TABLES IN SCHEMA public TO p23_reader")
                    connection.execute("ALTER ROLE p23_reader SET default_transaction_read_only=on")
                readonly_url = sandbox_url.set(username="p23_reader")
                from pydantic import SecretStr

                readonly = settings.model_copy(
                    update={
                        "DATABASE_URL": SecretStr(
                            readonly_url.render_as_string(hide_password=False)
                        )
                    }
                )
                with commands.observe("verify_database"):
                    verify_database(readonly, manifest)
        finally:
            if owned:
                # Cleanup gets its own configured watchdog even after RTO exhaustion.
                cleanup = Commands(settings, request_id=UUID(commands.request_id))
                cleanup.run("sandbox_cleanup", ["docker", "rm", "-f", container])
    elapsed = pre_elapsed + time.monotonic() - started
    assert manifest is not None
    rpo = check_objectives(
        settings,
        incident_at=incident_at,
        recovery_point=manifest.recovery_point,
        elapsed_seconds=elapsed,
    )
    return {
        "status": "PASS",
        "scope": "isolated_logical_restore_verification",
        "request_id": commands.request_id,
        "correlation_id": commands.request_id,
        "rpo_seconds": rpo,
        "verification_elapsed_seconds": elapsed,
        "rpo_limit_seconds": settings.RPO_MINUTES * 60,
        "rto_limit_seconds": settings.RTO_MINUTES * 60,
        "table_counts": manifest.table_counts,
        "checks": [
            "encrypted_signed_bundle",
            "snapshot_checksum",
            "migration_head",
            "schema_constraints_indexes_triggers",
            "exact_snapshot_counts",
            "readonly_tenant_repository",
            "owned_sandbox_cleanup",
        ],
        "production_acceptance": "NOT_PROVEN: managed PITR, incident reconciliation, key recovery and full service cutover require DR01 evidence",
    }
