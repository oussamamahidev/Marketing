"""Strongly authorized global write control and a fail-closed mutation port."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.identity.permissions import Permission
from marketing_ai.domain.identity.principal import Principal


@dataclass(frozen=True)
class ControlState:
    disabled: bool
    version: int
    updated_at: datetime


@dataclass(frozen=True)
class WriteAuditContext:
    action: str
    seller_id: UUID
    actor_id: UUID | None = None
    object_id: UUID | None = None
    approval_id: UUID | None = None
    execution_id: UUID | None = None


class WriteControl(Protocol):
    async def assert_allowed(self, *, context: WriteAuditContext | None = None) -> None: ...


async def require_writes(
    control: WriteControl | None, *, context: WriteAuditContext | None = None
) -> None:
    if control is None:
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)
    await control.assert_allowed(context=context)


class ControlStore(WriteControl, Protocol):
    async def get(self) -> ControlState: ...

    async def set(
        self,
        *,
        disabled: bool,
        expected_version: int,
        actor_id: UUID,
        request_id: UUID | None,
        now: datetime,
    ) -> ControlState: ...


def authorize_admin(principal: Principal) -> None:
    if not principal.is_platform_admin or not principal.has_permission(Permission.ADS_ADMIN):
        raise ApplicationError(ErrorCode.FORBIDDEN)


class AdminControls:
    def __init__(self, store: ControlStore) -> None:
        self.store = store

    async def get(self, principal: Principal) -> ControlState:
        authorize_admin(principal)
        return await self.store.get()

    async def set(
        self,
        *,
        principal: Principal,
        disabled: bool,
        expected_version: int,
        request_id: UUID | None,
        now: datetime,
    ) -> ControlState:
        authorize_admin(principal)
        if type(disabled) is not bool or type(expected_version) is not int or expected_version < 1:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        return await self.store.set(
            disabled=disabled,
            expected_version=expected_version,
            actor_id=principal.user_id,
            request_id=request_id,
            now=now,
        )
