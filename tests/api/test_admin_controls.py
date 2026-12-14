"""P19 admin HTTP/RBAC, fail-closed write admission and preserved diagnostics."""

from collections.abc import AsyncIterator
from dataclasses import replace
from datetime import UTC, datetime
from typing import cast
from uuid import UUID

import httpx2
import pytest
from fastapi import FastAPI
from httpx2 import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.api.dependencies import get_session
from marketing_ai.api.v1.admin import get_admin_controls
from marketing_ai.application.admin.controls import AdminControls, ControlState, WriteAuditContext
from marketing_ai.application.campaigns.pause import CampaignStatusAction
from marketing_ai.application.campaigns.resume import ResumeCampaign
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.enums import ExecutionStatus
from marketing_ai.infrastructure.integrations.meta.mcp_client import MetaReadClientConfig
from marketing_ai.infrastructure.integrations.meta.mutations import MetaMutationClient
from tests.api.test_authentication import signed_identity
from tests.contract.meta.test_meta_publish_contract import request as meta_request
from tests.resilience.test_meta_timeout_after_create import Gateway as ReconcileGateway
from tests.resilience.test_meta_timeout_after_create import build_service, complete_campaign
from tests.security.test_campaign_idor import Connections, Drafts, Gateway, setup
from tests.unit.campaigns.test_publish_preconditions import approved_fixture, service

pytestmark = pytest.mark.anyio


class DeniedWrites:
    def __init__(self, code: ErrorCode = ErrorCode.META_WRITES_DISABLED) -> None:
        self.code = code

    async def assert_allowed(self, *, context: WriteAuditContext | None = None) -> None:
        raise ApplicationError(self.code)


class MemoryControls:
    def __init__(self) -> None:
        self.state = ControlState(False, 1, datetime.now(UTC))
        self.calls = 0

    async def assert_allowed(self, *, context: WriteAuditContext | None = None) -> None:
        if self.state.disabled:
            raise ApplicationError(ErrorCode.META_WRITES_DISABLED)

    async def get(self) -> ControlState:
        return self.state

    async def set(
        self,
        *,
        disabled: bool,
        expected_version: int,
        actor_id: UUID,
        request_id: UUID | None,
        now: datetime,
    ) -> ControlState:
        if expected_version != self.state.version:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        self.calls += 1
        self.state = ControlState(disabled, expected_version + 1, now)
        return self.state


class Session:
    async def commit(self) -> None:
        pass


@pytest.mark.parametrize(
    "claims,expected",
    [
        ({"roles": ["ads_admin"]}, 403),
        ({"roles": ["ads_manager"]}, 403),
        ({"roles": [], "is_platform_admin": True}, 403),
        ({"roles": ["ads_viewer"], "is_platform_admin": True}, 403),
        ({"roles": ["ads_admin"], "is_platform_admin": True}, 200),
    ],
)
async def test_admin_requires_both_explicit_capability_and_platform_flag(
    app: FastAPI,
    client: AsyncClient,
    settings: Settings,
    claims: dict[str, object],
    expected: int,
) -> None:
    store = MemoryControls()
    app.dependency_overrides[get_admin_controls] = lambda: AdminControls(store)

    async def session() -> AsyncIterator[AsyncSession]:
        yield cast(AsyncSession, Session())

    app.dependency_overrides[get_session] = session
    headers = {"Authorization": f"Bearer {signed_identity(settings, **claims)}"}
    response = await client.get("/api/v1/admin/meta-write-control", headers=headers)
    assert response.status_code == expected
    response = await client.put(
        "/api/v1/admin/meta-write-control",
        headers=headers,
        json={"disabled": True, "expected_version": 1},
    )
    assert response.status_code == expected
    assert store.calls == (1 if expected == 200 else 0)


async def test_admin_auth_validation_stale_version_and_reads(
    app: FastAPI,
    client: AsyncClient,
    settings: Settings,
) -> None:
    store = MemoryControls()
    app.dependency_overrides[get_admin_controls] = lambda: AdminControls(store)
    app.dependency_overrides[get_session] = lambda: Session()
    assert (await client.get("/api/v1/admin/meta-write-control")).status_code == 401
    headers = {
        "Authorization": f"Bearer {signed_identity(settings, roles=['ads_admin'], is_platform_admin=True)}"
    }
    for body in (
        {},
        {"disabled": "true", "expected_version": 1},
        {"disabled": True, "expected_version": True},
        {"disabled": True, "expected_version": 0},
        {"disabled": True, "expected_version": 1, "actor_id": "spoof"},
    ):
        assert (
            await client.put("/api/v1/admin/meta-write-control", headers=headers, json=body)
        ).status_code == 422
    response = await client.put(
        "/api/v1/admin/meta-write-control",
        headers=headers,
        json={"disabled": True, "expected_version": 1},
    )
    assert response.status_code == 200 and response.json()["disabled"]
    assert (
        await client.put(
            "/api/v1/admin/meta-write-control",
            headers=headers,
            json={"disabled": False, "expected_version": 1},
        )
    ).status_code == 409
    assert (await client.get("/health/live")).status_code == 200


@pytest.mark.parametrize("code", [ErrorCode.META_WRITES_DISABLED, ErrorCode.DEPENDENCY_UNAVAILABLE])
async def test_valid_publication_does_not_call_meta_when_control_denies(
    settings: Settings,
    code: ErrorCode,
) -> None:
    draft, approval = approved_fixture(settings)
    publisher, executions, gateway, approvals = service(settings, draft, approval)
    publisher._writes = DeniedWrites(code)
    now = datetime.now(UTC)
    prepared = await publisher.prepare(
        seller_id=draft.seller_id,
        actor_id=UUID(int=1),
        draft_id=draft.draft_id,
        idempotency_key="p19-disabled",
        now=now,
    )
    await publisher.claim(
        seller_id=draft.seller_id, execution_id=prepared.execution.execution_id, now=now
    )
    if code is ErrorCode.META_WRITES_DISABLED:
        final = await publisher.dispatch(
            seller_id=draft.seller_id, execution_id=prepared.execution.execution_id, now=now
        )
        assert final.status is ExecutionStatus.FAILED
        assert final.failure_code == code.value
    else:
        with pytest.raises(ApplicationError) as caught:
            await publisher.dispatch(
                seller_id=draft.seller_id, execution_id=prepared.execution.execution_id, now=now
            )
        assert caught.value.code is code
    assert gateway.calls == []


@pytest.mark.parametrize("resume", [False, True])
async def test_kill_switch_blocks_valid_pause_and_resume(resume: bool) -> None:
    pause, draft, executions, gateway = setup(gateway=Gateway())
    action: CampaignStatusAction = pause
    if resume:
        executions.execution = replace(executions.execution, external_status="PAUSED")
        action = ResumeCampaign(
            drafts=Drafts(draft),
            executions=executions,
            connections=Connections(),
            gateway=gateway,  # type: ignore[arg-type]
            writes=DeniedWrites(),
        )
    else:
        action._writes = DeniedWrites()
    with pytest.raises(ApplicationError) as caught:
        await action.execute(
            seller_id=draft.seller_id,
            actor_id=UUID(int=1),
            campaign_id=draft.draft_id,
            idempotency_key="p19-status",
            now=datetime.now(UTC),
        )
    assert caught.value.code is ErrorCode.META_WRITES_DISABLED
    assert gateway.pause_calls == 0


async def test_reconciliation_keeps_reads_and_observed_repair_but_blocks_retry(
    settings: Settings,
) -> None:
    gateway = ReconcileGateway(observed=None)
    reconciliation, draft, executions, approvals, gateway = build_service(settings, gateway=gateway)
    reconciliation._writes = DeniedWrites()
    with pytest.raises(ApplicationError) as caught:
        await reconciliation.execute(
            seller_id=draft.seller_id,
            execution_id=executions.execution.execution_id,
            now=datetime.now(UTC),
        )
    assert caught.value.code is ErrorCode.META_WRITES_DISABLED
    assert gateway.create_calls == []
    assert executions.execution.status is ExecutionStatus.RECONCILIATION_REQUIRED
    observed = ReconcileGateway(observed=complete_campaign())
    reconciliation, draft, executions, _, observed = build_service(settings, gateway=observed)
    reconciliation._writes = DeniedWrites()
    result = await reconciliation.execute(
        seller_id=draft.seller_id,
        execution_id=executions.execution.execution_id,
        now=datetime.now(UTC),
    )
    assert result.execution.status is ExecutionStatus.PUBLISHED
    assert observed.create_calls == []


@pytest.mark.parametrize("method", ["create_paused_campaign", "pause_campaign", "resume_campaign"])
@pytest.mark.parametrize("configured", [False, True])
async def test_transport_boundary_fails_closed_before_token_resolution_or_network(
    method: str, configured: bool
) -> None:
    class Resolver:
        def resolve(self, reference: str) -> str:
            raise AssertionError("denied write must not resolve a secret")

    async def send(request: httpx2.Request) -> httpx2.Response:
        raise AssertionError("denied write must not send HTTP")

    async with AsyncClient(transport=httpx2.MockTransport(send)) as http:
        mutation = MetaMutationClient(
            config=MetaReadClientConfig("https://meta.test", 1, 0),
            http_client=http,
            credential_resolver=Resolver(),
            writes=DeniedWrites() if configured else None,
        )
        with pytest.raises(ApplicationError) as caught:
            if method == "create_paused_campaign":
                await mutation.create_paused_campaign(
                    credential_reference="reference", request=meta_request()
                )
            else:
                await getattr(mutation, method)(
                    credential_reference="reference",
                    external_account_id="act_123",
                    external_campaign_id="campaign_1",
                    idempotency_key="key",
                )
        assert caught.value.code is (
            ErrorCode.META_WRITES_DISABLED if configured else ErrorCode.DEPENDENCY_UNAVAILABLE
        )
