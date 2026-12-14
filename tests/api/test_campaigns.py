"""P14 authenticated seller campaign API behavior tests."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import cast
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from httpx2 import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.api.dependencies import get_session
from marketing_ai.api.v1.campaigns import (
    get_campaign_service,
    get_list_campaigns_service,
    get_pause_campaign_service,
    get_resume_campaign_service,
)
from marketing_ai.application.campaigns.list_campaigns import (
    CampaignBusinessStatus,
    CampaignFilters,
    CampaignPage,
    CampaignReadRecord,
    CampaignView,
)
from marketing_ai.application.campaigns.pause import CampaignActionResult
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from tests.api.test_authentication import signed_identity


class Session:
    commits = 0

    async def commit(self) -> None:
        self.commits += 1


def view(seller_id: UUID, campaign_id: UUID | None = None) -> CampaignView:
    del seller_id
    now = datetime.now(UTC)
    return CampaignView(
        campaign_id=campaign_id or uuid4(),
        product_id=uuid4(),
        ad_account_id="act_123",
        status=CampaignBusinessStatus.PAUSED,
        created_at=now,
        updated_at=now,
        external_campaign_id="campaign_123",
        external_status="PAUSED",
        failure_code=None,
        upstream_state_warning=None,
    )


@pytest.mark.anyio
async def test_campaign_list_is_authenticated_filtered_and_safe(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    seller_id = uuid4()
    item = view(seller_id)
    observed: list[tuple[UUID, CampaignFilters, UUID | None, int | None]] = []

    class List:
        async def execute(
            self,
            *,
            seller_id: UUID,
            filters: CampaignFilters,
            cursor: UUID | None,
            limit: int | None,
        ) -> CampaignPage:
            observed.append((seller_id, filters, cursor, limit))
            return CampaignPage((item,), None)

    app.dependency_overrides[get_list_campaigns_service] = lambda: List()
    try:
        assert (await client.get("/api/v1/campaigns")).status_code == 401
        token = signed_identity(settings, roles=["ads_viewer"], seller_id=str(seller_id))
        response = await client.get(
            f"/api/v1/campaigns?status=PAUSED&product_id={item.product_id}&ad_account_id=act_123&limit=1",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["next_cursor"] is None
        assert body["items"] == [
            {
                "campaign_id": str(item.campaign_id),
                "product_id": str(item.product_id),
                "ad_account_id": "act_123",
                "status": "PAUSED",
                "created_at": item.created_at.isoformat().replace("+00:00", "Z"),
                "updated_at": item.updated_at.isoformat().replace("+00:00", "Z"),
                "external_campaign_id": "campaign_123",
                "external_status": "PAUSED",
                "failure_code": None,
                "upstream_state_warning": None,
            }
        ]
        assert set(body["items"][0]) == {
            "campaign_id",
            "product_id",
            "ad_account_id",
            "status",
            "created_at",
            "updated_at",
            "external_campaign_id",
            "external_status",
            "failure_code",
            "upstream_state_warning",
        }
        assert observed == [
            (
                seller_id,
                CampaignFilters(
                    status=CampaignBusinessStatus.PAUSED,
                    product_id=item.product_id,
                    ad_account_id="act_123",
                ),
                None,
                1,
            )
        ]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_campaign_detail_uses_verified_seller_scope(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    seller_a, seller_b, campaign_id = uuid4(), uuid4(), uuid4()
    observed: list[UUID] = []
    owned_campaign_id = campaign_id

    class Get:
        async def execute(self, *, seller_id: UUID, campaign_id: UUID) -> CampaignView:
            observed.append(seller_id)
            if seller_id != seller_a or campaign_id != owned_campaign_id:
                raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
            return view(seller_id, campaign_id)

    app.dependency_overrides[get_campaign_service] = lambda: Get()
    try:
        reader_a = signed_identity(settings, roles=["ads_viewer"], seller_id=str(seller_a))
        reader_b = signed_identity(settings, roles=["ads_viewer"], seller_id=str(seller_b))
        owned = await client.get(
            f"/api/v1/campaigns/{campaign_id}", headers={"Authorization": f"Bearer {reader_a}"}
        )
        foreign = await client.get(
            f"/api/v1/campaigns/{campaign_id}", headers={"Authorization": f"Bearer {reader_b}"}
        )
        assert owned.status_code == 200
        assert foreign.status_code == 404
        assert foreign.json()["error"]["code"] == "RESOURCE_NOT_FOUND"
        assert observed == [seller_a, seller_b]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_campaign_actions_require_manage_permission_and_return_safe_states(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    session = Session()
    seller_id, campaign_id = uuid4(), uuid4()
    paused = view(seller_id, campaign_id)
    uncertain = CampaignView(
        **{
            **paused.__dict__,
            "status": CampaignBusinessStatus.RECONCILIATION_REQUIRED,
            "upstream_state_warning": "UPSTREAM_STATE_UNCERTAIN",
        }
    )
    calls: list[tuple[str, UUID, str]] = []

    class Pause:
        calls = 0

        async def execute(
            self, *, seller_id: UUID, campaign_id: UUID, idempotency_key: str, **_: object
        ) -> CampaignActionResult:
            calls.append(("PAUSE", seller_id, idempotency_key))
            self.calls += 1
            return CampaignActionResult("PAUSE", self.calls == 1, paused)

    class Resume:
        async def execute(
            self, *, seller_id: UUID, campaign_id: UUID, idempotency_key: str, **_: object
        ) -> CampaignActionResult:
            calls.append(("RESUME", seller_id, idempotency_key))
            return CampaignActionResult("RESUME", False, uncertain)

    async def session_override() -> AsyncIterator[AsyncSession]:
        yield cast(AsyncSession, session)

    pause_service = Pause()
    resume_service = Resume()
    app.dependency_overrides[get_session] = session_override
    app.dependency_overrides[get_pause_campaign_service] = lambda: pause_service
    app.dependency_overrides[get_resume_campaign_service] = lambda: resume_service
    try:
        viewer = signed_identity(settings, roles=["ads_viewer"], seller_id=str(seller_id))
        manager = signed_identity(settings, roles=["ads_manager"], seller_id=str(seller_id))
        pause_url = f"/api/v1/campaigns/{campaign_id}/pause"
        resume_url = f"/api/v1/campaigns/{campaign_id}/resume"
        assert (
            await client.post(pause_url, headers={"Idempotency-Key": "pause-1"})
        ).status_code == 401
        assert (
            await client.post(
                pause_url,
                headers={"Authorization": f"Bearer {viewer}", "Idempotency-Key": "pause-1"},
            )
        ).status_code == 403
        assert (
            await client.post(pause_url, headers={"Authorization": f"Bearer {manager}"})
        ).status_code == 422
        first = await client.post(
            pause_url,
            headers={"Authorization": f"Bearer {manager}", "Idempotency-Key": "pause-1"},
        )
        repeated = await client.post(
            pause_url,
            headers={"Authorization": f"Bearer {manager}", "Idempotency-Key": "pause-1"},
        )
        ambiguous = await client.post(
            resume_url,
            headers={"Authorization": f"Bearer {manager}", "Idempotency-Key": "resume-1"},
        )
        assert first.status_code == 200 and first.json()["changed"] is True
        assert repeated.status_code == 200 and repeated.json()["changed"] is False
        assert ambiguous.status_code == 202
        assert ambiguous.json()["campaign"]["upstream_state_warning"] == "UPSTREAM_STATE_UNCERTAIN"
        assert calls == [
            ("PAUSE", seller_id, "pause-1"),
            ("PAUSE", seller_id, "pause-1"),
            ("RESUME", seller_id, "resume-1"),
        ]
        assert session.commits == 3
    finally:
        app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_campaign_list_cursor_returns_each_stable_row_once(settings: Settings) -> None:
    from marketing_ai.application.campaigns.list_campaigns import (
        CampaignPagination,
        CampaignReadRecord,
        ListCampaigns,
    )

    seller_id = uuid4()
    now = datetime.now(UTC)
    records = tuple(
        CampaignReadRecord(
            campaign_id=uuid4(),
            seller_id=seller_id,
            product_id=uuid4(),
            ad_account_id="act_123",
            draft_status="PUBLISHED",
            created_at=now,
            updated_at=now,
            execution_id=None,
            execution_status=None,
            external_campaign_id=None,
            external_status=None,
            failure_code=None,
        )
        for _ in range(3)
    )

    expected_seller = seller_id

    class Repository:
        async def get(self, *, seller_id: UUID, campaign_id: UUID) -> CampaignReadRecord | None:
            del seller_id, campaign_id
            return None

        async def list(
            self,
            *,
            seller_id: UUID,
            filters: CampaignFilters,
            cursor: UUID | None,
            limit: int,
        ) -> tuple[CampaignReadRecord, ...]:
            assert seller_id == expected_seller and filters == CampaignFilters() and limit == 3
            start = (
                0
                if cursor is None
                else next(
                    index + 1 for index, item in enumerate(records) if item.campaign_id == cursor
                )
            )
            return records[start : start + limit]

    service = ListCampaigns(
        Repository(),
        CampaignPagination(settings.DEFAULT_PAGE_SIZE, settings.MAX_PAGE_SIZE),
    )
    first = await service.execute(
        seller_id=seller_id, filters=CampaignFilters(), cursor=None, limit=2
    )
    second = await service.execute(
        seller_id=seller_id, filters=CampaignFilters(), cursor=first.next_cursor, limit=2
    )

    assert first.next_cursor == records[1].campaign_id
    assert second.next_cursor is None
    assert [item.campaign_id for item in (*first.items, *second.items)] == [
        item.campaign_id for item in records
    ]


@pytest.mark.anyio
async def test_campaign_list_validates_configured_page_bounds_and_date_ranges(
    settings: Settings,
) -> None:
    from marketing_ai.application.campaigns.list_campaigns import CampaignPagination, ListCampaigns

    seller_id = uuid4()
    calls: list[int] = []

    class Repository:
        async def get(self, *, seller_id: UUID, campaign_id: UUID) -> CampaignReadRecord | None:
            del seller_id, campaign_id
            return None

        async def list(self, *, limit: int, **_: object) -> tuple[CampaignReadRecord, ...]:
            calls.append(limit)
            return ()

    service = ListCampaigns(
        Repository(),
        CampaignPagination(settings.DEFAULT_PAGE_SIZE, settings.MAX_PAGE_SIZE),
    )
    await service.execute(
        seller_id=seller_id,
        filters=CampaignFilters(),
        cursor=None,
        limit=settings.MAX_PAGE_SIZE,
    )
    assert calls == [settings.MAX_PAGE_SIZE + 1]

    for limit, filters in (
        (0, CampaignFilters()),
        (settings.MAX_PAGE_SIZE + 1, CampaignFilters()),
        (1, CampaignFilters(created_from=datetime.now())),
        (
            1,
            CampaignFilters(
                created_from=datetime(2026, 1, 2, tzinfo=UTC),
                created_to=datetime(2026, 1, 1, tzinfo=UTC),
            ),
        ),
    ):
        with pytest.raises(ApplicationError) as raised:
            await service.execute(
                seller_id=seller_id,
                filters=filters,
                cursor=None,
                limit=limit,
            )
        assert raised.value.code is ErrorCode.VALIDATION_FAILED


@pytest.mark.anyio
async def test_campaign_action_rate_limit_hook_blocks_mutation(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    from marketing_ai.api.v1.campaigns import get_campaign_action_rate_limiter

    seller_id, campaign_id = uuid4(), uuid4()
    calls = 0

    class Limiter:
        async def check(self, *, seller_id: UUID) -> None:
            del seller_id
            raise ApplicationError(ErrorCode.RATE_LIMITED)

    class Pause:
        async def execute(self, **_: object) -> CampaignActionResult:
            nonlocal calls
            calls += 1
            raise AssertionError("rate limiter must run before the action")

    app.dependency_overrides[get_campaign_action_rate_limiter] = lambda: Limiter()
    app.dependency_overrides[get_pause_campaign_service] = lambda: Pause()
    try:
        token = signed_identity(settings, roles=["ads_manager"], seller_id=str(seller_id))
        response = await client.post(
            f"/api/v1/campaigns/{campaign_id}/pause",
            headers={"Authorization": f"Bearer {token}", "Idempotency-Key": "pause-key"},
        )
        assert response.status_code == 429
        assert response.json()["error"]["code"] == "RATE_LIMITED"
        assert calls == 0
    finally:
        app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_campaign_path_rejects_malformed_identifier(
    client: AsyncClient, settings: Settings
) -> None:
    token = signed_identity(settings, roles=["ads_viewer"])
    response = await client.get(
        "/api/v1/campaigns/not-a-uuid", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_FAILED"
