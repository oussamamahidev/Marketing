"""P12 authenticated publication route and idempotency-status tests."""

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
from marketing_ai.api.v1.campaign_proposals import publish_service
from marketing_ai.application.campaigns.publish import PublicationClaim, PublicationPreparation
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.entities import CampaignExecution
from marketing_ai.domain.advertising.enums import ExecutionStatus
from marketing_ai.domain.advertising.policies import execution_payload_hash
from tests.api.test_authentication import USER_ID, signed_identity


class Session:
    commits = 0

    async def commit(self) -> None:
        self.commits += 1


def execution(seller_id: UUID, draft_id: UUID, *, status: ExecutionStatus) -> CampaignExecution:
    now = datetime.now(UTC)
    return CampaignExecution(
        execution_id=uuid4(),
        seller_id=seller_id,
        campaign_id=draft_id,
        approval_id=uuid4(),
        idempotency_key="publish-key",
        payload_hash=execution_payload_hash({"draft": str(draft_id)}),
        requested_by=UUID(USER_ID),
        requested_at=now,
        status=status,
        updated_at=now,
        external_campaign_id="campaign_1" if status is ExecutionStatus.PUBLISHED else None,
        external_ad_set_id="adset_1" if status is ExecutionStatus.PUBLISHED else None,
        external_creative_id="creative_1" if status is ExecutionStatus.PUBLISHED else None,
        external_ad_id="ad_1" if status is ExecutionStatus.PUBLISHED else None,
        external_status="PAUSED" if status is ExecutionStatus.PUBLISHED else None,
    )


@pytest.mark.anyio
async def test_publish_requires_manage_permission_and_replays_same_execution(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    session = Session()
    seller_a, seller_b, draft_id = uuid4(), uuid4(), uuid4()
    published = execution(seller_a, draft_id, status=ExecutionStatus.PUBLISHED)
    calls: list[tuple[str, UUID]] = []

    class Service:
        prepared = 0

        async def prepare(
            self, *, seller_id: UUID, draft_id: UUID, **kwargs: object
        ) -> PublicationPreparation:
            calls.append(("prepare", seller_id))
            if seller_id != seller_a or draft_id != published.campaign_id:
                raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
            self.prepared += 1
            return PublicationPreparation(published, created=self.prepared == 1)

        async def claim(self, *, seller_id: UUID, **kwargs: object) -> PublicationClaim:
            calls.append(("claim", seller_id))
            return PublicationClaim(
                execution(seller_id, draft_id, status=ExecutionStatus.EXECUTING), claimed=True
            )

        async def dispatch(self, *, seller_id: UUID, **kwargs: object) -> CampaignExecution:
            calls.append(("dispatch", seller_id))
            return published

    async def session_override() -> AsyncIterator[AsyncSession]:
        yield cast(AsyncSession, session)

    app.dependency_overrides[get_session] = session_override
    service = Service()
    app.dependency_overrides[publish_service] = lambda: service
    manager = signed_identity(settings, roles=["ads_manager"], seller_id=str(seller_a))
    viewer = signed_identity(settings, roles=["ads_viewer"], seller_id=str(seller_a))
    target = f"/api/v1/campaign-proposals/{draft_id}/publish"
    headers = {"Authorization": f"Bearer {manager}", "Idempotency-Key": "publish-key"}
    try:
        assert (
            await client.post(target, headers={"Idempotency-Key": "publish-key"})
        ).status_code == 401
        assert (
            await client.post(
                target, headers={"Authorization": f"Bearer {viewer}", "Idempotency-Key": "x"}
            )
        ).status_code == 403
        assert (
            await client.post(target, headers={"Authorization": f"Bearer {manager}"})
        ).status_code == 422
        first = await client.post(target, headers=headers)
        repeated = await client.post(target, headers=headers)
        assert first.status_code == 201 and repeated.status_code == 200
        assert first.json()["execution_id"] == repeated.json()["execution_id"]
        foreign = signed_identity(settings, roles=["ads_manager"], seller_id=str(seller_b))
        assert (
            await client.post(
                target,
                headers={"Authorization": f"Bearer {foreign}", "Idempotency-Key": "publish-key"},
            )
        ).status_code == 404
        assert calls == [
            ("prepare", seller_a),
            ("claim", seller_a),
            ("dispatch", seller_a),
            ("prepare", seller_a),
            ("prepare", seller_b),
        ]
        assert session.commits == 4
    finally:
        app.dependency_overrides.clear()
