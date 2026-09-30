"""P11 real-PostgreSQL approval tenancy, exact-payload uniqueness, and decisions."""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, select
from sqlalchemy.engine import URL

from marketing_ai.core.config import Settings
from marketing_ai.domain.advertising.entities import ApprovalRequest
from marketing_ai.domain.advertising.enums import ApprovalStatus
from marketing_ai.domain.advertising.policies import execution_payload_hash
from marketing_ai.domain.advertising.repositories import NewCampaignProposal
from marketing_ai.domain.advertising.services import decide_approval_request
from marketing_ai.infrastructure.database.models.approvals import ApprovalModel
from marketing_ai.infrastructure.database.repositories.approvals import ApprovalRepository
from marketing_ai.infrastructure.database.repositories.campaign_drafts import (
    CampaignDraftRepository,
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


async def test_approval_repository_is_tenant_scoped_and_exact_payload_idempotent(
    database: Database,
) -> None:
    seller_id, other_seller, actor_id, now = uuid4(), uuid4(), uuid4(), datetime.now(UTC)
    async with database.session() as session:
        proposal = await CampaignDraftRepository(session).create(
            NewCampaignProposal(
                draft_id=uuid4(),
                seller_id=seller_id,
                product_id=uuid4(),
                creative_id=uuid4(),
                ad_account_id="act_123",
                goal="SALES",
                budget_centimes=5000,
                instructions="safe",
                status="DRAFT",
                version=1,
                payload_digest="a" * 64,
                idempotency_key=None,
                created_at=now,
                updated_at=now,
            )
        )
        request = ApprovalRequest(
            approval_id=uuid4(),
            seller_id=seller_id,
            campaign_id=proposal.draft.draft_id,
            payload_hash=execution_payload_hash({"budget_centimes": 5000}),
            requested_at=now,
            expires_at=now + timedelta(minutes=1),
            requested_by=actor_id,
            proposal_version=1,
        )
        created = await ApprovalRepository(session).create(request)
        await session.commit()

    async with database.session() as session:
        repository = ApprovalRepository(session)
        assert await repository.get(seller_id=other_seller, approval_id=request.approval_id) is None
        duplicate = await repository.create(
            ApprovalRequest(
                approval_id=uuid4(),
                seller_id=seller_id,
                campaign_id=proposal.draft.draft_id,
                payload_hash=request.payload_hash,
                requested_at=now,
                expires_at=now + timedelta(minutes=1),
                requested_by=actor_id,
                proposal_version=1,
            )
        )
        assert created.created and not duplicate.created
        assert duplicate.approval.approval_id == request.approval_id
        current = await repository.get(seller_id=seller_id, approval_id=request.approval_id)
        assert current is not None
        decided = decide_approval_request(
            current, approver_id=actor_id, approved=True, decided_at=now + timedelta(seconds=1)
        )
        saved = await repository.save(decided)
        await session.commit()

    async with database.session() as session:
        stored = await ApprovalRepository(session).get(
            seller_id=seller_id, approval_id=request.approval_id
        )
    assert saved.status is ApprovalStatus.APPROVED
    assert stored is not None and stored.status is ApprovalStatus.APPROVED
    assert stored.decided_by == actor_id and stored.decided_at == now + timedelta(seconds=1)


async def test_concurrent_identical_approval_creates_one_logical_record(
    database: Database,
) -> None:
    seller_id, actor_id, now = uuid4(), uuid4(), datetime.now(UTC)
    async with database.session() as session:
        proposal = await CampaignDraftRepository(session).create(
            NewCampaignProposal(
                draft_id=uuid4(),
                seller_id=seller_id,
                product_id=uuid4(),
                creative_id=uuid4(),
                ad_account_id="act_123",
                goal="SALES",
                budget_centimes=5000,
                instructions="safe",
                status="DRAFT",
                version=1,
                payload_digest="b" * 64,
                idempotency_key=None,
                created_at=now,
                updated_at=now,
            )
        )
        await session.commit()

    payload_hash = execution_payload_hash({"budget_centimes": 5000})

    async def create_once() -> tuple[bool, object]:
        async with database.session() as session:
            result = await ApprovalRepository(session).create(
                ApprovalRequest(
                    approval_id=uuid4(),
                    seller_id=seller_id,
                    campaign_id=proposal.draft.draft_id,
                    payload_hash=payload_hash,
                    requested_at=now,
                    expires_at=now + timedelta(minutes=1),
                    requested_by=actor_id,
                    proposal_version=1,
                )
            )
            await session.commit()
            return result.created, result.approval.approval_id

    results = await asyncio.wait_for(asyncio.gather(create_once(), create_once()), timeout=10)
    assert sorted(created for created, _ in results) == [False, True]
    assert len({approval_id for _, approval_id in results}) == 1

    async with database.session() as session:
        count = await session.scalar(
            select(func.count())
            .select_from(ApprovalModel)
            .where(ApprovalModel.seller_id == seller_id)
        )
    assert count == 1
