"""P09 authenticated HTTP boundary tests for campaign proposals."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, cast
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from httpx2 import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.api.dependencies import get_session
from marketing_ai.api.v1.campaign_proposals import (
    create_service,
    get_ai_generate_service,
    get_service,
    list_service,
)
from marketing_ai.application.proposals.create_draft import CreateDraftResult
from marketing_ai.application.proposals.generate_ai_proposal import GenerateAiProposalCommand
from marketing_ai.application.proposals.list_drafts import ListDrafts, ProposalPagination
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.repositories import CampaignProposalCreation
from tests.api.test_authentication import signed_identity


class Session:
    commits = 0

    async def commit(self) -> None:
        self.commits += 1


def draft(seller_id: UUID) -> SimpleNamespace:
    return SimpleNamespace(
        draft_id=uuid4(),
        product_id=uuid4(),
        creative_id=uuid4(),
        ad_account_id="act_123",
        goal="SALES",
        budget_centimes=5000,
        instructions="",
        status="DRAFT",
        version=1,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
        seller_id=seller_id,
        payload_digest="a" * 64,
        idempotency_key="request-key",
    )


@pytest.mark.anyio
async def test_proposals_auth_idempotency_status_and_tenant_context(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    session = Session()
    observed: list[UUID] = []
    created = draft(uuid4())

    class Create:
        calls = 0

        async def execute(self, *, seller_id: UUID, **kwargs: object) -> CreateDraftResult:
            observed.append(seller_id)
            self.calls += 1
            created.seller_id = seller_id
            return CreateDraftResult(created, created=self.calls == 1)

    async def session_override() -> AsyncIterator[AsyncSession]:
        yield cast(AsyncSession, session)

    service = Create()
    app.dependency_overrides[get_session] = session_override
    app.dependency_overrides[create_service] = lambda: service
    try:
        body = {
            "product_id": str(uuid4()),
            "creative_id": str(uuid4()),
            "ad_account_id": "act_123",
            "goal": "SALES",
            "budget_centimes": settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
        }
        assert (await client.post("/api/v1/campaign-proposals", json=body)).status_code == 401
        assert (
            await client.post(
                "/api/v1/campaign-proposals",
                json={"creative_id": str(uuid4())},
                headers={
                    "Authorization": f"Bearer {signed_identity(settings, roles=['ads_manager'])}"
                },
            )
        ).status_code == 422
        assert (
            await client.post(
                "/api/v1/campaign-proposals",
                json=body | {"product_id": "not-a-uuid"},
                headers={
                    "Authorization": f"Bearer {signed_identity(settings, roles=['ads_manager'])}"
                },
            )
        ).status_code == 422
        viewer = signed_identity(settings, roles=["ads_viewer"])
        assert (
            await client.post(
                "/api/v1/campaign-proposals",
                json=body,
                headers={"Authorization": f"Bearer {viewer}"},
            )
        ).status_code == 403
        seller = uuid4()
        manager = signed_identity(settings, roles=["ads_manager"], seller_id=str(seller))
        headers = {"Authorization": f"Bearer {manager}", "Idempotency-Key": "request-key"}
        first = await client.post("/api/v1/campaign-proposals", json=body, headers=headers)
        second = await client.post("/api/v1/campaign-proposals", json=body, headers=headers)
        assert first.status_code == 201 and second.status_code == 200
        assert first.json()["draft_id"] == second.json()["draft_id"]
        assert observed == [seller, seller] and session.commits == 2
    finally:
        app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_proposal_get_hides_other_seller_draft_and_list_checks_bounds(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    seller_a, seller_b, owned_id = uuid4(), uuid4(), uuid4()
    observed: list[UUID] = []

    class Get:
        async def execute(self, *, seller_id: UUID, draft_id: UUID) -> SimpleNamespace:
            observed.append(seller_id)
            if seller_id != seller_a or draft_id != owned_id:
                raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
            result = draft(seller_id)
            result.draft_id = draft_id
            return result

    class Repository:
        async def list(self, **kwargs: object) -> tuple[object, ...]:
            return ()

    app.dependency_overrides[get_service] = lambda: Get()
    app.dependency_overrides[list_service] = lambda: ListDrafts(
        cast(Any, Repository()),
        ProposalPagination(settings.DEFAULT_PAGE_SIZE, settings.MAX_PAGE_SIZE),
    )
    try:
        reader_a = signed_identity(settings, roles=["ads_viewer"], seller_id=str(seller_a))
        reader_b = signed_identity(settings, roles=["ads_viewer"], seller_id=str(seller_b))
        headers_a = {"Authorization": f"Bearer {reader_a}"}
        headers_b = {"Authorization": f"Bearer {reader_b}"}
        assert (
            await client.get(f"/api/v1/campaign-proposals/{owned_id}", headers=headers_a)
        ).status_code == 200
        foreign = await client.get(f"/api/v1/campaign-proposals/{owned_id}", headers=headers_b)
        assert (
            foreign.status_code == 404 and foreign.json()["error"]["code"] == "RESOURCE_NOT_FOUND"
        )
        assert observed == [seller_a, seller_b]
        assert (
            await client.get("/api/v1/campaign-proposals?limit=0", headers=headers_a)
        ).status_code == 422
        maximum = settings.MAX_PAGE_SIZE
        assert (
            await client.get(f"/api/v1/campaign-proposals?limit={maximum + 1}", headers=headers_a)
        ).status_code == 422
    finally:
        app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_unconfigured_reference_adapters_fail_closed(
    client: AsyncClient, settings: Settings
) -> None:
    token = signed_identity(settings, roles=["ads_manager"])
    response = await client.post(
        "/api/v1/campaign-proposals",
        json={
            "product_id": str(uuid4()),
            "creative_id": str(uuid4()),
            "ad_account_id": "act_123",
            "goal": "SALES",
            "budget_centimes": settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "DEPENDENCY_UNAVAILABLE"


@pytest.mark.anyio
async def test_ai_proposal_generation_requires_permission_and_preserves_idempotency_status(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    session = Session()
    seller_id = uuid4()
    generated = draft(seller_id)
    generated.ai_proposal = {"objective": "SALES"}
    generated.ai_prompt_version = "p10"
    generated.ai_model_version = "test"
    generated.ai_input_tokens = 1
    generated.ai_output_tokens = 1
    generated.ai_estimated_cost_centimes = 1
    observed: list[tuple[UUID, GenerateAiProposalCommand]] = []

    class Generate:
        calls = 0

        async def execute(
            self, *, seller_id: UUID, command: GenerateAiProposalCommand, **kwargs: object
        ) -> CampaignProposalCreation:
            observed.append((seller_id, command))
            self.calls += 1
            return CampaignProposalCreation(generated, created=self.calls == 1)

    async def session_override() -> AsyncIterator[AsyncSession]:
        yield cast(AsyncSession, session)

    service = Generate()
    app.dependency_overrides[get_session] = session_override
    app.dependency_overrides[get_ai_generate_service] = lambda: service
    body = {
        "product_id": str(uuid4()),
        "creative_id": str(uuid4()),
        "ad_account_id": "act_123",
        "objective": "SALES",
        "daily_budget_centimes": settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
        "locations": ["MA"],
    }
    try:
        assert (
            await client.post("/api/v1/campaign-proposals/generate", json=body)
        ).status_code == 401
        viewer = signed_identity(settings, roles=["ads_viewer"], seller_id=str(seller_id))
        assert (
            await client.post(
                "/api/v1/campaign-proposals/generate",
                json=body,
                headers={"Authorization": f"Bearer {viewer}"},
            )
        ).status_code == 403
        manager = signed_identity(settings, roles=["ads_manager"], seller_id=str(seller_id))
        headers = {"Authorization": f"Bearer {manager}", "Idempotency-Key": "generate-key"}
        assert (
            await client.post(
                "/api/v1/campaign-proposals/generate",
                json=body | {"product_id": "invalid"},
                headers=headers,
            )
        ).status_code == 422
        first = await client.post("/api/v1/campaign-proposals/generate", json=body, headers=headers)
        repeated = await client.post(
            "/api/v1/campaign-proposals/generate", json=body, headers=headers
        )
        assert first.status_code == 201 and repeated.status_code == 200
        assert observed == [(seller_id, observed[0][1]), (seller_id, observed[1][1])]
        assert all(command.idempotency_key == "generate-key" for _, command in observed)
        assert session.commits == 2
    finally:
        app.dependency_overrides.clear()
