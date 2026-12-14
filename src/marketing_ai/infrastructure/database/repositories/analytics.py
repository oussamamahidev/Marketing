"""Scoped batched analytics reads and idempotent commerce observations.

Owns SQL normalization, latest-per-day selection, indexes/identity use and bounded
pruning; never commits or guesses attribution. Depends on application contracts
and database models. Used by API/workers, tested with real PostgreSQL.
"""

from dataclasses import asdict
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import Select, delete, func, select, tuple_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.application.analytics.commerce import CommerceBatch, validate_batch
from marketing_ai.application.analytics.metrics import (
    AnalyticsCampaign,
    AnalyticsEvidence,
    AnalyticsWindow,
    CommerceObservation,
    PerformanceObservation,
)
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.analytics import CommerceDay
from marketing_ai.infrastructure.database.models.analytics import (
    CampaignCommerceSnapshotModel as Commerce,
)
from marketing_ai.infrastructure.database.models.campaigns import CampaignDraftModel as Draft
from marketing_ai.infrastructure.database.models.executions import (
    CampaignExecutionModel as Execution,
)
from marketing_ai.infrastructure.database.models.performance import (
    CampaignPerformanceSnapshotModel as Performance,
)


class CampaignAnalyticsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @staticmethod
    def _campaigns() -> Select[tuple[Draft, str | None]]:
        latest = (
            select(Execution.execution_id)
            .where(Execution.seller_id == Draft.seller_id, Execution.draft_id == Draft.draft_id)
            .order_by(Execution.updated_at.desc(), Execution.execution_id.desc())
            .limit(1)
            .correlate(Draft)
            .scalar_subquery()
        )
        return (
            select(Draft, Execution.external_campaign_id)
            .outerjoin(Execution, Execution.execution_id == latest)
            .execution_options(populate_existing=True)
        )

    async def get_campaign(self, *, seller_id: UUID, campaign_id: UUID) -> AnalyticsCampaign | None:
        row = (
            await self.session.execute(
                self._campaigns().where(Draft.seller_id == seller_id, Draft.draft_id == campaign_id)
            )
        ).first()
        return (
            None
            if row is None
            else AnalyticsCampaign(
                seller_id, row[0].draft_id, row[0].product_id, row[0].ad_account_id, row[1]
            )
        )

    async def list_campaigns(
        self, *, seller_id: UUID, cursor: UUID | None, limit: int
    ) -> tuple[AnalyticsCampaign, ...]:
        if (
            cursor is not None
            and await self.get_campaign(seller_id=seller_id, campaign_id=cursor) is None
        ):
            return ()
        statement = (
            self._campaigns()
            .where(Draft.seller_id == seller_id)
            .order_by(Draft.draft_id)
            .limit(limit)
        )
        if cursor is not None:
            statement = statement.where(Draft.draft_id > cursor)
        return tuple(
            AnalyticsCampaign(
                seller_id, row[0].draft_id, row[0].product_id, row[0].ad_account_id, row[1]
            )
            for row in (await self.session.execute(statement)).all()
        )

    async def load_observations(
        self,
        *,
        seller_id: UUID,
        campaigns: tuple[AnalyticsCampaign, ...],
        window: AnalyticsWindow,
        now: datetime,
    ) -> AnalyticsEvidence:
        if any(row.seller_id != seller_id for row in campaigns):
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        bindings = [
            (row.campaign_id, row.external_account_id, row.external_campaign_id)
            for row in campaigns
            if row.external_campaign_id
        ]
        if not bindings:
            return AnalyticsEvidence((), ())
        performance_query = (
            select(Performance)
            .where(
                Performance.seller_id == seller_id,
                tuple_(
                    Performance.campaign_id,
                    Performance.external_account_id,
                    Performance.external_campaign_id,
                ).in_(bindings),
                Performance.date_start >= window.date_start,
                Performance.date_start < window.date_end,
                Performance.date_start == Performance.date_end,
                Performance.observed_at <= now,
            )
            .distinct(Performance.campaign_id, Performance.date_start)
            .order_by(
                Performance.campaign_id,
                Performance.date_start,
                Performance.observed_at.desc(),
                Performance.time_bucket.desc(),
                Performance.snapshot_id.desc(),
            )
        )
        performance = tuple(
            PerformanceObservation(
                row.campaign_id,
                row.date_start,
                row.observed_at,
                row.spend_centimes,
                row.impressions,
                row.clicks,
                row.purchase_value_centimes,
                row.purchases,
                row.reporting_timezone,
            )
            for row in (await self.session.scalars(performance_query)).all()
        )
        commerce_query = (
            select(Commerce)
            .where(
                Commerce.seller_id == seller_id,
                tuple_(Commerce.campaign_id, Commerce.external_campaign_id).in_(
                    [(row[0], row[2]) for row in bindings]
                ),
                Commerce.cohort_date >= window.date_start,
                Commerce.cohort_date < window.date_end,
                Commerce.observed_at <= now,
            )
            .distinct(Commerce.campaign_id, Commerce.cohort_date)
            .order_by(
                Commerce.campaign_id,
                Commerce.cohort_date,
                Commerce.observed_at.desc(),
                Commerce.time_bucket.desc(),
                Commerce.snapshot_id.desc(),
            )
        )
        commerce = tuple(
            CommerceObservation(
                row.campaign_id,
                CommerceDay(
                    row.cohort_date,
                    row.placed,
                    row.confirmed,
                    row.shipped,
                    row.delivered,
                    row.cancelled,
                    row.returned,
                    row.pending,
                    row.confirmation_eligible,
                    row.delivery_attempted,
                    row.delivered_revenue_centimes,
                    row.returned_revenue_centimes,
                    row.cogs_centimes,
                    row.complete,
                ),
                row.observed_at,
                row.currency,
                row.attribution_rule_version,
                row.attribution_window_days,
                row.source_version,
                row.configuration_version,
                row.delivery_cost_per_order_centimes,
            )
            for row in (await self.session.scalars(commerce_query)).all()
        )
        return AnalyticsEvidence(performance, commerce)

    async def commerce_exists(
        self, *, seller_id: UUID, campaign_id: UUID, bucket: datetime, window: AnalyticsWindow
    ) -> bool:
        count = await self.session.scalar(
            select(func.count())
            .select_from(Commerce)
            .where(
                Commerce.seller_id == seller_id,
                Commerce.campaign_id == campaign_id,
                Commerce.time_bucket == bucket,
                Commerce.cohort_date >= window.date_start,
                Commerce.cohort_date < window.date_end,
            )
        )
        return count == len(window.dates())

    async def store_commerce(
        self,
        *,
        campaign: AnalyticsCampaign,
        batch: CommerceBatch,
        bucket: datetime,
        delivery_cost_per_order_centimes: int,
        configuration_version: str,
    ) -> None:
        validate_batch(
            batch,
            campaign=campaign,
            window=batch.window,
            now=batch.observed_at,
            attribution_window_days=batch.attribution_window_days,
        )
        # Cooperating publication paths lock this parent too. No external call
        # occurs while this store holds the lock; binding and batch commit agree.
        await self.session.scalar(
            select(Draft.draft_id)
            .where(Draft.seller_id == campaign.seller_id, Draft.draft_id == campaign.campaign_id)
            .with_for_update()
        )
        if (
            await self.get_campaign(seller_id=campaign.seller_id, campaign_id=campaign.campaign_id)
            != campaign
        ):
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        values = [
            asdict(day)
            | dict(
                seller_id=campaign.seller_id,
                campaign_id=campaign.campaign_id,
                external_campaign_id=campaign.external_campaign_id,
                time_bucket=bucket,
                observed_at=batch.observed_at,
                currency=batch.currency,
                attribution_rule_version=batch.attribution_rule_version,
                attribution_window_days=batch.attribution_window_days,
                source_version=batch.source_version,
                configuration_version=configuration_version,
                delivery_cost_per_order_centimes=delivery_cost_per_order_centimes,
            )
            for day in batch.days
        ]
        if values:
            await self.session.execute(
                insert(Commerce)
                .values(values)
                .on_conflict_do_nothing(constraint="seller_campaign_cohort_bucket")
            )

    async def prune(self, *, now: datetime, retention_days: int, limit: int) -> None:
        ids = (
            select(Commerce.snapshot_id)
            .where(Commerce.time_bucket < now - timedelta(days=retention_days))
            .order_by(Commerce.time_bucket, Commerce.snapshot_id)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        await self.session.execute(delete(Commerce).where(Commerce.snapshot_id.in_(ids)))
