"""P11 authenticated seller-scoped approval HTTP boundary tests."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import cast
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from httpx2 import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.api.dependencies import get_session
from marketing_ai.api.v1.campaign_proposals import (
    decide_approval_service,
    request_approval_service,
)
from marketing_ai.application.proposals.decide_approval import ApprovalDecisionResult
from marketing_ai.application.proposals.request_approval import ApprovalRequestResult
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.entities import ApprovalRequest
from marketing_ai.domain.advertising.policies import execution_payload_hash
from tests.api.test_authentication import USER_ID, signed_identity


class Session:
    commits = 0

    async def commit(self) -> None:
        self.commits += 1


def pending_approval(seller_id: UUID, draft_id: UUID) -> ApprovalRequest:
    now = datetime.now(UTC)
    return ApprovalRequest(
        approval_id=uuid4(),
        seller_id=seller_id,
        campaign_id=draft_id,
        payload_hash=execution_payload_hash({"proposal": "exact"}),
        requested_at=now,
        expires_at=now + timedelta(minutes=1),
        requested_by=UUID(USER_ID),
        proposal_version=1,
    )


@pytest.mark.anyio
async def test_approval_routes_require_distinct_manage_and_approve_permissions(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    session = Session()
    seller_a, seller_b, draft_id = uuid4(), uuid4(), uuid4()
    approval = pending_approval(seller_a, draft_id)
    request_calls: list[tuple[UUID, UUID, UUID]] = []
    decision_calls: list[tuple[UUID, UUID, UUID, UUID, bool]] = []

    class RequestService:
        async def execute(
            self, *, seller_id: UUID, actor_id: UUID, draft_id: UUID, **kwargs: object
        ) -> ApprovalRequestResult:
            request_calls.append((seller_id, actor_id, draft_id))
            if seller_id != seller_a or draft_id != approval.campaign_id:
                raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
            return ApprovalRequestResult(approval, created=True)

    class DecisionService:
        async def execute(
            self,
            *,
            seller_id: UUID,
            actor_id: UUID,
            draft_id: UUID,
            approval_id: UUID,
            approved: bool,
            **kwargs: object,
        ) -> ApprovalDecisionResult:
            decision_calls.append((seller_id, actor_id, draft_id, approval_id, approved))
            if seller_id != seller_a or draft_id != approval.campaign_id:
                raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
            from marketing_ai.domain.advertising.services import decide_approval_request

            return ApprovalDecisionResult(
                decide_approval_request(
                    approval, approver_id=actor_id, approved=approved, decided_at=datetime.now(UTC)
                ),
                changed=True,
            )

    async def session_override() -> AsyncIterator[AsyncSession]:
        yield cast(AsyncSession, session)

    app.dependency_overrides[get_session] = session_override
    app.dependency_overrides[request_approval_service] = lambda: RequestService()
    app.dependency_overrides[decide_approval_service] = lambda: DecisionService()
    manager = signed_identity(settings, roles=["ads_manager"], seller_id=str(seller_a))
    viewer = signed_identity(settings, roles=["ads_viewer"], seller_id=str(seller_a))
    approver = signed_identity(settings, roles=["ads_approver"], seller_id=str(seller_a))
    try:
        target = f"/api/v1/campaign-proposals/{draft_id}/approvals"
        assert (await client.post(target)).status_code == 401
        assert (
            await client.post(target, headers={"Authorization": f"Bearer {viewer}"})
        ).status_code == 403
        requested = await client.post(target, headers={"Authorization": f"Bearer {manager}"})
        assert requested.status_code == 201
        assert requested.json()["status"] == "PENDING"
        assert requested.json()["requested_by"] == USER_ID
        foreign = signed_identity(settings, roles=["ads_manager"], seller_id=str(seller_b))
        assert (
            await client.post(target, headers={"Authorization": f"Bearer {foreign}"})
        ).status_code == 404

        decision_target = f"{target}/{approval.approval_id}/decision"
        assert (
            await client.post(
                decision_target,
                json={"decision": "APPROVE"},
                headers={"Authorization": f"Bearer {manager}"},
            )
        ).status_code == 403
        foreign_approver = signed_identity(
            settings, roles=["ads_approver"], seller_id=str(seller_b)
        )
        assert (
            await client.post(
                decision_target,
                json={"decision": "APPROVE"},
                headers={"Authorization": f"Bearer {foreign_approver}"},
            )
        ).status_code == 404
        malformed = await client.post(
            decision_target,
            json={"decision": "PUBLISH"},
            headers={"Authorization": f"Bearer {approver}"},
        )
        assert malformed.status_code == 422
        decided = await client.post(
            decision_target,
            json={"decision": "APPROVE"},
            headers={"Authorization": f"Bearer {approver}"},
        )
        assert decided.status_code == 200 and decided.json()["status"] == "APPROVED"
        assert decided.json()["decided_by"] == USER_ID
        assert request_calls == [
            (seller_a, UUID(USER_ID), draft_id),
            (seller_b, UUID(USER_ID), draft_id),
        ]
        assert decision_calls == [
            (seller_b, UUID(USER_ID), draft_id, approval.approval_id, True),
            (seller_a, UUID(USER_ID), draft_id, approval.approval_id, True),
        ]
        assert session.commits == 2
    finally:
        app.dependency_overrides.clear()
