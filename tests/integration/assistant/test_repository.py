"""Real PostgreSQL assistant tenancy, constraints, quotas, replay and P10 dispatch."""

import asyncio
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from sqlalchemy import func, select
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError

from marketing_ai.api.v1 import assistant as assistant_api
from marketing_ai.api.v1.assistant import ComposedAssistantActions, assistant_limits
from marketing_ai.application.assistant.contracts import AssistantLimits, AssistantUnitOfWork
from marketing_ai.application.assistant.router import (
    AssistantCommand,
    AssistantIntent,
    AssistantIntentRouter,
)
from marketing_ai.application.assistant.send_message import SendMessage
from marketing_ai.application.proposals.create_draft import DraftReferenceValidator
from marketing_ai.application.proposals.generate_ai_proposal import GenerateAiProposalCommand
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.enums import CampaignObjective
from marketing_ai.domain.identity.permissions import Role
from marketing_ai.domain.identity.principal import Principal
from marketing_ai.infrastructure.database.models.assistant import AssistantMessageModel as Message
from marketing_ai.infrastructure.database.models.assistant import (
    AssistantOperationModel as Operation,
)
from marketing_ai.infrastructure.database.models.assistant import AssistantThreadModel as Thread
from marketing_ai.infrastructure.database.models.campaigns import CampaignDraftModel
from marketing_ai.infrastructure.database.repositories.assistant import AssistantRepository
from marketing_ai.infrastructure.database.session import Database
from marketing_ai.workers.assistant_retention import purge_expired
from tests.ai_evals.test_campaign_proposal_eval import Loader, Provider
from tests.support.assistant import Actions

pytestmark = [pytest.mark.database, pytest.mark.anyio]
ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def assistant_database(
    settings_values: dict[str, Any],
    postgres_url: URL,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[tuple[Database, Settings]]:
    values = settings_values | {"DATABASE_URL": postgres_url.render_as_string(hide_password=False)}
    for key, value in values.items():
        monkeypatch.setenv(key, str(value))
    monkeypatch.chdir(tmp_path)
    ini = tmp_path / "alembic.ini"
    ini.write_text(f"[alembic]\nscript_location = {ROOT / 'migrations'}\npath_separator = os\n")
    config = Config(str(ini))
    command.upgrade(config, "head")
    command.check(config)
    settings = Settings(_env_file=None, **values)
    database = Database(settings)
    yield database, settings
    asyncio.run(database.close())


async def create(database: Database, seller: UUID, now: datetime, limits: AssistantLimits) -> UUID:
    async with database.session() as session:
        thread = await AssistantRepository(session).create_thread(
            seller_id=seller, now=now, limits=limits
        )
        await session.commit()
        return thread.thread_id


async def reserve(
    database: Database,
    seller: UUID,
    thread: UUID,
    now: datetime,
    limits: AssistantLimits,
    key: str,
    *,
    intent: str = "explain_campaign",
) -> UUID:
    async with database.session() as session:
        operation, created = await AssistantRepository(session).reserve(
            seller_id=seller,
            thread_id=thread,
            actor_id=uuid4(),
            key=key,
            digest=key,
            intent=intent,
            text=key,
            input_units=len(key),
            now=now,
            limits=limits,
        )
        await session.commit()
        assert created
        return operation.operation_id


async def test_sql_same_key_concurrency_dispatches_once_and_replay_survives_new_process(
    assistant_database: tuple[Database, Settings],
) -> None:
    database, settings = assistant_database
    limits, now = assistant_limits(settings), datetime.now(UTC)
    principal = Principal(uuid4(), uuid4(), frozenset({Role.ADS_MANAGER}), frozenset())
    identifier = await create(database, principal.seller_id, now, limits)
    actions = Actions(principal.seller_id, uuid4())
    actions.gate = asyncio.Event()

    @asynccontextmanager
    async def store() -> AsyncIterator[AssistantUnitOfWork]:
        async with database.session() as session:
            yield AssistantUnitOfWork(AssistantRepository(session), session)

    one = SendMessage(store, AssistantIntentRouter(actions), limits)
    two = SendMessage(store, AssistantIntentRouter(actions), limits)
    command = AssistantCommand(
        AssistantIntent.EXPLAIN_CAMPAIGN, "owned explanation", campaign_id=actions.campaign_id
    )
    results = await asyncio.gather(
        *(
            sender.prepare(
                principal=principal,
                thread_id=identifier,
                command=command,
                key="concurrent",
                now=now,
            )
            for sender in (one, two)
        )
    )
    assert len({row.operation_id for row, _ in results}) == 1
    assert sum(task is not None for _, task in results) == 1
    await actions.started.wait()
    assert actions.calls == ["explain_campaign"]
    actions.gate.set()
    await one.close()
    await two.close()
    repeated, task = await SendMessage(store, AssistantIntentRouter(actions), limits).prepare(
        principal=principal, thread_id=identifier, command=command, key="concurrent", now=now
    )
    assert task is None and repeated.status == "COMPLETED"
    async with database.session() as session:
        assert await session.scalar(select(func.count()).select_from(Operation)) == 1
        assert await session.scalar(select(func.count()).select_from(Message)) == 2
        with pytest.raises(ApplicationError) as error:
            await AssistantRepository(session).get_operation(
                seller_id=uuid4(), thread_id=identifier, operation_id=repeated.operation_id, now=now
            )
        assert error.value.code is ErrorCode.RESOURCE_NOT_FOUND


async def test_composite_tenant_and_state_constraints_cannot_be_bypassed(
    assistant_database: tuple[Database, Settings],
) -> None:
    database, settings = assistant_database
    limits, now, seller = assistant_limits(settings), datetime.now(UTC), uuid4()
    identifier = await create(database, seller, now, limits)
    async with database.session() as session:
        session.add(
            Operation(
                operation_id=uuid4(),
                seller_id=uuid4(),
                thread_id=identifier,
                actor_id=uuid4(),
                idempotency_key="foreign",
                request_digest="digest",
                intent="explain_campaign",
                status="RUNNING",
                requested_at=now,
                input_units=1,
                cost_centimes=0,
            )
        )
        with pytest.raises(IntegrityError):
            await session.commit()
        await session.rollback()
        session.add(
            Operation(
                operation_id=uuid4(),
                seller_id=seller,
                thread_id=identifier,
                actor_id=uuid4(),
                idempotency_key="bad-state",
                request_digest="digest",
                intent="publish",
                status="COMPLETED",
                requested_at=now,
                input_units=1,
                cost_centimes=0,
            )
        )
        with pytest.raises(IntegrityError):
            await session.commit()


async def test_per_minute_admission_and_daily_count_exact_boundaries(
    assistant_database: tuple[Database, Settings],
) -> None:
    database, settings = assistant_database
    limits, now, seller = (
        assistant_limits(settings),
        datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0),
        uuid4(),
    )
    identifier = await create(database, seller, now, limits)
    for index in range(settings.RATE_LIMIT_AI_ENDPOINTS_PER_MINUTE):
        await reserve(database, seller, identifier, now, limits, f"minute-{index}")
    with pytest.raises(ApplicationError) as error:
        await reserve(database, seller, identifier, now, limits, "minute-over")
    assert error.value.code is ErrorCode.RATE_LIMITED
    for index in range(
        settings.RATE_LIMIT_AI_ENDPOINTS_PER_MINUTE, settings.MAX_AI_PROPOSALS_PER_SELLER_PER_DAY
    ):
        await reserve(
            database, seller, identifier, now + timedelta(minutes=index), limits, f"day-{index}"
        )
    with pytest.raises(ApplicationError) as error:
        await reserve(database, seller, identifier, now + timedelta(hours=1), limits, "day-over")
    assert error.value.code is ErrorCode.RATE_LIMITED
    # Identical retry remains readable when the new-message quota is exhausted.
    async with database.session() as session:
        _, created = await AssistantRepository(session).reserve(
            seller_id=seller,
            thread_id=identifier,
            actor_id=uuid4(),
            key="minute-0",
            digest="minute-0",
            intent="explain_campaign",
            text="ignored replay",
            input_units=1,
            now=now + timedelta(hours=1),
            limits=limits,
        )
        assert not created
    await reserve(database, seller, identifier, now + timedelta(days=1), limits, "next-day")


async def test_budget_reservation_releases_known_cost_but_failure_keeps_allowance(
    assistant_database: tuple[Database, Settings],
) -> None:
    database, settings = assistant_database
    limits, now, seller = assistant_limits(settings), datetime.now(UTC), uuid4()
    identifier = await create(database, seller, now, limits)
    first = await reserve(
        database, seller, identifier, now, limits, "cost-1", intent="start_proposal"
    )
    with pytest.raises(ApplicationError) as error:
        await reserve(
            database, seller, identifier, now, limits, "cost-concurrent", intent="start_proposal"
        )
    assert error.value.code is ErrorCode.AI_BUDGET_EXCEEDED
    async with database.session() as session:
        await AssistantRepository(session).finish(
            seller_id=seller,
            operation_id=first,
            result={"display": "draft", "event": "proposal_ready"},
            failure_code=None,
            cost_centimes=1,
            now=now,
            limits=limits,
        )
        await session.commit()
    second = await reserve(
        database, seller, identifier, now, limits, "cost-2", intent="start_proposal"
    )
    async with database.session() as session:
        row = await AssistantRepository(session).get_operation(
            seller_id=seller, thread_id=identifier, operation_id=second, now=now
        )
        assert row.cost_allowance_centimes == limits.cost_centimes_per_day - 1
        await AssistantRepository(session).finish(
            seller_id=seller,
            operation_id=second,
            result=None,
            failure_code=ErrorCode.UPSTREAM_TIMEOUT.value,
            cost_centimes=row.cost_allowance_centimes,
            now=now,
            limits=limits,
        )
        await session.commit()
    with pytest.raises(ApplicationError) as error:
        await reserve(
            database, seller, identifier, now, limits, "cost-after-failure", intent="start_proposal"
        )
    assert error.value.code is ErrorCode.AI_BUDGET_EXCEEDED
    # Non-model reads stay available behind the separate request ceilings.
    await reserve(database, seller, identifier, now, limits, "read-after-failure")


async def test_history_prunes_text_but_retains_receipts_and_expiry_cascades(
    assistant_database: tuple[Database, Settings],
) -> None:
    database, settings = assistant_database
    limits, now, seller = assistant_limits(settings), datetime.now(UTC), uuid4()
    start = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=2)
    identifier = await create(database, seller, start, limits)
    first_id = None
    for day in range(3):
        for index in range(settings.MAX_AI_PROPOSALS_PER_SELLER_PER_DAY):
            moment, key = start + timedelta(days=day, minutes=index), f"old-text-{day}-{index}"
            operation_id = await reserve(database, seller, identifier, moment, limits, key)
            first_id = first_id or operation_id
            async with database.session() as session:
                await AssistantRepository(session).finish(
                    seller_id=seller,
                    operation_id=operation_id,
                    result={"display": "advisory"},
                    failure_code=None,
                    cost_centimes=0,
                    now=moment + timedelta(seconds=1),
                    limits=limits,
                )
                await session.commit()
    async with database.session() as session:
        assert (
            await session.scalar(select(func.count()).select_from(Message))
            == settings.MAX_PAGE_SIZE
        )
        assert (
            await session.scalar(select(func.count()).select_from(Operation))
            == settings.MAX_AI_PROPOSALS_PER_SELLER_PER_DAY * 3
        )
        first_text = await session.scalar(
            select(Message.text).where(Message.operation_id == first_id, Message.role == "user")
        )
        assert first_text is None
        view = await AssistantRepository(session).get_thread(
            seller_id=seller, thread_id=identifier, now=now, limit=settings.MAX_PAGE_SIZE
        )
        assert len(view.messages) == settings.MAX_PAGE_SIZE
        expiry = start + timedelta(hours=settings.IDEMPOTENCY_KEY_TTL_HOURS)
        with pytest.raises(ApplicationError) as error:
            await AssistantRepository(session).get_thread(
                seller_id=seller, thread_id=identifier, now=expiry, limit=settings.MAX_PAGE_SIZE
            )
        assert error.value.code is ErrorCode.RESOURCE_NOT_FOUND
    assert await purge_expired(settings, expiry) == 1
    async with database.session() as session:
        assert await session.scalar(select(func.count()).select_from(Thread)) == 0
        assert await session.scalar(select(func.count()).select_from(Operation)) == 0
        assert await session.scalar(select(func.count()).select_from(Message)) == 0


async def test_assistant_composes_real_p10_graph_and_commits_unpublished_draft(
    assistant_database: tuple[Database, Settings], app: FastAPI, monkeypatch: pytest.MonkeyPatch
) -> None:
    database, settings = assistant_database
    provider = Provider()
    app.state.llm_provider = provider
    app.state.ai_context_loader = Loader(settings=settings, case={"name": "eligible"})
    seller, now = uuid4(), datetime.now(UTC)
    principal = Principal(uuid4(), seller, frozenset({Role.ADS_MANAGER}), frozenset())
    limits = assistant_limits(settings)
    identifier = await create(database, seller, now, limits)
    proposal = GenerateAiProposalCommand(
        uuid4(),
        uuid4(),
        "act_owned",
        CampaignObjective.SALES,
        settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
        ("MA",),
        "",
    )

    class References:
        async def validate(
            self, *, seller_id: UUID, product_id: UUID, creative_id: UUID, ad_account_id: str
        ) -> None:
            assert (seller_id, product_id, creative_id, ad_account_id) == (
                seller,
                proposal.product_id,
                proposal.creative_id,
                proposal.ad_account_id,
            )

    async def references(*args: object) -> AsyncIterator[DraftReferenceValidator]:
        yield References()

    monkeypatch.setattr(assistant_api, "get_draft_references", references)

    @asynccontextmanager
    async def store() -> AsyncIterator[AssistantUnitOfWork]:
        async with database.session() as session:
            yield AssistantUnitOfWork(AssistantRepository(session), session)

    sender = SendMessage(
        store, AssistantIntentRouter(ComposedAssistantActions(app, database, settings)), limits
    )
    command_value = AssistantCommand(
        AssistantIntent.START_PROPOSAL, "Make a campaign proposal for review", proposal=proposal
    )
    operation, task = await sender.prepare(
        principal=principal,
        thread_id=identifier,
        command=command_value,
        key="actual-graph",
        now=now,
    )
    assert task is not None
    completed = await task
    assert completed.status == "COMPLETED" and completed.result is not None
    assert completed.result["executable"] is False and completed.result["approval_required"] is True
    assert len(provider.requests) == 1
    async with database.session() as session:
        draft = await session.scalar(select(CampaignDraftModel))
        assert draft is not None and draft.status == "DRAFT"
        assert draft.idempotency_key == f"assistant:{operation.operation_id}"
        receipt = await session.get(Operation, operation.operation_id)
        assert receipt is not None and receipt.cost_centimes == draft.ai_estimated_cost_centimes
    _, duplicate = await sender.prepare(
        principal=principal,
        thread_id=identifier,
        command=command_value,
        key="actual-graph",
        now=now,
    )
    assert duplicate is None and len(provider.requests) == 1
    await sender.close()


async def test_bounded_retention_batch_and_near_expiry_admission(
    assistant_database: tuple[Database, Settings],
) -> None:
    database, settings = assistant_database
    limits, now, seller = assistant_limits(settings), datetime.now(UTC), uuid4()
    old = now - timedelta(hours=settings.IDEMPOTENCY_KEY_TTL_HOURS) - timedelta(days=1)
    async with database.session() as session:
        session.add_all(
            Thread(
                thread_id=uuid4(),
                seller_id=uuid4(),
                created_at=old,
                expires_at=old + timedelta(hours=limits.retention_hours),
            )
            for _ in range(settings.MAX_PAGE_SIZE + 1)
        )
        await session.commit()
    assert await purge_expired(settings, now) == settings.MAX_PAGE_SIZE
    assert await purge_expired(settings, now) == 1
    identifier = await create(database, seller, now, limits)
    boundary = (
        now + timedelta(hours=limits.retention_hours) - timedelta(seconds=limits.stream_seconds)
    )
    with pytest.raises(ApplicationError) as error:
        await reserve(database, seller, identifier, boundary, limits, "too-close-to-expiry")
    assert error.value.code is ErrorCode.STATE_CONFLICT


async def test_thread_creation_is_bounded_per_seller_day(
    assistant_database: tuple[Database, Settings],
) -> None:
    database, settings = assistant_database
    limits, now, seller = assistant_limits(settings), datetime.now(UTC), uuid4()
    for _ in range(settings.MAX_AI_PROPOSALS_PER_SELLER_PER_DAY):
        await create(database, seller, now, limits)
    with pytest.raises(ApplicationError) as error:
        await create(database, seller, now, limits)
    assert error.value.code is ErrorCode.RATE_LIMITED
    await create(database, uuid4(), now, limits)
    await create(database, seller, now + timedelta(days=1), limits)


async def test_default_http_composition_uses_real_sql_and_read_capabilities(
    assistant_database: tuple[Database, Settings],
) -> None:
    from httpx2 import ASGITransport, AsyncClient

    from marketing_ai.main import create_app
    from tests.api.test_assistant_sse import parse
    from tests.api.test_authentication import signed_identity
    from tests.integration.workers.test_campaign_sync import seed
    from tests.support.rate_limit import MemoryRateLimiter

    database, settings = assistant_database
    now = datetime.now(UTC)
    target = await seed(database, now)
    app = create_app(settings, rate_limiter=MemoryRateLimiter(settings))
    token = signed_identity(settings, seller_id=str(target.seller_id), roles=["ads_manager"])
    headers = {"Authorization": f"Bearer {token}"}
    async with app.router.lifespan_context(app):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            response = await client.post("/api/v1/assistant/threads", headers=headers)
            assert response.status_code == 201
            route = f"/api/v1/assistant/threads/{response.json()['thread_id']}"
            for intent in ("explain_campaign", "inspect_metrics", "list_recommendations"):
                body: dict[str, object] = {
                    "intent": intent,
                    "text": "Show owned evidence",
                    "campaign_id": str(target.campaign_id),
                }
                if intent == "inspect_metrics":
                    body.update(
                        date_start=(now.date() - timedelta(days=1)).isoformat(),
                        date_end=now.date().isoformat(),
                    )
                stream = await client.post(
                    route + "/messages", json=body, headers=headers | {"Idempotency-Key": intent}
                )
                output = parse(stream.text)
                assert output[-1]["data"]["status"] == "COMPLETED"
                assert output[1]["data"]["executable"] is False
                if intent == "explain_campaign":
                    assert output[1]["data"]["data"]["status"] == "PAUSED"
                if intent == "list_recommendations":
                    assert output[1]["data"]["data"]["items"] == []
            body = {
                "intent": "start_proposal",
                "text": "Prepare a proposal",
                "proposal": {
                    "product_id": str(uuid4()),
                    "creative_id": str(uuid4()),
                    "ad_account_id": "act_owned",
                    "objective": "SALES",
                    "daily_budget_centimes": settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
                },
            }
            unavailable = await client.post(
                route + "/messages",
                json=body,
                headers=headers | {"Idempotency-Key": "unconfigured"},
            )
            assert (
                parse(unavailable.text)[1]["data"]["error"]["code"]
                == ErrorCode.DEPENDENCY_UNAVAILABLE
            )
            foreign = {
                "Authorization": "Bearer "
                + signed_identity(settings, seller_id=str(uuid4()), roles=["ads_admin"])
            }
            assert (await client.get(route, headers=foreign)).status_code == 404
    async with database.session() as session:
        assert await session.scalar(select(func.count()).select_from(Operation)) == 4
