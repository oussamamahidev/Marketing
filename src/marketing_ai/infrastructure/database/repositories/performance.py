"""Persist tenant-scoped observations and scan bounded IDs for a trusted scheduler.

No implicit commits; application composition owns transactions. A global worker
scan returns IDs only; every target/read/write is then revalidated in its seller.
"""

from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import Select, delete, exists, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.application.campaigns.sync_performance import SyncTarget
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.meta_gateway import MetaCampaignInsights
from marketing_ai.infrastructure.database.models.campaigns import CampaignDraftModel as Draft
from marketing_ai.infrastructure.database.models.executions import (
    CampaignExecutionModel as Execution,
)
from marketing_ai.infrastructure.database.models.performance import (
    CampaignPerformanceSnapshotModel as Snapshot,
)


class CampaignPerformanceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @staticmethod
    def _targets() -> Select[tuple[Draft, Execution]]:
        newest = (
            select(Execution.execution_id)
            .where(Execution.seller_id == Draft.seller_id, Execution.draft_id == Draft.draft_id)
            .order_by(Execution.updated_at.desc(), Execution.execution_id.desc())
            .limit(1)
            .correlate(Draft)
            .scalar_subquery()
        )
        return (
            select(Draft, Execution)
            .execution_options(populate_existing=True)
            .join(Execution, Execution.execution_id == newest)
            .where(
                Draft.status == "PUBLISHED",
                Execution.status == "PUBLISHED",
                Execution.external_campaign_id.is_not(None),
            )
        )

    async def scan(self, *, after_id: UUID | None, limit: int) -> tuple[SyncTarget, ...]:
        statement = self._targets().order_by(Draft.draft_id).limit(limit)
        if after_id is not None:
            statement = statement.where(Draft.draft_id > after_id)
        rows = (await self.session.execute(statement)).all()
        return tuple(
            SyncTarget(d.seller_id, d.draft_id, d.ad_account_id, e.external_campaign_id)
            for d, e in rows
        )

    async def get_target(self, *, seller_id: UUID, campaign_id: UUID) -> SyncTarget | None:
        row = (
            await self.session.execute(
                self._targets().where(Draft.seller_id == seller_id, Draft.draft_id == campaign_id)
            )
        ).first()
        if row is None:
            return None
        draft, execution = row
        return SyncTarget(
            seller_id, campaign_id, draft.ad_account_id, execution.external_campaign_id
        )

    async def exists(self, *, seller_id: UUID, campaign_id: UUID, bucket: datetime) -> bool:
        return bool(
            await self.session.scalar(
                select(
                    exists().where(
                        Snapshot.seller_id == seller_id,
                        Snapshot.campaign_id == campaign_id,
                        Snapshot.time_bucket == bucket,
                    )
                )
            )
        )

    async def store(
        self,
        *,
        target: SyncTarget,
        bucket: datetime,
        observed_at: datetime,
        insights: MetaCampaignInsights,
    ) -> bool:
        # Prevent storing a response against a replaced/removed external binding.
        if (
            await self.get_target(seller_id=target.seller_id, campaign_id=target.campaign_id)
            != target
        ):
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        statement = (
            insert(Snapshot)
            .values(
                seller_id=target.seller_id,
                campaign_id=target.campaign_id,
                external_account_id=target.external_account_id,
                external_campaign_id=target.external_campaign_id,
                time_bucket=bucket,
                observed_at=observed_at,
                date_start=insights.date_start,
                date_end=insights.date_end,
                spend_centimes=insights.spend_centimes,
                impressions=insights.impressions,
                clicks=insights.clicks,
                purchase_value_centimes=insights.purchase_value_centimes,
                purchases=insights.purchases,
                reporting_timezone=insights.reporting_timezone,
            )
            .on_conflict_do_nothing(constraint="seller_campaign_bucket")
            .returning(Snapshot.snapshot_id)
        )
        return (await self.session.scalar(statement)) is not None

    async def prune(self, *, now: datetime, retention_days: int, limit: int) -> None:
        ids = (
            select(Snapshot.snapshot_id)
            .where(Snapshot.time_bucket < now - timedelta(days=retention_days))
            .order_by(Snapshot.time_bucket, Snapshot.snapshot_id)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        await self.session.execute(delete(Snapshot).where(Snapshot.snapshot_id.in_(ids)))
