"""Compose health and tenant-scoped lifecycle routes."""

from fastapi import APIRouter

from marketing_ai.api.v1.admin import router as admin_router
from marketing_ai.api.v1.analytics import router as analytics_router
from marketing_ai.api.v1.assistant import router as assistant_router
from marketing_ai.api.v1.campaign_proposals import router as campaign_proposals_router
from marketing_ai.api.v1.campaigns import router as campaigns_router
from marketing_ai.api.v1.health import router as health_router
from marketing_ai.api.v1.meta_connections import router as meta_connections_router
from marketing_ai.api.v1.notifications import router as notifications_router
from marketing_ai.api.v1.recommendations import router as recommendations_router

router = APIRouter()
router.include_router(health_router)
router.include_router(meta_connections_router)
router.include_router(campaign_proposals_router)
router.include_router(campaigns_router)
router.include_router(analytics_router)
router.include_router(recommendations_router)

router.include_router(assistant_router)
router.include_router(admin_router)
router.include_router(notifications_router)
