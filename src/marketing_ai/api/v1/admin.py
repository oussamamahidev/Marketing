"""Thin platform-admin control endpoints; flag and explicit permission are both required."""

from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.api.dependencies import get_authenticated_principal, get_session, get_settings
from marketing_ai.application.admin.controls import AdminControls, ControlState, authorize_admin
from marketing_ai.core.config import Settings
from marketing_ai.domain.identity.principal import Principal
from marketing_ai.infrastructure.database.repositories.audit import ControlRepository

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


async def require_platform_admin(
    principal: Annotated[Principal, Depends(get_authenticated_principal)],
) -> Principal:
    authorize_admin(principal)
    return principal


class ControlBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    disabled: StrictBool
    expected_version: Annotated[StrictInt, Field(ge=1)]


class ControlOut(BaseModel):
    disabled: bool
    version: int
    updated_at: datetime


async def get_admin_controls(
    _: Annotated[Principal, Depends(require_platform_admin)],
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AdminControls:
    return AdminControls(ControlRepository(session, settings.DATABASE_READINESS_TIMEOUT_SECONDS))


@router.get("/meta-write-control", response_model=ControlOut)
async def get_control(
    principal: Annotated[Principal, Depends(require_platform_admin)],
    service: Annotated[AdminControls, Depends(get_admin_controls)],
) -> ControlOut:
    return ControlOut.model_validate(await service.get(principal), from_attributes=True)


@router.put("/meta-write-control", response_model=ControlOut)
async def set_control(
    body: ControlBody,
    request: Request,
    principal: Annotated[Principal, Depends(require_platform_admin)],
    service: Annotated[AdminControls, Depends(get_admin_controls)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ControlOut:
    state: ControlState = await service.set(
        principal=principal,
        disabled=body.disabled,
        expected_version=body.expected_version,
        request_id=UUID(request.state.request_id),
        now=datetime.now(UTC),
    )
    await session.commit()
    return ControlOut.model_validate(state, from_attributes=True)
