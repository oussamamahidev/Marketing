"""Real PostgreSQL P19 atomic audit, barriers, notification producers and tenancy."""

import asyncio
import json
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import httpx2
import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from sqlalchemy import func, select, text, update
from sqlalchemy.engine import URL
from sqlalchemy.exc import DBAPIError

from marketing_ai.application.admin.controls import AdminControls, WriteAuditContext
from marketing_ai.application.audit.service import AuditService, SafeState
from marketing_ai.application.notifications.service import NotificationKind, Notifications
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.identity.permissions import Role
from marketing_ai.domain.identity.principal import Principal
from marketing_ai.infrastructure.database.models.audit import AuditEventModel
from marketing_ai.infrastructure.database.models.campaigns import CampaignDraftModel
from marketing_ai.infrastructure.database.models.notifications import NotificationModel
from marketing_ai.infrastructure.database.repositories.audit import (
    AuditRepository,
    ControlRepository,
)
from marketing_ai.infrastructure.database.repositories.notifications import NotificationRepository
from marketing_ai.infrastructure.database.session import Database
from marketing_ai.infrastructure.integrations.meta.mcp_client import MetaReadClientConfig
from marketing_ai.infrastructure.integrations.meta.mutations import MetaMutationClient
from tests.api.test_authentication import signed_identity
from tests.contract.meta.test_meta_publish_contract import request as meta_request

pytestmark = [pytest.mark.database, pytest.mark.anyio]
ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def audit_database(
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


def admin() -> Principal:
    return Principal(uuid4(), uuid4(), frozenset({Role.ADS_ADMIN}), frozenset(), True)


async def seed_draft(database: Database, settings: Settings, seller: UUID) -> UUID:
    now = datetime.now(UTC)
    async with database.session() as session:
        row = CampaignDraftModel(
            draft_id=uuid4(),
            seller_id=seller,
            product_id=uuid4(),
            creative_id=uuid4(),
            ad_account_id="act_123",
            goal="SALES",
            budget_centimes=settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
            instructions="secret-seller-text",
            status="DRAFT",
            version=1,
            payload_digest="a" * 64,
            created_at=now,
            updated_at=now,
            ai_proposal={"primary_text": "secret-ai-text"},
        )
        session.add(row)
        await session.commit()
        return row.draft_id


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE audit_events SET action = 'forged'",
        "DELETE FROM audit_events",
        "TRUNCATE audit_events",
    ],
)
async def test_database_owner_cannot_modify_delete_or_truncate_audit_through_normal_dml(
    audit_database: tuple[Database, Settings], sql: str
) -> None:
    database, _ = audit_database
    async with database.session() as session:
        count = await session.scalar(select(func.count()).select_from(AuditEventModel))
        with pytest.raises(DBAPIError):
            await session.execute(text(sql))
        await session.rollback()
        assert await session.scalar(select(func.count()).select_from(AuditEventModel)) == count


async def test_audit_context_safe_diff_atomic_rollback_and_pool_nonleak(
    audit_database: tuple[Database, Settings],
) -> None:
    database, settings = audit_database
    seller, actor, request = uuid4(), uuid4(), uuid4()
    draft = await seed_draft(database, settings, seller)
    async with database.session() as session:
        session.info.update(
            audit_actor=str(actor), audit_request=str(request), audit_source="HUMAN"
        )
        await session.execute(
            update(CampaignDraftModel)
            .where(CampaignDraftModel.draft_id == draft)
            .values(status="APPROVED", version=2)
        )
        await session.commit()
        events = await AuditRepository(session).list(seller_id=seller, limit=settings.MAX_PAGE_SIZE)
        changed = next(row for row in events if row.action.endswith("UPDATE"))
        assert changed.actor_id == actor and changed.request_id == request
        assert changed.before["status"] == "DRAFT" and changed.after["status"] == "APPROVED"
        assert changed.before["state_hash"] != changed.after["state_hash"]
        assert "secret-seller-text" not in json.dumps([row.before | row.after for row in events])
        assert "secret-ai-text" not in json.dumps([row.before | row.after for row in events])
    async with database.session() as session:
        await session.execute(
            update(CampaignDraftModel)
            .where(CampaignDraftModel.draft_id == draft)
            .values(status="FAILED")
        )
        await session.rollback()
        assert len(
            await AuditRepository(session).list(seller_id=seller, limit=settings.MAX_PAGE_SIZE)
        ) == len(events)
        await session.execute(
            update(CampaignDraftModel)
            .where(CampaignDraftModel.draft_id == draft)
            .values(status="PENDING_APPROVAL")
        )
        await session.commit()
        rows = await AuditRepository(session).list(seller_id=seller, limit=settings.MAX_PAGE_SIZE)
        assert rows[0].actor_id is None and rows[0].request_id is None
        assert len(rows) == len(events) + 1


async def test_explicit_audit_append_is_transactional_and_has_no_mutation_repository(
    audit_database: tuple[Database, Settings],
) -> None:
    database, _ = audit_database
    seller, actor, object_id = uuid4(), uuid4(), uuid4()
    async with database.session() as session:
        repository = AuditRepository(session)
        assert not hasattr(repository, "delete") and not hasattr(repository, "update")
        await AuditService(repository).record(
            action="APPROVAL_APPROVED",
            object_type="approvals",
            object_id=object_id,
            seller_id=seller,
            actor_id=actor,
            before=SafeState(status="PENDING"),
            after=SafeState(status="APPROVED"),
            request_id=uuid4(),
            now=datetime.now(UTC),
            approval_id=object_id,
        )
        await session.rollback()
        assert await repository.list(seller_id=seller, limit=1) == ()


async def test_switch_retry_concurrency_audit_version_conflict_and_commit_rollback(
    audit_database: tuple[Database, Settings],
) -> None:
    database, settings = audit_database
    principal = admin()
    request = uuid4()

    async def disable() -> int:
        async with database.session() as session:
            state = await AdminControls(
                ControlRepository(session, settings.DATABASE_READINESS_TIMEOUT_SECONDS)
            ).set(
                principal=principal,
                disabled=True,
                expected_version=1,
                request_id=request,
                now=datetime.now(UTC),
            )
            await session.commit()
            return state.version

    assert tuple(await asyncio.gather(disable(), disable())) == (2, 2)
    async with database.session() as session:
        controls = ControlRepository(session, settings.DATABASE_READINESS_TIMEOUT_SECONDS)
        events = (
            await session.scalars(
                select(AuditEventModel).where(AuditEventModel.action == "META_WRITES_DISABLED")
            )
        ).all()
        assert (
            len(events) == 1
            and events[0].actor_id == principal.user_id
            and events[0].request_id == request
        )
        with pytest.raises(ApplicationError) as caught:
            await controls.set(
                disabled=False,
                expected_version=1,
                actor_id=principal.user_id,
                request_id=request,
                now=datetime.now(UTC),
            )
        assert caught.value.code is ErrorCode.STATE_CONFLICT
        await session.rollback()
        await controls.set(
            disabled=False,
            expected_version=2,
            actor_id=principal.user_id,
            request_id=request,
            now=datetime.now(UTC),
        )
        await session.rollback()
        assert (await controls.get()).disabled
        await controls.set(
            disabled=False,
            expected_version=2,
            actor_id=principal.user_id,
            request_id=request,
            now=datetime.now(UTC),
        )
        await session.commit()
        assert not (await controls.get()).disabled
        assert (
            await session.scalar(
                select(func.count())
                .select_from(AuditEventModel)
                .where(AuditEventModel.action == "META_WRITES_ENABLED")
            )
            == 1
        )


async def test_acknowledged_disable_drains_shared_write_barrier_and_later_admission_denies(
    audit_database: tuple[Database, Settings],
) -> None:
    database, settings = audit_database
    entered, release = asyncio.Event(), asyncio.Event()

    async def admitted() -> None:
        async with database.session() as session:
            await ControlRepository(
                session, settings.DATABASE_READINESS_TIMEOUT_SECONDS
            ).assert_allowed()
            entered.set()
            await release.wait()
            await session.commit()

    async def disable() -> None:
        async with database.session() as session:
            await ControlRepository(session, settings.DATABASE_READINESS_TIMEOUT_SECONDS).set(
                disabled=True,
                expected_version=1,
                actor_id=uuid4(),
                request_id=uuid4(),
                now=datetime.now(UTC),
            )
            await session.commit()

    one = asyncio.create_task(admitted())
    await entered.wait()
    two = asyncio.create_task(disable())
    await asyncio.sleep(0.05)  # Test watchdog, not a business threshold.
    assert not two.done()
    release.set()
    await asyncio.gather(one, two)
    async with database.session() as session:
        with pytest.raises(ApplicationError) as caught:
            await ControlRepository(
                session, settings.DATABASE_READINESS_TIMEOUT_SECONDS
            ).assert_allowed()
        assert caught.value.code is ErrorCode.META_WRITES_DISABLED


async def test_actual_meta_transport_obeys_sql_state_and_missing_store_fails_closed(
    audit_database: tuple[Database, Settings],
) -> None:
    database, settings = audit_database
    calls: list[httpx2.Request] = []

    class Resolver:
        def resolve(self, reference: str) -> str:
            return "never-persist-token-canary"

    async def send(request: httpx2.Request) -> httpx2.Response:
        calls.append(request)
        return httpx2.Response(200, json={"publication": {}})

    async with database.session() as session:
        controls = ControlRepository(session, settings.DATABASE_READINESS_TIMEOUT_SECONDS)
        await controls.set(
            disabled=True,
            expected_version=1,
            actor_id=uuid4(),
            request_id=uuid4(),
            now=datetime.now(UTC),
        )
        await session.commit()
        async with httpx2.AsyncClient(transport=httpx2.MockTransport(send)) as http:
            client = MetaMutationClient(
                config=MetaReadClientConfig(
                    "https://meta.test", settings.META_WRITE_TIMEOUT_SECONDS, 0
                ),
                http_client=http,
                credential_resolver=Resolver(),
                writes=controls,
            )
            with pytest.raises(ApplicationError) as caught:
                await client.create_paused_campaign(
                    credential_reference="opaque-vault-reference", request=meta_request()
                )
            assert caught.value.code is ErrorCode.META_WRITES_DISABLED and calls == []
            await session.rollback()
            await session.execute(text("DELETE FROM write_controls"))
            await session.commit()
            with pytest.raises(ApplicationError) as missing:
                await client.pause_campaign(
                    credential_reference="reference",
                    external_account_id="act_123",
                    external_campaign_id="campaign_1",
                    idempotency_key="key",
                )
            assert missing.value.code is ErrorCode.DEPENDENCY_UNAVAILABLE and calls == []


async def test_notification_retry_tenant_cursor_read_and_page_boundaries(
    audit_database: tuple[Database, Settings],
) -> None:
    database, settings = audit_database
    seller, foreign = uuid4(), uuid4()
    now = datetime.now(UTC)

    async def create() -> None:
        async with database.session() as session:
            await NotificationRepository(session).create(
                seller_id=seller,
                key="same-event",
                kind=NotificationKind.PUBLICATION_SUCCEEDED,
                object_id=uuid4(),
                now=now,
            )
            await session.commit()

    await asyncio.gather(create(), create())
    async with database.session() as session:
        repo = NotificationRepository(session)
        rows = await repo.list(
            seller_id=seller, cursor=None, limit=settings.MAX_PAGE_SIZE, unread_only=False
        )
        assert len(rows) == 1
        identifier = rows[0].notification_id
        assert await repo.list(seller_id=foreign, cursor=None, limit=1, unread_only=False) == ()
        assert (
            await repo.acknowledge(seller_id=foreign, notification_id=identifier, now=now) is None
        )
        with pytest.raises(ApplicationError):
            await repo.list(seller_id=foreign, cursor=identifier, limit=1, unread_only=False)
        first = await repo.acknowledge(seller_id=seller, notification_id=identifier, now=now)
        again = await repo.acknowledge(
            seller_id=seller, notification_id=identifier, now=now + timedelta(seconds=1)
        )
        assert first == again
        assert await repo.list(seller_id=seller, cursor=None, limit=1, unread_only=True) == ()
        for index in range(settings.MAX_PAGE_SIZE + 1):
            await repo.create(
                seller_id=seller,
                key=f"page:{index}",
                kind=NotificationKind.STOCK_RISK,
                object_id=None,
                now=now,
            )
        await session.commit()
        service = Notifications(repo, settings.DEFAULT_PAGE_SIZE, settings.MAX_PAGE_SIZE)
        page = await service.list(
            seller_id=seller, cursor=None, limit=settings.MAX_PAGE_SIZE, unread_only=False, now=now
        )
        assert len(page.items) == settings.MAX_PAGE_SIZE and page.next_cursor is not None
        next_page = await service.list(
            seller_id=seller,
            cursor=page.next_cursor,
            limit=settings.MAX_PAGE_SIZE,
            unread_only=False,
            now=now,
        )
        assert len(next_page.items) == 2 and not next_page.next_cursor
        assert not {row.notification_id for row in page.items} & {
            row.notification_id for row in next_page.items
        }


async def test_dashboard_expiry_disabled_refresh_is_bounded_and_retry_safe(
    audit_database: tuple[Database, Settings],
) -> None:
    database, settings = audit_database
    from marketing_ai.infrastructure.database.models.meta import MetaConnectionModel

    seller, now = uuid4(), datetime.now(UTC)
    async with database.session() as session:
        for index in range(settings.MAX_PAGE_SIZE + 1):
            session.add(
                MetaConnectionModel(
                    connection_id=uuid4(),
                    seller_id=seller,
                    status="CONNECTED",
                    scopes=["ads_read"],
                    expires_at=now - timedelta(seconds=index),
                    created_at=now,
                    updated_at=now,
                )
            )
        await session.flush()
        controls = ControlRepository(session, settings.DATABASE_READINESS_TIMEOUT_SECONDS)
        await controls.set(
            disabled=True, expected_version=1, actor_id=uuid4(), request_id=uuid4(), now=now
        )
        repo = NotificationRepository(session)
        await repo.refresh(seller_id=seller, now=now, limit=settings.MAX_PAGE_SIZE)
        assert (
            await session.scalar(select(func.count()).select_from(NotificationModel))
            == settings.MAX_PAGE_SIZE + 1
        )
        await repo.refresh(seller_id=seller, now=now, limit=settings.MAX_PAGE_SIZE)
        await repo.refresh(seller_id=seller, now=now, limit=settings.MAX_PAGE_SIZE)
        await session.execute(text("SELECT set_config('TimeZone', 'Africa/Casablanca', true)"))
        await repo.refresh(seller_id=seller, now=now, limit=settings.MAX_PAGE_SIZE)
        assert (
            await session.scalar(select(func.count()).select_from(NotificationModel))
            == settings.MAX_PAGE_SIZE + 2
        )
        await session.commit()


async def test_publication_recommendation_and_stock_notifications_are_atomic_and_deduplicated(
    audit_database: tuple[Database, Settings],
) -> None:
    database, settings = audit_database
    seller, now = uuid4(), datetime.now(UTC)
    draft = await seed_draft(database, settings, seller)
    from marketing_ai.infrastructure.database.models.approvals import ApprovalModel
    from marketing_ai.infrastructure.database.models.executions import CampaignExecutionModel
    from marketing_ai.infrastructure.database.models.recommendations import (
        CampaignRecommendationModel,
    )

    async with database.session() as session:
        approval = ApprovalModel(
            approval_id=uuid4(),
            seller_id=seller,
            draft_id=draft,
            requested_by=uuid4(),
            proposal_version=1,
            payload_hash="a" * 64,
            status="APPROVED",
            requested_at=now,
            expires_at=now + timedelta(minutes=settings.APPROVAL_PAYLOAD_TTL_MINUTES),
        )
        session.add(approval)
        await session.flush()
        execution = CampaignExecutionModel(
            execution_id=uuid4(),
            seller_id=seller,
            draft_id=draft,
            approval_id=approval.approval_id,
            requested_by=approval.requested_by,
            idempotency_key="publish",
            payload_hash="a" * 64,
            status="PENDING",
            requested_at=now,
            updated_at=now,
        )
        session.add(execution)
        await session.flush()
        execution.status = "RECONCILIATION_REQUIRED"
        await session.flush()
        execution.status = "PUBLISHED"
        await session.flush()
        run = CampaignRecommendationModel(
            run_id=uuid4(),
            seller_id=seller,
            campaign_id=draft,
            actor_id=approval.requested_by,
            idempotency_key="analysis",
            request_digest="a" * 64,
            evidence_digest="a" * 64,
            evidence_snapshot={},
            status="COMPLETED",
            requested_at=now,
            completed_at=now,
            expires_at=now + timedelta(hours=settings.IDEMPOTENCY_KEY_TTL_HOURS),
            reserved_cost_centimes=0,
            cost_centimes=0,
            input_tokens=0,
            output_tokens=0,
            prompt_version="test",
            model_versions=[],
            diagnosis={"signal": "STOCK_RISK", "summary": "untrusted-output-canary"},
        )
        session.add(run)
        await session.flush()
        rows = await NotificationRepository(session).list(
            seller_id=seller, cursor=None, limit=settings.MAX_PAGE_SIZE, unread_only=False
        )
        assert {row.kind for row in rows} == {
            NotificationKind.PUBLICATION_FAILED,
            NotificationKind.PUBLICATION_SUCCEEDED,
            NotificationKind.RECOMMENDATION_AVAILABLE,
            NotificationKind.STOCK_RISK,
        }
        run.cost_centimes = 1
        await session.flush()
        assert await session.scalar(select(func.count()).select_from(NotificationModel)) == len(
            rows
        )
        audit = await AuditRepository(session).list(seller_id=seller, limit=settings.MAX_PAGE_SIZE)
        assert any(
            row.execution_id == execution.execution_id and row.approval_id == approval.approval_id
            for row in audit
        )
        assert "untrusted-output-canary" not in json.dumps([row.after for row in audit])
        await session.rollback()
        assert await session.scalar(select(func.count()).select_from(NotificationModel)) == 0
        assert (
            await AuditRepository(session).list(seller_id=seller, limit=settings.MAX_PAGE_SIZE)
            != ()
        )  # Only committed draft remains.


async def test_default_http_composition_admin_and_notification_scope(
    audit_database: tuple[Database, Settings], app: FastAPI
) -> None:
    database, settings = audit_database
    seller = uuid4()
    app.state.database = database
    headers = {
        "Authorization": f"Bearer {signed_identity(settings, roles=['ads_admin'], is_platform_admin=True)}"
    }
    own = {
        "Authorization": f"Bearer {signed_identity(settings, roles=['ads_viewer'], seller_id=str(seller))}"
    }
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.put(
            "/api/v1/admin/meta-write-control",
            headers=headers,
            json={"disabled": True, "expected_version": 1},
        )
        assert response.status_code == 200
        assert (
            await client.get("/api/v1/admin/meta-write-control", headers=own)
        ).status_code == 403
        feed = await client.get("/api/v1/notifications", headers=own)
        assert feed.status_code == 200
        row = feed.json()["items"][0]
        assert row["kind"] == "ADMIN_DISABLED_WRITES"
        response = await client.post(
            f"/api/v1/notifications/{row['notification_id']}/read", headers=own
        )
        assert response.status_code == 200 and response.json()["read_at"]
        assert (
            await client.post(
                f"/api/v1/notifications/{row['notification_id']}/read", headers=headers
            )
        ).status_code == 404
        assert (await client.get("/health/live")).status_code == 200
    async with database.session() as session:
        assert (
            await session.scalar(
                select(func.count())
                .select_from(AuditEventModel)
                .where(AuditEventModel.action == "META_WRITES_DISABLED")
            )
            == 1
        )


async def test_durable_write_admission_survives_outer_rollback_and_missing_audit_store_blocks(
    audit_database: tuple[Database, Settings],
) -> None:
    database, settings = audit_database
    seller, actor, object_id = uuid4(), uuid4(), uuid4()
    async with database.session() as session:
        controls = ControlRepository(session, settings.DATABASE_READINESS_TIMEOUT_SECONDS)
        await controls.assert_allowed(
            context=WriteAuditContext("PUBLISH", seller, actor, object_id)
        )
        await session.rollback()
        rows = await AuditRepository(session).list(seller_id=seller, limit=settings.MAX_PAGE_SIZE)
        assert len(rows) == 1 and rows[0].action == "PUBLISH_ADMITTED"
        assert rows[0].actor_id == actor and rows[0].object_id == object_id
        await session.execute(text("ALTER TABLE audit_events RENAME TO unavailable_audit_events"))
        await session.commit()
        with pytest.raises(ApplicationError) as caught:
            await controls.assert_allowed()
        assert caught.value.code is ErrorCode.DEPENDENCY_UNAVAILABLE
        await session.rollback()


async def test_authoritative_control_database_unavailability_maps_to_safe_dependency_error(
    audit_database: tuple[Database, Settings],
) -> None:
    database, settings = audit_database
    async with database.session() as session:
        await session.execute(
            text("ALTER TABLE write_controls RENAME TO unavailable_write_controls")
        )
        await session.commit()
        with pytest.raises(ApplicationError) as caught:
            await ControlRepository(
                session, settings.DATABASE_READINESS_TIMEOUT_SECONDS
            ).assert_allowed()
        assert caught.value.code is ErrorCode.DEPENDENCY_UNAVAILABLE
        assert "password" not in str(caught.value).lower()


async def test_disable_lock_timeout_does_not_claim_an_effective_switch(
    audit_database: tuple[Database, Settings],
) -> None:
    database, settings = audit_database
    entered, release = asyncio.Event(), asyncio.Event()

    async def in_flight() -> None:
        async with database.session() as session:
            await ControlRepository(
                session, settings.DATABASE_READINESS_TIMEOUT_SECONDS
            ).assert_allowed()
            entered.set()
            await release.wait()
            await session.commit()

    task = asyncio.create_task(in_flight())
    await entered.wait()
    try:
        async with database.session() as session:
            with pytest.raises(ApplicationError) as caught:
                await ControlRepository(session, settings.DATABASE_READINESS_TIMEOUT_SECONDS).set(
                    disabled=True,
                    expected_version=1,
                    actor_id=uuid4(),
                    request_id=uuid4(),
                    now=datetime.now(UTC),
                )
            assert caught.value.code is ErrorCode.DEPENDENCY_UNAVAILABLE
            await session.rollback()
            assert not (
                await ControlRepository(session, settings.DATABASE_READINESS_TIMEOUT_SECONDS).get()
            ).disabled
    finally:
        release.set()
        await task


async def test_default_http_valid_pause_is_blocked_then_enabled_and_audited(
    audit_database: tuple[Database, Settings], app: FastAPI
) -> None:
    from marketing_ai.domain.advertising.meta_gateway import MetaCampaignStatus
    from marketing_ai.infrastructure.database.models.meta import (
        MetaAdAccountLinkModel,
        MetaConnectionModel,
    )
    from tests.integration.campaigns.test_campaign_read_repository import _create_active_execution

    database, settings = audit_database
    seller, now = uuid4(), datetime.now(UTC)
    draft_id = await seed_draft(database, settings, seller)
    async with database.session() as session:
        draft = await session.get(CampaignDraftModel, draft_id)
        assert draft is not None
        draft.status = "PUBLISHED"
        await session.commit()
    await _create_active_execution(database, draft=draft, now=now)
    async with database.session() as session:
        connection = MetaConnectionModel(
            connection_id=uuid4(),
            seller_id=seller,
            status="CONNECTED",
            scopes=["ads_management"],
            credential_reference="opaque-reference",
            expires_at=now + timedelta(hours=settings.IDEMPOTENCY_KEY_TTL_HOURS),
            created_at=now,
            updated_at=now,
        )
        session.add(connection)
        await session.flush()
        session.add(
            MetaAdAccountLinkModel(
                link_id=uuid4(),
                connection_id=connection.connection_id,
                seller_id=seller,
                external_account_id="act_123",
                currency=settings.PLATFORM_CURRENCY,
                is_active=True,
                created_at=now,
            )
        )
        await session.commit()

    class Gateway:
        calls = 0

        async def pause_campaign(self, **kwargs: object) -> MetaCampaignStatus:
            self.calls += 1
            return MetaCampaignStatus(
                str(kwargs["external_account_id"]), str(kwargs["external_campaign_id"]), "PAUSED"
            )

        async def resume_campaign(self, **kwargs: object) -> MetaCampaignStatus:
            raise AssertionError("this test has no resume intent")

    gateway = Gateway()
    app.state.database = database
    app.state.meta_ads_gateway = gateway
    admin_headers = {
        "Authorization": f"Bearer {signed_identity(settings, roles=['ads_admin'], is_platform_admin=True)}"
    }
    actor = uuid4()
    headers = {
        "Authorization": f"Bearer {signed_identity(settings, sub=str(actor), seller_id=str(seller), roles=['ads_manager'])}",
        "Idempotency-Key": "p19-default-pause",
    }
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app), base_url="http://test"
    ) as client:
        assert (
            await client.put(
                "/api/v1/admin/meta-write-control",
                headers=admin_headers,
                json={"disabled": True, "expected_version": 1},
            )
        ).status_code == 200
        assert (
            await client.get(f"/api/v1/campaigns/{draft_id}", headers=headers)
        ).status_code == 200
        assert (
            await client.post(f"/api/v1/campaigns/{draft_id}/pause", headers=headers)
        ).status_code == 503
        assert gateway.calls == 0
        assert (
            await client.put(
                "/api/v1/admin/meta-write-control",
                headers=admin_headers,
                json={"disabled": False, "expected_version": 2},
            )
        ).status_code == 200
        response = await client.post(f"/api/v1/campaigns/{draft_id}/pause", headers=headers)
        assert response.status_code == 200 and response.json()["changed"]
        assert gateway.calls == 1
    async with database.session() as session:
        audit = await AuditRepository(session).list(seller_id=seller, limit=settings.MAX_PAGE_SIZE)
        for name in ("PAUSE_BLOCKED", "PAUSE_ADMITTED", "CAMPAIGN_PAUSE_CHANGED"):
            rows = [row for row in audit if row.action == name]
            assert len(rows) == 1 and rows[0].actor_id == actor and rows[0].request_id is not None
