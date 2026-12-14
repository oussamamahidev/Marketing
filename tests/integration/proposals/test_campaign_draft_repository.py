"""P09 real-PostgreSQL tests for proposal tenancy, cursors, and idempotency."""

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
from httpx2 import ASGITransport, AsyncClient
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError

from marketing_ai.api.v1.campaign_proposals import get_draft_references
from marketing_ai.application.proposals.create_draft import (
    CreateDraft,
    CreateDraftCommand,
    CreateDraftResult,
    DraftProposalLimits,
)
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.repositories import NewCampaignProposal
from marketing_ai.infrastructure.database.repositories.campaign_drafts import (
    CampaignDraftRepository,
)
from marketing_ai.infrastructure.database.session import Database
from marketing_ai.main import create_app
from tests.api.test_authentication import signed_identity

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
    db = Database(database_settings)
    try:
        yield db
    finally:
        asyncio.run(db.close())


def proposal(
    seller_id: UUID,
    *,
    created_at: datetime,
    key: str | None = None,
    payload_digest: str = "a" * 64,
) -> NewCampaignProposal:
    return NewCampaignProposal(
        draft_id=uuid4(),
        seller_id=seller_id,
        product_id=uuid4(),
        creative_id=uuid4(),
        ad_account_id="act_123",
        goal="SALES",
        budget_centimes=5000,
        instructions="untrusted seller text <script>",
        status="DRAFT",
        version=1,
        payload_digest=payload_digest,
        idempotency_key=key,
        created_at=created_at,
        updated_at=created_at,
    )


def limits(settings: Settings) -> DraftProposalLimits:
    return DraftProposalLimits(
        minimum_daily_budget_centimes=settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
        maximum_daily_budget_centimes=settings.money_centimes("MAX_DAILY_BUDGET_MAD"),
        maximum_instruction_chars=settings.MAX_SELLER_INSTRUCTION_CHARS,
    )


class References:
    def __init__(self, barrier: asyncio.Barrier | None = None) -> None:
        self.calls = 0
        self._barrier = barrier

    async def validate(self, **kwargs: object) -> None:
        self.calls += 1
        if self._barrier is not None:
            await self._barrier.wait()


async def test_repository_is_tenant_scoped_and_cursor_is_deterministic(database: Database) -> None:
    seller_id, other_seller = uuid4(), uuid4()
    now = datetime.now(UTC)
    async with database.session() as session:
        repository = CampaignDraftRepository(session)
        first = (await repository.create(proposal(seller_id, created_at=now))).draft
        second = (
            await repository.create(proposal(seller_id, created_at=now + timedelta(microseconds=1)))
        ).draft
        await session.commit()

    async with database.session() as session:
        repository = CampaignDraftRepository(session)
        assert await repository.get(seller_id=other_seller, draft_id=first.draft_id) is None
        assert await repository.by_idempotency_key(seller_id=other_seller, key="unknown") is None
        assert await repository.list(seller_id=other_seller, after=None, limit=20) == ()
        assert tuple(
            item.draft_id
            for item in await repository.list(seller_id=seller_id, after=None, limit=1)
        ) == (first.draft_id,)
        assert tuple(
            item.draft_id
            for item in await repository.list(seller_id=seller_id, after=first.draft_id, limit=20)
        ) == (second.draft_id,)
        assert await repository.list(seller_id=other_seller, after=first.draft_id, limit=20) == ()


async def test_repository_unique_idempotency_constraint_allows_only_one_row(
    database: Database,
) -> None:
    seller_id, other_seller = uuid4(), uuid4()
    now = datetime.now(UTC)
    first_request = proposal(seller_id, created_at=now, key="same-key")
    async with database.session() as session:
        first = await CampaignDraftRepository(session).create(first_request)
        await session.commit()

    async with database.session() as session:
        duplicate = await CampaignDraftRepository(session).create(
            proposal(seller_id, created_at=now, key="same-key")
        )
        other_seller_result = await CampaignDraftRepository(session).create(
            proposal(other_seller, created_at=now, key="same-key")
        )
        await session.commit()

    assert not duplicate.created and duplicate.draft.draft_id == first.draft.draft_id
    assert (
        other_seller_result.created and other_seller_result.draft.draft_id != first.draft.draft_id
    )

    async with database.session() as session:
        with pytest.raises(IntegrityError):
            await CampaignDraftRepository(session).create(
                replace(proposal(seller_id, created_at=now), budget_centimes=0)
            )


async def test_create_draft_reuses_same_payload_and_rejects_conflicting_key(
    database: Database, settings: Settings
) -> None:
    seller_id, now = uuid4(), datetime.now(UTC)
    command = CreateDraftCommand(
        product_id=uuid4(),
        creative_id=uuid4(),
        ad_account_id="act_123",
        goal="SALES",
        budget_centimes=settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
        instructions="safe text",
        idempotency_key="same-key",
    )
    references = References()
    async with database.session() as session:
        service = CreateDraft(
            repository=CampaignDraftRepository(session),
            references=references,
            limits=limits(settings),
        )
        first = await service.execute(seller_id=seller_id, command=command, now=now)
        await session.commit()

    async with database.session() as session:
        service = CreateDraft(
            repository=CampaignDraftRepository(session),
            references=references,
            limits=limits(settings),
        )
        same = await service.execute(seller_id=seller_id, command=command, now=now)
        with pytest.raises(ApplicationError) as conflict:
            await service.execute(
                seller_id=seller_id,
                command=replace(command, goal="LEADS"),
                now=now,
            )
    assert first.created and not same.created and first.draft.draft_id == same.draft.draft_id
    assert conflict.value.code == ErrorCode.STATE_CONFLICT
    assert references.calls == 1


async def test_concurrent_same_idempotency_key_creates_one_logical_draft(
    database: Database, settings: Settings
) -> None:
    seller_id, now = uuid4(), datetime.now(UTC)
    command = CreateDraftCommand(
        product_id=uuid4(),
        creative_id=uuid4(),
        ad_account_id="act_123",
        goal="SALES",
        budget_centimes=settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
        instructions="safe text",
        idempotency_key="concurrent-key",
    )
    barrier = asyncio.Barrier(2)

    async def create_once() -> CreateDraftResult:
        async with database.session() as session:
            result = await CreateDraft(
                repository=CampaignDraftRepository(session),
                references=References(barrier),
                limits=limits(settings),
            ).execute(seller_id=seller_id, command=command, now=now)
            await session.commit()
            return result

    async with asyncio.timeout(10):
        first, second = await asyncio.gather(create_once(), create_once())
    assert first.draft.draft_id == second.draft.draft_id
    assert {first.created, second.created} == {False, True}


async def test_http_creation_commits_only_owned_draft(
    database: Database, database_settings: Settings
) -> None:
    seller_a, seller_b = uuid4(), uuid4()
    from tests.support.rate_limit import MemoryRateLimiter

    app = create_app(database_settings, rate_limiter=MemoryRateLimiter(database_settings))

    async def references_override() -> References:
        return References()

    app.dependency_overrides[get_draft_references] = references_override
    body = {
        "product_id": str(uuid4()),
        "creative_id": str(uuid4()),
        "ad_account_id": "act_123",
        "goal": "SALES",
        "budget_centimes": database_settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
        "instructions": "safe seller text",
    }
    manager = signed_identity(database_settings, roles=["ads_manager"], seller_id=str(seller_a))
    reader_a = signed_identity(database_settings, roles=["ads_viewer"], seller_id=str(seller_a))
    reader_b = signed_identity(database_settings, roles=["ads_viewer"], seller_id=str(seller_b))
    try:
        async with app.router.lifespan_context(app):
            async with AsyncClient(
                transport=ASGITransport(app), base_url="http://testserver"
            ) as client:
                created = await client.post(
                    "/api/v1/campaign-proposals",
                    json=body,
                    headers={"Authorization": f"Bearer {manager}", "Idempotency-Key": "http-key"},
                )
                assert created.status_code == 201
                draft_id = created.json()["draft_id"]
                repeated = await client.post(
                    "/api/v1/campaign-proposals",
                    json=body,
                    headers={"Authorization": f"Bearer {manager}", "Idempotency-Key": "http-key"},
                )
                assert repeated.status_code == 200
                assert repeated.json()["draft_id"] == draft_id
                assert (
                    await client.get(
                        f"/api/v1/campaign-proposals/{draft_id}",
                        headers={"Authorization": f"Bearer {reader_a}"},
                    )
                ).status_code == 200
                foreign = await client.get(
                    f"/api/v1/campaign-proposals/{draft_id}",
                    headers={"Authorization": f"Bearer {reader_b}"},
                )
                assert foreign.status_code == 404
                listed = await client.get(
                    "/api/v1/campaign-proposals",
                    headers={"Authorization": f"Bearer {reader_a}"},
                )
                assert [item["draft_id"] for item in listed.json()] == [draft_id]
    finally:
        app.dependency_overrides.clear()


async def test_ai_generation_metadata_and_usage_are_tenant_scoped(
    database: Database,
) -> None:
    seller_id, other_seller, now = uuid4(), uuid4(), datetime.now(UTC)
    ai_proposal = proposal(seller_id, created_at=now)
    ai_proposal = replace(
        ai_proposal,
        ai_proposal={"objective": "SALES", "currency": "MAD"},
        ai_prompt_version="p10-campaign-strategy-v1",
        ai_model_version="test-model",
        ai_input_tokens=100,
        ai_output_tokens=50,
        ai_estimated_cost_centimes=123,
        ai_generated_at=now,
    )
    manual_proposal = proposal(seller_id, created_at=now)
    foreign_proposal = replace(ai_proposal, draft_id=uuid4(), seller_id=other_seller)
    async with database.session() as session:
        repository = CampaignDraftRepository(session)
        created = await repository.create(ai_proposal)
        await repository.create(manual_proposal)
        await repository.create(foreign_proposal)
        await session.commit()

    async with database.session() as session:
        repository = CampaignDraftRepository(session)
        stored = await repository.get(seller_id=seller_id, draft_id=created.draft.draft_id)
        assert stored is not None
        assert stored.ai_proposal == ai_proposal.ai_proposal
        assert stored.ai_prompt_version == ai_proposal.ai_prompt_version
        assert stored.ai_model_version == ai_proposal.ai_model_version
        assert stored.ai_input_tokens == ai_proposal.ai_input_tokens
        assert stored.ai_output_tokens == ai_proposal.ai_output_tokens
        assert stored.ai_estimated_cost_centimes == ai_proposal.ai_estimated_cost_centimes
        assert await repository.ai_usage_for_day(seller_id=seller_id, now=now) == (1, 123)
        assert await repository.ai_usage_for_day(seller_id=other_seller, now=now) == (1, 123)
