"""Coordinate authorized, idempotent advisory diagnosis and durable AI usage.

Owns explicit reservation/finalization transactions around the bounded graph,
not HTTP, SQL or campaign writes. Used by the recommendation API; tested with
typed doubles and real PostgreSQL for concurrency and failure durability.
"""

import asyncio
import json
import logging
from datetime import datetime
from hashlib import sha256
from uuid import UUID

from marketing_ai.ai.graphs.campaign_analysis import CampaignAnalysisGraph
from marketing_ai.ai.nodes.analyze_performance import PROMPT_VERSION
from marketing_ai.application.analytics.metrics import AnalyticsLimits, AnalyticsWindow
from marketing_ai.application.recommendations.contracts import (
    AnalysisContextReader,
    AnalysisLimits,
    AnalysisRun,
    AnalysisTransaction,
    RecommendationRepository,
)
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.core.telemetry import traced

logger = logging.getLogger(__name__)


class AnalyzeCampaign:
    def __init__(
        self,
        *,
        repository: RecommendationRepository,
        context: AnalysisContextReader,
        transaction: AnalysisTransaction,
        graph: CampaignAnalysisGraph,
        limits: AnalysisLimits,
        window_limits: AnalyticsLimits,
    ) -> None:
        self.repository, self.context, self.transaction, self.graph, self.limits = (
            repository,
            context,
            transaction,
            graph,
            limits,
        )

        self.window_limits = window_limits

    @traced("application.analyze")
    async def execute(
        self,
        *,
        seller_id: UUID,
        actor_id: UUID,
        campaign_id: UUID,
        window: AnalyticsWindow,
        idempotency_key: str,
        now: datetime,
    ) -> tuple[AnalysisRun, bool]:
        if (
            not all(isinstance(value, UUID) for value in (seller_id, actor_id, campaign_id))
            or not isinstance(idempotency_key, str)
            or not idempotency_key.strip()
            or len(idempotency_key) > 255
            or now.tzinfo is None
        ):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        window.validate(self.window_limits, now)
        facts = await self.repository.campaign_facts(seller_id=seller_id, campaign_id=campaign_id)
        if facts is None or facts.seller_id != seller_id or facts.campaign_id != campaign_id:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        digest = sha256(
            json.dumps(
                {
                    "campaign_id": str(campaign_id),
                    "date_start": str(window.date_start),
                    "date_end": str(window.date_end),
                    "prompt_version": PROMPT_VERSION,
                },
                sort_keys=True,
            ).encode()
        ).hexdigest()
        existing = await self.repository.by_key(seller_id=seller_id, key=idempotency_key)
        if existing is not None:
            replayed = self.replay(existing, digest, now)
            logger.info("campaign_analysis_replayed")
            return replayed, False
        context = await self.context.load(
            seller_id=seller_id, campaign_id=campaign_id, window=window, now=now
        )
        if context.campaign.seller_id != seller_id or context.campaign.campaign_id != campaign_id:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        run, created = await self.repository.reserve(
            seller_id=seller_id,
            campaign_id=campaign_id,
            actor_id=actor_id,
            key=idempotency_key,
            digest=digest,
            evidence_digest=context.digest(),
            evidence_snapshot={
                "date_start": context.date_start,
                "date_end": context.date_end,
                "as_of": context.as_of.isoformat(),
                "evidence": list(context.canonical_evidence()),
                "provenance": list(context.provenance),
            },
            now=now,
            limits=self.limits,
            prompt_version=PROMPT_VERSION,
        )
        await self.transaction.commit()  # Reserve before any model call, releasing SQL locks.
        if not created:
            return self.replay(run, digest, now), False
        logger.info("campaign_analysis_reserved")
        try:
            result = await self.graph.run(
                context, reserved_cost_centimes=run.reserved_cost_centimes
            )
            current = await self.repository.campaign_facts(
                seller_id=seller_id, campaign_id=campaign_id
            )
            failure = result.error_code
            if failure is None and result.diagnosis is None:
                failure = ErrorCode.INVALID_AI_OUTPUT
            if current is None or current.fingerprint != context.campaign.fingerprint:
                failure = ErrorCode.STATE_CONFLICT
            cost = run.reserved_cost_centimes if result.uncertain_cost else result.cost_centimes
            final = await self.repository.finish(
                run=run,
                diagnosis=result.diagnosis if failure is None else None,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                cost_centimes=cost,
                model_versions=result.model_versions,
                failure_code=None if failure is None else failure.value,
                cost_is_uncertain=result.uncertain_cost,
            )
            await self.transaction.commit()
            if failure is not None:
                logger.warning("campaign_analysis_failed")
                raise ApplicationError(failure)
            logger.info("campaign_analysis_complete")
            return final, True
        except ApplicationError:
            raise
        except BaseException as error:
            # Unknown/cancelled provider work conservatively retains its full reservation.
            await self.transaction.rollback()

            async def fail() -> None:
                await self.repository.finish(
                    run=run,
                    diagnosis=None,
                    input_tokens=0,
                    output_tokens=0,
                    cost_centimes=run.reserved_cost_centimes,
                    model_versions=(),
                    failure_code=ErrorCode.DEPENDENCY_UNAVAILABLE.value,
                    cost_is_uncertain=True,
                )
                await self.transaction.commit()

            await asyncio.shield(fail())
            logger.warning(
                "campaign_analysis_cancelled"
                if isinstance(error, asyncio.CancelledError)
                else "campaign_analysis_failed"
            )
            raise

    @staticmethod
    def replay(run: AnalysisRun, digest: str, now: datetime) -> AnalysisRun:
        if run.request_digest != digest or run.expires_at <= now:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        if run.status == "FAILED":
            raise ApplicationError(
                ErrorCode(run.failure_code or ErrorCode.DEPENDENCY_UNAVAILABLE.value)
            )
        return run
