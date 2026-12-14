"""Seller-scoped PostgreSQL advice ledger and atomic diagnosis reservations.

Owns SQL, daily accounting and finalization guards, never LLM/external actions
or implicit commits. Application owns transactions; PostgreSQL integration tests
verify concurrent replay, reservations and tenant constraints.
"""

import json
from datetime import UTC, datetime, time, timedelta
from hashlib import sha256
from uuid import UUID, uuid4

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from marketing_ai.ai.analysis_schemas import CampaignDiagnosis
from marketing_ai.application.recommendations.contracts import AnalysisLimits, AnalysisRun
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.diagnosis import CampaignDiagnosisFacts
from marketing_ai.infrastructure.database.models.campaigns import CampaignDraftModel as Draft
from marketing_ai.infrastructure.database.models.executions import (
    CampaignExecutionModel as Execution,
)
from marketing_ai.infrastructure.database.models.performance import (
    CampaignPerformanceSnapshotModel as Performance,
)
from marketing_ai.infrastructure.database.models.recommendations import (
    CampaignRecommendationModel as Recommendation,
)


def record(row: Recommendation) -> AnalysisRun:
    diagnosis = (
        None
        if row.diagnosis is None
        else CampaignDiagnosis.model_validate_json(json.dumps(row.diagnosis))
    )
    return AnalysisRun(
        row.run_id,
        row.seller_id,
        row.campaign_id,
        row.actor_id,
        row.request_digest,
        row.status,
        row.requested_at,
        row.expires_at,
        row.reserved_cost_centimes,
        row.prompt_version,
        diagnosis,
        row.evidence_digest,
        tuple(row.model_versions),
        row.input_tokens,
        row.output_tokens,
        row.cost_centimes,
        row.failure_code,
        row.evidence_snapshot,
    )


class CampaignRecommendationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def campaign_facts(
        self, *, seller_id: UUID, campaign_id: UUID
    ) -> CampaignDiagnosisFacts | None:
        draft = await self.session.scalar(
            select(Draft)
            .where(Draft.seller_id == seller_id, Draft.draft_id == campaign_id)
            .execution_options(populate_existing=True)
        )
        if draft is None:
            return None
        execution = await self.session.scalar(
            select(Execution)
            .where(Execution.seller_id == seller_id, Execution.draft_id == campaign_id)
            .order_by(Execution.updated_at.desc(), Execution.execution_id.desc())
            .limit(1)
            .execution_options(populate_existing=True)
        )
        published = (
            execution is not None
            and execution.status == "PUBLISHED"
            and execution.failure_code is None
            and execution.external_status in {"ACTIVE", "PAUSED"}
        )
        external = None if execution is None else execution.external_campaign_id
        # First verified observation proves existence at that instant. Publication
        # request time would overstate age after delayed/reconciled external creation.
        first_observed = (
            None
            if not published
            else await self.session.scalar(
                select(func.min(Performance.observed_at)).where(
                    Performance.seller_id == seller_id,
                    Performance.campaign_id == campaign_id,
                    Performance.external_campaign_id == external,
                    Performance.external_account_id == draft.ad_account_id,
                )
            )
        )
        fingerprint = sha256(
            json.dumps(
                {
                    "campaign_id": str(campaign_id),
                    "version": draft.version,
                    "draft_updated": draft.updated_at.isoformat(),
                    "execution_id": None if execution is None else str(execution.execution_id),
                    "execution_updated": None
                    if execution is None
                    else execution.updated_at.isoformat(),
                    "status": None if execution is None else execution.status,
                    "external_status": None if execution is None else execution.external_status,
                    "external_id": external,
                },
                sort_keys=True,
            ).encode()
        ).hexdigest()
        return CampaignDiagnosisFacts(
            seller_id,
            campaign_id,
            draft.product_id,
            first_observed,
            None if execution is None else execution.external_status,
            published,
            fingerprint,
        )

    async def by_key(self, *, seller_id: UUID, key: str) -> AnalysisRun | None:
        row = await self.session.scalar(
            select(Recommendation)
            .where(Recommendation.seller_id == seller_id, Recommendation.idempotency_key == key)
            .execution_options(populate_existing=True)
        )
        return None if row is None else record(row)

    async def reserve(
        self,
        *,
        seller_id: UUID,
        campaign_id: UUID,
        actor_id: UUID,
        key: str,
        digest: str,
        evidence_digest: str,
        evidence_snapshot: dict[str, object],
        now: datetime,
        limits: AnalysisLimits,
        prompt_version: str,
    ) -> tuple[AnalysisRun, bool]:
        lock = int.from_bytes(
            sha256(b"p17-analysis:" + seller_id.bytes).digest()[:8], "big", signed=True
        )
        await self.session.execute(select(func.pg_advisory_xact_lock(lock)))
        existing = await self.by_key(seller_id=seller_id, key=key)
        if existing is not None:
            return existing, False
        if await self.campaign_facts(seller_id=seller_id, campaign_id=campaign_id) is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        start = datetime.combine(now.astimezone(UTC).date(), time.min, UTC)
        end = start + timedelta(days=1)
        count, cost = (
            await self.session.execute(
                select(
                    func.count(),
                    func.coalesce(
                        func.sum(
                            case(
                                (
                                    Recommendation.status == "RUNNING",
                                    Recommendation.reserved_cost_centimes,
                                ),
                                else_=Recommendation.cost_centimes,
                            )
                        ),
                        0,
                    ),
                ).where(
                    Recommendation.seller_id == seller_id,
                    Recommendation.requested_at >= start,
                    Recommendation.requested_at < end,
                )
            )
        ).one()
        # Include already-persisted P10 usage; this does not rewrite its legacy
        # reservation behavior or assert a hard provider billing guarantee.
        proposal_count, proposal_cost = (
            await self.session.execute(
                select(
                    func.count(), func.coalesce(func.sum(Draft.ai_estimated_cost_centimes), 0)
                ).where(
                    Draft.seller_id == seller_id,
                    Draft.ai_generated_at >= start,
                    Draft.ai_generated_at < end,
                )
            )
        ).one()
        # PostgreSQL SUM(bigint) returns NUMERIC. Convert the exact integral
        # totals before arithmetic so Decimal context cannot round money and
        # newly reserved records retain the integer-centime contract.
        count, cost = int(count), int(cost)
        proposal_count, proposal_cost = int(proposal_count), int(proposal_cost)
        if count + proposal_count >= limits.maximum_runs_per_day:
            raise ApplicationError(ErrorCode.RATE_LIMITED)
        remaining = limits.maximum_cost_centimes_per_day - cost - proposal_cost
        if remaining <= 0:
            raise ApplicationError(ErrorCode.AI_BUDGET_EXCEEDED)
        row = Recommendation(
            run_id=uuid4(),
            seller_id=seller_id,
            campaign_id=campaign_id,
            actor_id=actor_id,
            idempotency_key=key,
            request_digest=digest,
            evidence_digest=evidence_digest,
            evidence_snapshot=evidence_snapshot,
            status="RUNNING",
            requested_at=now,
            expires_at=now + timedelta(hours=limits.idempotency_ttl_hours),
            reserved_cost_centimes=remaining,
            prompt_version=prompt_version,
            cost_centimes=0,
            input_tokens=0,
            output_tokens=0,
            model_versions=[],
            cost_is_uncertain=False,
        )
        self.session.add(row)
        await self.session.flush()
        return record(row), True

    async def finish(
        self,
        *,
        run: AnalysisRun,
        diagnosis: CampaignDiagnosis | None,
        input_tokens: int,
        output_tokens: int,
        cost_centimes: int,
        model_versions: tuple[str, ...],
        failure_code: str | None,
        cost_is_uncertain: bool = False,
    ) -> AnalysisRun:
        row = await self.session.scalar(
            select(Recommendation)
            .where(
                Recommendation.seller_id == run.seller_id,
                Recommendation.campaign_id == run.campaign_id,
                Recommendation.run_id == run.run_id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if row is None or row.status != "RUNNING" or row.request_digest != run.request_digest:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        if (
            any(
                type(value) is not int or value < 0
                for value in (input_tokens, output_tokens, cost_centimes)
            )
            or cost_centimes > row.reserved_cost_centimes
            or (diagnosis is None) != (failure_code is not None)
            or failure_code is not None
            and failure_code not in {code.value for code in ErrorCode}
        ):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        row.diagnosis = None if diagnosis is None else diagnosis.model_dump(mode="json")
        row.status = (
            "FAILED"
            if diagnosis is None
            else "INSUFFICIENT_DATA"
            if diagnosis.status == "INSUFFICIENT_DATA"
            else "COMPLETED"
        )
        row.input_tokens, row.output_tokens, row.cost_centimes = (
            input_tokens,
            output_tokens,
            cost_centimes,
        )
        row.model_versions, row.failure_code, row.cost_is_uncertain = (
            list(model_versions),
            failure_code,
            cost_is_uncertain,
        )
        row.completed_at = datetime.now(UTC)
        await self.session.flush()
        return record(row)

    async def list(
        self, *, seller_id: UUID, campaign_id: UUID, cursor: UUID | None, limit: int
    ) -> tuple[AnalysisRun, ...]:
        if (
            cursor is not None
            and await self.session.scalar(
                select(Recommendation.run_id).where(
                    Recommendation.seller_id == seller_id,
                    Recommendation.campaign_id == campaign_id,
                    Recommendation.run_id == cursor,
                    Recommendation.status.in_(("COMPLETED", "INSUFFICIENT_DATA")),
                )
            )
            is None
        ):
            return ()
        query = (
            select(Recommendation)
            .where(
                Recommendation.seller_id == seller_id,
                Recommendation.campaign_id == campaign_id,
                Recommendation.status.in_(("COMPLETED", "INSUFFICIENT_DATA")),
            )
            .order_by(Recommendation.run_id)
            .limit(limit)
        )
        if cursor is not None:
            query = query.where(Recommendation.run_id > cursor)
        return tuple(record(row) for row in (await self.session.scalars(query)).all())
