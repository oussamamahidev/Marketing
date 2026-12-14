"""Dependency-free liveness; bounded readiness includes PostgreSQL from lifespan."""

import asyncio
import logging
from time import perf_counter
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from marketing_ai.api.dependencies import ReadinessProbe, get_readiness_probes
from marketing_ai.core.errors import ApplicationError, ErrorCode

router = APIRouter(prefix="/health", tags=["health"])
logger = logging.getLogger(__name__)


class HealthResponse(BaseModel):
    status: Literal["alive", "ready", "degraded"]
    background: Literal["available", "unavailable"] | None = None


@router.get("/live", response_model=HealthResponse, response_model_exclude_none=True)
async def live() -> HealthResponse:
    return HealthResponse(status="alive")


async def run_probe(probe: ReadinessProbe) -> bool:
    started = perf_counter()
    try:
        async with asyncio.timeout(probe.timeout_seconds):
            result = await probe.check()
            if type(result) is not bool or not result:
                raise ValueError("Invalid or unsuccessful readiness result")
    except Exception:
        logger.warning(
            "readiness_check_failed", extra={"duration_ms": (perf_counter() - started) * 1000}
        )
        return False
    logger.info(
        "readiness_check_complete", extra={"duration_ms": (perf_counter() - started) * 1000}
    )
    return True


@router.get("/ready", response_model=HealthResponse, response_model_exclude_none=True)
async def ready(
    probes: Annotated[tuple[ReadinessProbe, ...], Depends(get_readiness_probes)],
) -> HealthResponse:
    results = await asyncio.gather(*(run_probe(probe) for probe in probes))
    if any(
        not result for probe, result in zip(probes, results, strict=True) if probe.name != "redis"
    ):
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)
    background = next(
        (result for probe, result in zip(probes, results, strict=True) if probe.name == "redis"),
        None,
    )
    if background is False:
        return HealthResponse(status="degraded", background="unavailable")
    return HealthResponse(status="ready", background="available" if background else None)
