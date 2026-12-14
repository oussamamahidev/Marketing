"""P12 real-PostgreSQL execution and seller idempotency persistence checks."""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.engine import URL

from marketing_ai.core.config import Settings
from marketing_ai.domain.advertising.entities import (
    ApprovalRequest,
    CampaignExecution,
    IdempotencyRecord,
)
from marketing_ai.domain.advertising.enums import ApprovalStatus, ExecutionStatus
from marketing_ai.domain.advertising.policies import execution_payload_hash
from marketing_ai.domain.advertising.repositories import NewCampaignProposal
from marketing_ai.infrastructure.database.repositories.approvals import ApprovalRepository
from marketing_ai.infrastructure.database.repositories.campaign_drafts import (
    CampaignDraftRepository,
)
from marketing_ai.infrastructure.database.repositories.executions import ExecutionRepository
from marketing_ai.infrastructure.database.repositories.idempotency import IdempotencyRepository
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


async def test_execution_idempotency_is_tenant_scoped_and_persists_partial_state(
    database: Database,
) -> None:
    seller_id, other_seller, actor_id, now = uuid4(), uuid4(), uuid4(), datetime.now(UTC)
    payload_hash = execution_payload_hash({"draft": "exact"})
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
                status="APPROVED",
                version=3,
                payload_digest="c" * 64,
                idempotency_key=None,
                created_at=now,
                updated_at=now,
            )
        )
        pending = ApprovalRequest(
            approval_id=uuid4(),
            seller_id=seller_id,
            campaign_id=draft.draft.draft_id,
            payload_hash=payload_hash,
            requested_at=now,
            expires_at=now + timedelta(minutes=30),
            requested_by=actor_id,
            proposal_version=1,
        )
        approval = pending._decide(approver_id=actor_id, approved=True, decided_at=now)
        await ApprovalRepository(session).create(approval)
        execution = await ExecutionRepository(session).create(
            CampaignExecution(
                execution_id=uuid4(),
                seller_id=seller_id,
                campaign_id=draft.draft.draft_id,
                approval_id=approval.approval_id,
                idempotency_key="publish-key",
                payload_hash=payload_hash,
                requested_by=actor_id,
                requested_at=now,
                updated_at=now,
            )
        )
        record = IdempotencyRecord(
            seller_id=seller_id,
            key="publish-key",
            payload_hash=payload_hash,
            execution_id=execution.execution_id,
            created_at=now,
            expires_at=now + timedelta(hours=72),
        )
        created = await IdempotencyRepository(session).create(record)
        duplicate = await IdempotencyRepository(session).create(record)
        await session.commit()

    async with database.session() as session:
        executions = ExecutionRepository(session)
        idempotency = IdempotencyRepository(session)
        assert (
            await executions.get(seller_id=other_seller, execution_id=execution.execution_id)
            is None
        )
        assert await idempotency.get(seller_id=other_seller, key="publish-key") is None
        assert created.execution_id == duplicate.execution_id == execution.execution_id
        persisted = await executions.get(seller_id=seller_id, execution_id=execution.execution_id)
        assert persisted is not None and persisted.status is ExecutionStatus.PENDING
        partial = await executions.save(
            replace(
                persisted,
                status=ExecutionStatus.RECONCILIATION_REQUIRED,
                updated_at=now + timedelta(seconds=1),
                external_campaign_id="campaign_1",
                external_status="PARTIAL",
                failure_code="PARTIAL_EXTERNAL_SUCCESS",
            )
        )
        await session.commit()

    async with database.session() as session:
        stored = await ExecutionRepository(session).get(
            seller_id=seller_id, execution_id=execution.execution_id
        )
        stored_approval = await ApprovalRepository(session).get(
            seller_id=seller_id, approval_id=approval.approval_id
        )
    assert partial.status is ExecutionStatus.RECONCILIATION_REQUIRED
    assert stored is not None and stored.external_campaign_id == "campaign_1"
    assert stored.failure_code == "PARTIAL_EXTERNAL_SUCCESS"
    assert stored_approval is not None and stored_approval.status is ApprovalStatus.APPROVED


async def test_concurrent_idempotency_record_creation_returns_one_execution(
    database: Database,
) -> None:
    seller_id, actor_id, now = uuid4(), uuid4(), datetime.now(UTC)
    payload_hash = execution_payload_hash({"draft": "concurrent"})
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
                status="APPROVED",
                version=3,
                payload_digest="d" * 64,
                idempotency_key=None,
                created_at=now,
                updated_at=now,
            )
        )
        pending = ApprovalRequest(
            approval_id=uuid4(),
            seller_id=seller_id,
            campaign_id=draft.draft.draft_id,
            payload_hash=payload_hash,
            requested_at=now,
            expires_at=now + timedelta(minutes=30),
            requested_by=actor_id,
            proposal_version=1,
        )
        approval = pending._decide(approver_id=actor_id, approved=True, decided_at=now)
        await ApprovalRepository(session).create(approval)
        execution = await ExecutionRepository(session).create(
            CampaignExecution(
                execution_id=uuid4(),
                seller_id=seller_id,
                campaign_id=draft.draft.draft_id,
                approval_id=approval.approval_id,
                idempotency_key="concurrent-key",
                payload_hash=payload_hash,
                requested_by=actor_id,
                requested_at=now,
                updated_at=now,
            )
        )
        await session.commit()

    record = IdempotencyRecord(
        seller_id=seller_id,
        key="concurrent-key",
        payload_hash=payload_hash,
        execution_id=execution.execution_id,
        created_at=now,
        expires_at=now + timedelta(hours=72),
    )

    async def create_once() -> IdempotencyRecord:
        async with database.session() as session:
            result = await IdempotencyRepository(session).create(record)
            await session.commit()
            return result

    first, second = await asyncio.wait_for(asyncio.gather(create_once(), create_once()), timeout=10)
    assert first.execution_id == second.execution_id == execution.execution_id
    async with database.session() as session:
        stored = await IdempotencyRepository(session).get(seller_id=seller_id, key="concurrent-key")
    assert stored is not None and stored.execution_id == execution.execution_id


async def test_actual_publication_commits_consumed_decision_and_replays_after_session_restart(
    database: Database,
    database_settings: Settings,
) -> None:
    """Real SQL phases; only authorized commerce/Meta responses are test doubles."""
    from typing import cast

    from sqlalchemy.ext.asyncio import AsyncSession

    from marketing_ai.application.campaigns.publish import PublishCampaign
    from marketing_ai.application.proposals.request_approval import ProposalApprovalPolicy
    from tests.support.controls import AllowedWrites
    from tests.unit.campaigns.test_publish_preconditions import (
        Connections,
        Context,
        Gateway,
        References,
        approved_fixture,
        config,
    )

    item, approved = approved_fixture(database_settings)
    now = datetime.now(UTC)
    gateway = Gateway()
    context = Context(stock=database_settings.MIN_STOCK_UNITS_TO_ADVERTISE)
    async with database.session() as session:
        await CampaignDraftRepository(session).create(
            NewCampaignProposal(
                **vars(item),
                payload_digest="e" * 64,
                idempotency_key=None,
                created_at=now,
                updated_at=now,
            )
        )
        await ApprovalRepository(session).create(approved)
        await session.commit()

    def publisher(session: AsyncSession) -> PublishCampaign:
        drafts = CampaignDraftRepository(session)
        return PublishCampaign(
            drafts=drafts,
            approvals=ApprovalRepository(session),
            executions=ExecutionRepository(session),
            idempotency=IdempotencyRepository(session),
            connections=cast(Any, Connections()),
            policy=ProposalApprovalPolicy(
                proposals=drafts,
                references=References(),
                context_loader=context,
                config=config(database_settings),
            ),
            gateway=cast(Any, gateway),
            idempotency_ttl_hours=database_settings.IDEMPOTENCY_KEY_TTL_HOURS,
            writes=AllowedWrites(),
        )

    async with database.session() as session:
        prepared = await publisher(session).prepare(
            seller_id=item.seller_id,
            actor_id=uuid4(),
            draft_id=item.draft_id,
            idempotency_key="sql-publish-audit",
            now=now,
        )
        await session.commit()
    execution_id = prepared.execution.execution_id
    async with database.session() as session:
        claim = await publisher(session).claim(
            seller_id=item.seller_id, execution_id=execution_id, now=now
        )
        assert claim.claimed
        await session.commit()
    async with database.session() as session:
        result = await publisher(session).dispatch(
            seller_id=item.seller_id, execution_id=execution_id, now=now
        )
        assert result.status is ExecutionStatus.PUBLISHED and result.external_status == "PAUSED"
        await session.commit()
    async with database.session() as session:
        consumed = await ApprovalRepository(session).get(
            seller_id=item.seller_id, approval_id=approved.approval_id
        )
        assert consumed is not None and consumed.status is ApprovalStatus.CONSUMED
        assert (
            consumed.decided_by == approved.decided_by
            and consumed.decided_at == approved.decided_at
        )
        replay = await publisher(session).prepare(
            seller_id=item.seller_id,
            actor_id=uuid4(),
            draft_id=item.draft_id,
            idempotency_key="sql-publish-audit",
            now=now,
        )
        assert not replay.created and replay.execution.execution_id == execution_id
        assert replay.execution.status is ExecutionStatus.PUBLISHED
    assert len(gateway.calls) == 1
