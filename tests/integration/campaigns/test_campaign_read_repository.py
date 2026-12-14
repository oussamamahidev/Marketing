"""P14 real-PostgreSQL checks for seller campaign read-model pagination and isolation."""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.engine import URL

from marketing_ai.application.campaigns.list_campaigns import (
    CampaignBusinessStatus,
    CampaignFilters,
)
from marketing_ai.application.campaigns.pause import PauseCampaign
from marketing_ai.core.config import Settings
from marketing_ai.domain.advertising.enums import ExecutionStatus
from marketing_ai.domain.advertising.meta_gateway import MetaCampaignStatus
from marketing_ai.infrastructure.database.models.approvals import ApprovalModel
from marketing_ai.infrastructure.database.models.campaigns import CampaignDraftModel
from marketing_ai.infrastructure.database.models.executions import CampaignExecutionModel
from marketing_ai.infrastructure.database.repositories.audit import ControlRepository
from marketing_ai.infrastructure.database.repositories.campaign_drafts import (
    CampaignDraftRepository,
)
from marketing_ai.infrastructure.database.repositories.campaigns import CampaignReadModelRepository
from marketing_ai.infrastructure.database.repositories.executions import ExecutionRepository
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


async def _create_draft(
    database: Database,
    *,
    seller_id: UUID,
    product_id: UUID,
    created_at: datetime,
) -> CampaignDraftModel:
    model = CampaignDraftModel(
        draft_id=uuid4(),
        seller_id=seller_id,
        product_id=product_id,
        creative_id=uuid4(),
        ad_account_id="act_123",
        goal="SALES",
        budget_centimes=5000,
        instructions="",
        status="PUBLISHED",
        version=1,
        payload_digest="a" * 64,
        idempotency_key=None,
        created_at=created_at,
        updated_at=created_at,
    )
    async with database.session() as session:
        session.add(model)
        await session.commit()
    return model


async def _create_action_uncertain_execution(
    database: Database, *, draft: CampaignDraftModel, now: datetime
) -> None:
    approval = ApprovalModel(
        approval_id=uuid4(),
        seller_id=draft.seller_id,
        draft_id=draft.draft_id,
        requested_by=uuid4(),
        proposal_version=1,
        payload_hash="b" * 64,
        status="CONSUMED",
        requested_at=now - timedelta(minutes=1),
        expires_at=now + timedelta(minutes=30),
        decided_by=uuid4(),
        decided_at=now - timedelta(minutes=1),
    )
    execution = CampaignExecutionModel(
        execution_id=uuid4(),
        seller_id=draft.seller_id,
        draft_id=draft.draft_id,
        approval_id=approval.approval_id,
        requested_by=uuid4(),
        idempotency_key="publication-key",
        payload_hash="b" * 64,
        status="PUBLISHED",
        requested_at=now - timedelta(minutes=1),
        updated_at=now,
        external_campaign_id="campaign_123",
        external_status="ACTIVE",
        failure_code="PAUSE_UPSTREAM_TIMEOUT",
    )
    async with database.session() as session:
        session.add_all((approval, execution))
        await session.commit()


async def test_campaign_read_repository_pages_in_stable_order_and_hides_other_sellers(
    database: Database,
) -> None:
    seller_a, seller_b, product_a, product_b = uuid4(), uuid4(), uuid4(), uuid4()
    now = datetime.now(UTC)
    first = await _create_draft(database, seller_id=seller_a, product_id=product_a, created_at=now)
    second = await _create_draft(
        database,
        seller_id=seller_a,
        product_id=product_a,
        created_at=now + timedelta(seconds=1),
    )
    third = await _create_draft(
        database,
        seller_id=seller_a,
        product_id=product_b,
        created_at=now + timedelta(seconds=2),
    )
    foreign = await _create_draft(
        database,
        seller_id=seller_b,
        product_id=product_a,
        created_at=now + timedelta(seconds=3),
    )

    async with database.session() as session:
        repository = CampaignReadModelRepository(session)
        first_page = await repository.list(
            seller_id=seller_a, filters=CampaignFilters(), cursor=None, limit=2
        )
        second_page = await repository.list(
            seller_id=seller_a,
            filters=CampaignFilters(),
            cursor=first_page[-1].campaign_id,
            limit=2,
        )
        filtered = await repository.list(
            seller_id=seller_a,
            filters=CampaignFilters(status=CampaignBusinessStatus.PUBLISHED, product_id=product_a),
            cursor=None,
            limit=10,
        )
        foreign_lookup = await repository.get(seller_id=seller_b, campaign_id=first.draft_id)

    assert [item.campaign_id for item in first_page] == [first.draft_id, second.draft_id]
    assert [item.campaign_id for item in second_page] == [third.draft_id]
    assert [item.campaign_id for item in filtered] == [first.draft_id, second.draft_id]
    assert foreign_lookup is None
    assert foreign.draft_id not in {item.campaign_id for item in (*first_page, *second_page)}


async def test_action_uncertainty_is_filterable_without_entering_publication_recovery(
    database: Database,
) -> None:
    seller_id = uuid4()
    now = datetime.now(UTC)
    draft = await _create_draft(database, seller_id=seller_id, product_id=uuid4(), created_at=now)
    await _create_action_uncertain_execution(database, draft=draft, now=now + timedelta(seconds=1))

    async with database.session() as session:
        repository = CampaignReadModelRepository(session)
        uncertain = await repository.list(
            seller_id=seller_id,
            filters=CampaignFilters(status=CampaignBusinessStatus.RECONCILIATION_REQUIRED),
            cursor=None,
            limit=10,
        )
        published = await repository.list(
            seller_id=seller_id,
            filters=CampaignFilters(status=CampaignBusinessStatus.PUBLISHED),
            cursor=None,
            limit=10,
        )

    assert [item.campaign_id for item in uncertain] == [draft.draft_id]
    assert published == ()


@dataclass
class _Connection:
    credential_reference: str | None


class _Connections:
    async def get_connected_for_ad_account(
        self, *, seller_id: UUID, external_account_id: str, now: datetime
    ) -> _Connection | None:
        del seller_id, external_account_id, now
        return _Connection("opaque-reference")


class _Gateway:
    def __init__(self) -> None:
        self.pause_calls = 0

    async def pause_campaign(
        self,
        *,
        external_account_id: str,
        external_campaign_id: str,
        **_: object,
    ) -> MetaCampaignStatus:
        self.pause_calls += 1
        await asyncio.sleep(0)
        return MetaCampaignStatus(external_account_id, external_campaign_id, "PAUSED")

    async def resume_campaign(self, **_: object) -> MetaCampaignStatus:
        raise AssertionError("resume should not be called by pause")


async def _create_active_execution(
    database: Database, *, draft: CampaignDraftModel, now: datetime
) -> None:
    approval = ApprovalModel(
        approval_id=uuid4(),
        seller_id=draft.seller_id,
        draft_id=draft.draft_id,
        requested_by=uuid4(),
        proposal_version=1,
        payload_hash="c" * 64,
        status="CONSUMED",
        requested_at=now - timedelta(minutes=1),
        expires_at=now + timedelta(minutes=30),
        decided_by=uuid4(),
        decided_at=now - timedelta(minutes=1),
    )
    execution = CampaignExecutionModel(
        execution_id=uuid4(),
        seller_id=draft.seller_id,
        draft_id=draft.draft_id,
        approval_id=approval.approval_id,
        requested_by=uuid4(),
        idempotency_key="publication-key",
        payload_hash="c" * 64,
        status="PUBLISHED",
        requested_at=now - timedelta(minutes=1),
        updated_at=now,
        external_campaign_id="campaign_123",
        external_status="ACTIVE",
        failure_code=None,
    )
    async with database.session() as session:
        session.add_all((approval, execution))
        await session.commit()


async def test_concurrent_pause_requests_make_one_external_mutation(
    database: Database,
) -> None:
    now = datetime.now(UTC)
    seller_id = uuid4()
    draft = await _create_draft(database, seller_id=seller_id, product_id=uuid4(), created_at=now)
    await _create_active_execution(database, draft=draft, now=now)
    gateway = _Gateway()

    async def pause() -> bool:
        async with database.session() as session:
            result = await PauseCampaign(
                drafts=CampaignDraftRepository(session),
                executions=ExecutionRepository(session),
                connections=_Connections(),
                gateway=gateway,  # type: ignore[arg-type]
                writes=ControlRepository(session, database.readiness_timeout),
            ).execute(
                seller_id=seller_id,
                actor_id=uuid4(),
                campaign_id=draft.draft_id,
                idempotency_key="pause-key",
                now=datetime.now(UTC),
            )
            await session.commit()
            return result.changed

    changed = await asyncio.gather(pause(), pause())

    async with database.session() as session:
        execution = await ExecutionRepository(session).get_latest_for_campaign(
            seller_id=seller_id, campaign_id=draft.draft_id
        )

    assert sorted(changed) == [False, True]
    assert gateway.pause_calls == 1
    assert execution is not None
    assert execution.status is ExecutionStatus.PUBLISHED
    assert execution.external_status == "PAUSED"
