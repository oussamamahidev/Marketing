"""Seller notification HTTP ownership, permission, pagination and acknowledgement."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from httpx2 import AsyncClient

from marketing_ai.api.dependencies import get_session
from marketing_ai.api.v1.notifications import get_notifications
from marketing_ai.application.notifications.service import (
    Notification,
    NotificationKind,
    Notifications,
)
from marketing_ai.core.config import Settings
from tests.api.test_admin_controls import Session
from tests.api.test_authentication import signed_identity

pytestmark = pytest.mark.anyio


class Store:
    def __init__(self, seller: UUID) -> None:
        self.seller = seller
        self.row = Notification(
            uuid4(), NotificationKind.PUBLICATION_FAILED, uuid4(), datetime.now(UTC), None
        )
        self.limits: list[int] = []

    async def refresh(self, *, seller_id: UUID, now: datetime, limit: int) -> None:
        self.limits.append(limit)

    async def list(
        self, *, seller_id: UUID, cursor: UUID | None, limit: int, unread_only: bool
    ) -> tuple[Notification, ...]:
        self.limits.append(limit)
        return (self.row,) if seller_id == self.seller else ()

    async def acknowledge(
        self, *, seller_id: UUID, notification_id: UUID, now: datetime
    ) -> Notification | None:
        if seller_id != self.seller or notification_id != self.row.notification_id:
            return None
        if self.row.read_at is None:
            from dataclasses import replace

            self.row = replace(self.row, read_at=now)
        return self.row


async def test_feed_auth_scope_and_idempotent_read(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    seller = uuid4()
    store = Store(seller)
    app.dependency_overrides[get_notifications] = lambda: Notifications(
        store, settings.DEFAULT_PAGE_SIZE, settings.MAX_PAGE_SIZE
    )
    app.dependency_overrides[get_session] = lambda: Session()
    assert (await client.get("/api/v1/notifications")).status_code == 401
    denied = {"Authorization": f"Bearer {signed_identity(settings, roles=[])}"}
    assert (await client.get("/api/v1/notifications", headers=denied)).status_code == 403
    headers = {
        "Authorization": f"Bearer {signed_identity(settings, seller_id=str(seller), roles=['ads_viewer'])}"
    }
    response = await client.get("/api/v1/notifications", headers=headers)
    assert response.status_code == 200
    assert response.json()["items"][0]["kind"] == "PUBLICATION_FAILED"
    assert "seller_id" not in response.text and "dedupe_key" not in response.text
    url = f"/api/v1/notifications/{store.row.notification_id}/read"
    first = await client.post(url, headers=headers)
    second = await client.post(url, headers=headers)
    assert first.status_code == second.status_code == 200
    assert first.json()["read_at"] == second.json()["read_at"]
    foreign = {
        "Authorization": f"Bearer {signed_identity(settings, seller_id=str(uuid4()), roles=['ads_admin'], is_platform_admin=True)}"
    }
    assert (await client.get("/api/v1/notifications", headers=foreign)).json()["items"] == []
    assert (await client.post(url, headers=foreign)).status_code == 404
    assert (
        await client.post(f"/api/v1/notifications/{uuid4()}/read", headers=headers)
    ).status_code == 404


async def test_notification_limits_malformed_and_spoofed_identifiers(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    seller = uuid4()
    store = Store(seller)
    app.dependency_overrides[get_notifications] = lambda: Notifications(
        store, settings.DEFAULT_PAGE_SIZE, settings.MAX_PAGE_SIZE
    )
    app.dependency_overrides[get_session] = lambda: Session()
    headers = {
        "Authorization": f"Bearer {signed_identity(settings, seller_id=str(seller), roles=['ads_viewer'])}"
    }
    for size in (1, settings.DEFAULT_PAGE_SIZE, settings.MAX_PAGE_SIZE):
        response = await client.get(f"/api/v1/notifications?limit={size}", headers=headers)
        assert response.status_code == 200 and store.limits[-1] == size + 1
    for size in (0, -1, settings.MAX_PAGE_SIZE + 1):
        assert (
            await client.get(f"/api/v1/notifications?limit={size}", headers=headers)
        ).status_code == 422
    for url in (
        "/api/v1/notifications?cursor=invalid",
        "/api/v1/notifications?unread_only=invalid",
    ):
        assert (await client.get(url, headers=headers)).status_code == 422
    assert (
        await client.post("/api/v1/notifications/invalid/read", headers=headers)
    ).status_code == 422
    # Body and query seller IDs never replace the authenticated tenant dependency.
    response = await client.get(f"/api/v1/notifications?seller_id={uuid4()}", headers=headers)
    assert len(response.json()["items"]) == 1


@pytest.mark.parametrize("kind", list(NotificationKind))
async def test_all_notification_messages_are_controlled(kind: NotificationKind) -> None:
    from marketing_ai.api.v1.notifications import output

    row = Notification(uuid4(), kind, None, datetime.now(UTC), None)
    assert output(row).kind is kind
    assert output(row).message
