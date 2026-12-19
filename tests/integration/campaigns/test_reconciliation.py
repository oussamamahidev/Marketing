"""P13 real-PostgreSQL stale scanning and row-lock recovery checks."""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.engine import URL

from marketing_ai.core.config import Settings
from marketing_ai.domain.advertising.entities import ApprovalRequest, CampaignExecution
from marketing_ai.domain.advertising.enums import ExecutionStatus
from marketing_ai.domain.advertising.policies import execution_payload_hash
from marketing_ai.domain.advertising.repositories import NewCampaignProposal
from marketing_ai.infrastructure.database.repositories.approvals import ApprovalRepository
from marketing_ai.infrastructure.database.repositories.campaign_drafts import (
    CampaignDraftRepository,
)
from marketing_ai.infrastructure.database.repositories.executions import ExecutionRepository
from marketing_ai.infrastructure.database.repositories.reconciliation import (
    ReconciliationRepository,
)
from marketing_ai.infrastructure.database.session import Database

pytestmark = [pytest.mark.database, pytest.mark.anyio]
ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def database_settings(settings_values: dict[str, Any], postgres_url: URL) -> Settings:
    return Settings(
        _env_file=None,
        **(settings_values | {"DATABASE_URL": postgres_url.render_as_string(hide_password=False)}),
    )


@pytest.fixture
def database(
    database_settings: Settings,
    settings_values: dict[str, Any],
    postgres_url: URL,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[Database]:
    values = settings_values | {"DATABASE_URL": postgres_url.render_as_string(hide_password=False)}
    for key, value in values.items():
        monkeypatch.setenv(key, str(value))
    monkeypatch.chdir(tmp_path)
    ini = tmp_path / "alembic.ini"
    ini.write_text(f"[alembic]\nscript_location = {ROOT / 'migrations'}\npath_separator = os\n")
    command.upgrade(Config(str(ini)), "head")
    database = Database(database_settings)
    try:
        yield database
    finally:
        asyncio.run(database.close())


async def create_execution(
    database: Database,
    *,
    seller_id: UUID,
    status: ExecutionStatus,
    updated_at: datetime,
) -> CampaignExecution:
    requested_at = updated_at - timedelta(minutes=1)
    async with database.session() as session:
        draft = await CampaignDraftRepository(session).create(
            NewCampaignProposal(
                draft_id=uuid4(),
                seller_id=seller_id,
                product_id=uuid4(),
                creative_id=uuid4(),
                ad_account_id="act_123",
                goal="SALES",
                budget_centimes=5000,
                instructions="",
                status="RECONCILIATION_REQUIRED",
                version=5,
                payload_digest="e" * 64,
                idempotency_key=None,
                created_at=requested_at,
                updated_at=updated_at,
            )
        )
        approval = ApprovalRequest(
            approval_id=uuid4(),
            seller_id=seller_id,
            campaign_id=draft.draft.draft_id,
            payload_hash=execution_payload_hash({"draft": str(draft.draft.draft_id)}),
            requested_at=requested_at,
            expires_at=updated_at + timedelta(minutes=30),
            requested_by=uuid4(),
            proposal_version=1,
        )._decide(approver_id=uuid4(), approved=True, decided_at=requested_at)
        await ApprovalRepository(session).create(approval)
        execution = await ExecutionRepository(session).create(
            CampaignExecution(
                execution_id=uuid4(),
                seller_id=seller_id,
                campaign_id=draft.draft.draft_id,
                approval_id=approval.approval_id,
                idempotency_key=f"reconciliation-{uuid4()}",
                payload_hash=approval.payload_hash,
                requested_by=uuid4(),
                requested_at=requested_at,
                status=status,
                updated_at=updated_at,
            )
        )
        await session.commit()
    return execution


async def test_scanner_selects_only_stale_recoverable_states_in_bounded_order(
    database: Database, database_settings: Settings
) -> None:
    now = datetime.now(UTC)
    threshold = database_settings.EXECUTING_STATE_STALE_AFTER_MINUTES
    seller_id = uuid4()
    oldest = await create_execution(
        database,
        seller_id=seller_id,
        status=ExecutionStatus.RECONCILIATION_REQUIRED,
        updated_at=now - timedelta(minutes=threshold + 1),
    )
    at_boundary = await create_execution(
        database,
        seller_id=seller_id,
        status=ExecutionStatus.EXECUTING,
        updated_at=now - timedelta(minutes=threshold),
    )
    fresh = await create_execution(
        database,
        seller_id=seller_id,
        status=ExecutionStatus.RECONCILIATION_REQUIRED,
        updated_at=now - timedelta(minutes=threshold) + timedelta(microseconds=1),
    )
    terminal = await create_execution(
        database,
        seller_id=seller_id,
        status=ExecutionStatus.PUBLISHED,
        updated_at=now - timedelta(minutes=threshold + 2),
    )

    async with database.session() as session:
        scanner = ReconciliationRepository(session)
        first_page = await scanner.list_stale(now=now, stale_after_minutes=threshold, limit=1)
        all_candidates = await scanner.list_stale(now=now, stale_after_minutes=threshold, limit=10)

    assert [item.execution_id for item in first_page] == [oldest.execution_id]
    assert {item.execution_id for item in all_candidates} == {
        oldest.execution_id,
        at_boundary.execution_id,
    }
    assert fresh.execution_id not in {item.execution_id for item in all_candidates}
    assert terminal.execution_id not in {item.execution_id for item in all_candidates}


async def test_row_lock_serializes_two_recovery_workers_for_one_execution(
    database: Database,
) -> None:
    execution = await create_execution(
        database,
        seller_id=uuid4(),
        status=ExecutionStatus.RECONCILIATION_REQUIRED,
        updated_at=datetime.now(UTC) - timedelta(minutes=20),
    )
    second_started = asyncio.Event()

    async def second_worker() -> CampaignExecution | None:
        async with database.session() as session:
            second_started.set()
            locked = await ExecutionRepository(session).get(
                seller_id=execution.seller_id,
                execution_id=execution.execution_id,
                lock_for_update=True,
            )
            await session.commit()
            return locked

    async with database.session() as first_session:
        first_repository = ExecutionRepository(first_session)
        locked = await first_repository.get(
            seller_id=execution.seller_id,
            execution_id=execution.execution_id,
            lock_for_update=True,
        )
        assert locked is not None
        task = asyncio.create_task(second_worker())
        await second_started.wait()
        await asyncio.sleep(0.05)
        assert not task.done()
        await first_repository.save(
            replace(locked, status=ExecutionStatus.PUBLISHED, updated_at=datetime.now(UTC))
        )
        await first_session.commit()

    observed = await asyncio.wait_for(task, timeout=5)
    assert observed is not None and observed.status is ExecutionStatus.PUBLISHED


async def test_scheduled_scan_flags_only_stale_claims_once(
    database: Database, database_settings: Settings
) -> None:
    from marketing_ai.workers.stale_publications import flag_stale

    now = datetime.now(UTC)
    cutoff = now - timedelta(minutes=database_settings.EXECUTING_STATE_STALE_AFTER_MINUTES)
    seller = uuid4()
    for updated in (cutoff, cutoff + timedelta(microseconds=1)):
        row = await create_execution(
            database, seller_id=seller, status=ExecutionStatus.EXECUTING, updated_at=updated
        )
        async with database.session() as session:
            await CampaignDraftRepository(session).set_publication_status(
                seller_id=seller,
                draft_id=row.campaign_id,
                expected_version=5,
                status="EXECUTING",
                now=updated,
            )
            await session.commit()
        if updated == cutoff:
            stale = row
    async with database.session() as first, database.session() as second:
        assert await flag_stale(first, database_settings, now) == 1
        assert await flag_stale(second, database_settings, now) == 0
        await first.commit()
        assert await flag_stale(second, database_settings, now) == 0
        draft = await CampaignDraftRepository(second).get(
            seller_id=seller, draft_id=stale.campaign_id
        )
        saved = await ExecutionRepository(second).get(
            seller_id=seller, execution_id=stale.execution_id
        )
        assert draft and draft.status == "RECONCILIATION_REQUIRED" and draft.version == 7
        assert saved and saved.status is ExecutionStatus.RECONCILIATION_REQUIRED
