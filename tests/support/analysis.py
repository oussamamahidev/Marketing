"""Synthetic diagnosis evidence/provider/ledger; never production composition."""

import asyncio
import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from typing import Any
from uuid import UUID, uuid4

from marketing_ai.api.v1.recommendations import analysis_policy
from marketing_ai.application.analytics.metrics import AnalyticsWindow
from marketing_ai.application.recommendations.contracts import AnalysisLimits, AnalysisRun
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.analytics import Metric, MetricStatus
from marketing_ai.domain.advertising.diagnosis import (
    CampaignDiagnosisFacts,
    DiagnosisContext,
)
from marketing_ai.infrastructure.llm.provider import (
    LlmFailure,
    LlmProviderError,
    LlmRequest,
    LlmResponse,
)


def context(
    settings: Settings,
    case: str = "good",
    *,
    seller_id: UUID | None = None,
    campaign_id: UUID | None = None,
    now: datetime | None = None,
) -> DiagnosisContext:
    now = now or datetime.now(UTC)
    policy = analysis_policy(settings)
    facts = CampaignDiagnosisFacts(
        seller_id or uuid4(),
        campaign_id or uuid4(),
        uuid4(),
        now - timedelta(days=settings.MIN_DAYS_BEFORE_PERFORMANCE_JUDGEMENT + 1),
        "ACTIVE",
        True,
        "synthetic-binding-v1",
    )
    values = {
        "campaign.age_days": Metric(settings.MIN_DAYS_BEFORE_PERFORMANCE_JUDGEMENT + 1, "days"),
        "metrics.meta_roas": Metric(Fraction(1), "ratio"),
        "metrics.delivered_order_roas": Metric(Fraction(3), "ratio"),
        "metrics.breakeven_delivered_roas": Metric(Fraction(2), "ratio", MetricStatus.ESTIMATED),
        "metrics.estimated_contribution_centimes": Metric(
            100_000, "centimes", MetricStatus.ESTIMATED
        ),
        "metrics.return_rate_pct": Metric(Fraction(0), "percent"),
        "metrics.cancellation_rate_pct": Metric(Fraction(0), "percent"),
        "stock.available_units": Metric(policy.minimum_stock, "units"),
        "product.gross_margin_pct": Metric(policy.minimum_margin_pct, "percent"),
        "budget.current_centimes": Metric(None, "centimes"),
        "budget.seller_active_centimes": Metric(None, "centimes"),
        "policy.stock_pause_floor": Metric(policy.stock_pause_floor, "units"),
        "policy.minimum_margin_pct": Metric(policy.minimum_margin_pct, "percent"),
        "policy.maximum_return_pct": Metric(policy.maximum_return_pct, "percent"),
        "policy.maximum_cancellation_pct": Metric(policy.maximum_cancellation_pct, "percent"),
    }
    if case == "stock_risk":
        values["stock.available_units"] = Metric(policy.stock_pause_floor, "units")
    if case == "high_return":
        values["metrics.return_rate_pct"] = Metric(policy.maximum_return_pct + 1, "percent")
    if case in {"bad", "contradictory"}:
        values["metrics.estimated_contribution_centimes"] = Metric(
            -100_000, "centimes", MetricStatus.ESTIMATED
        )
    if case == "contradictory":
        values["metrics.meta_roas"] = Metric(Fraction(90), "ratio")
    if case == "young":
        facts = replace(
            facts,
            published_at=now - timedelta(days=settings.MIN_DAYS_BEFORE_PERFORMANCE_JUDGEMENT - 1),
        )
    return DiagnosisContext(
        facts,
        (now.date() - timedelta(days=1)).isoformat(),
        now.date().isoformat(),
        now,
        tuple(values.items()),
        case != "insufficient",
        ("synthetic-orders-v1", "synthetic-config-v1"),
    )


def payload(prompt: dict[str, Any], *, kind: str | None = None) -> dict[str, Any]:
    by_id = {item["id"]: item for item in prompt["evidence"]}
    required = prompt["required_evidence_ids"]
    signal = prompt["signal"]
    choices = prompt["allowed_recommendation_types"]
    kind = kind or (
        "MONITOR"
        if "MONITOR" in choices
        else "REVIEW_INVENTORY"
        if "REVIEW_INVENTORY" in choices
        else "REVIEW_FULFILLMENT"
    )
    refs = [by_id[key] for key in required]
    return {
        "status": "READY",
        "signal": signal,
        "summary": prompt["summary"],
        "evidence": refs,
        "likely_causes": [
            {"signal": signal, "statement": prompt["cause_statement"], "evidence_ids": required}
        ],
        "recommendations": [
            {
                "type": kind,
                "suggested_change": None,
                "evidence": refs,
                "confidence": "MODERATE",
                "caveats": prompt["caveats"],
                "requires_approval": kind == "PAUSE",
            }
        ],
        "confidence": "MODERATE",
        "caveats": prompt["caveats"],
    }


class Provider:
    def __init__(self) -> None:
        self.requests: list[LlmRequest] = []
        self.raw: str | None = None
        self.failure: LlmFailure | None = None
        self.cost = 1

    async def generate(self, request: LlmRequest) -> LlmResponse:
        self.requests.append(request)
        if self.failure:
            raise LlmProviderError(self.failure)
        output = (
            self.raw
            if self.raw is not None
            else json.dumps(payload(json.loads(request.user_prompt)))
        )
        return LlmResponse(
            output,
            min(100, request.max_input_tokens),
            min(100, request.max_output_tokens),
            self.cost,
            "synthetic-analysis-model-v1",
        )


class MemoryRecommendations:
    def __init__(self, value: DiagnosisContext) -> None:
        self.context = value
        self.runs: dict[tuple[UUID, str], AnalysisRun] = {}
        self.lock = asyncio.Lock()
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1

    async def rollback(self) -> None:
        return None

    async def campaign_facts(
        self, *, seller_id: UUID, campaign_id: UUID
    ) -> CampaignDiagnosisFacts | None:
        facts = self.context.campaign
        return facts if (seller_id, campaign_id) == (facts.seller_id, facts.campaign_id) else None

    async def load(
        self, *, seller_id: UUID, campaign_id: UUID, window: AnalyticsWindow, now: datetime
    ) -> DiagnosisContext:
        assert (seller_id, campaign_id) == (
            self.context.campaign.seller_id,
            self.context.campaign.campaign_id,
        )
        del window, now
        return self.context

    async def by_key(self, *, seller_id: UUID, key: str) -> AnalysisRun | None:
        return self.runs.get((seller_id, key))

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
        async with self.lock:
            existing = self.runs.get((seller_id, key))
            if existing:
                return existing, False
            values = [
                row
                for row in self.runs.values()
                if row.seller_id == seller_id and row.requested_at.date() == now.date()
            ]
            if len(values) >= limits.maximum_runs_per_day:
                raise ApplicationError(ErrorCode.RATE_LIMITED)
            spent = sum(
                row.reserved_cost_centimes if row.status == "RUNNING" else row.cost_centimes
                for row in values
            )
            remaining = limits.maximum_cost_centimes_per_day - spent
            if remaining <= 0:
                raise ApplicationError(ErrorCode.AI_BUDGET_EXCEEDED)
            run = AnalysisRun(
                uuid4(),
                seller_id,
                campaign_id,
                actor_id,
                digest,
                "RUNNING",
                now,
                now + timedelta(hours=limits.idempotency_ttl_hours),
                remaining,
                prompt_version,
                evidence_digest=evidence_digest,
                evidence_snapshot=evidence_snapshot,
            )
            self.runs[(seller_id, key)] = run
            return run, True

    async def finish(
        self,
        *,
        run: AnalysisRun,
        diagnosis: Any,
        input_tokens: int,
        output_tokens: int,
        cost_centimes: int,
        model_versions: tuple[str, ...],
        failure_code: str | None,
        cost_is_uncertain: bool = False,
    ) -> AnalysisRun:
        del cost_is_uncertain
        key = next(key for key, value in self.runs.items() if value.run_id == run.run_id)
        assert self.runs[key].status == "RUNNING"
        result = replace(
            run,
            status="FAILED"
            if diagnosis is None
            else "INSUFFICIENT_DATA"
            if diagnosis.status == "INSUFFICIENT_DATA"
            else "COMPLETED",
            diagnosis=diagnosis,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_centimes=cost_centimes,
            model_versions=model_versions,
            failure_code=failure_code,
        )
        self.runs[key] = result
        return result

    async def list(
        self, *, seller_id: UUID, campaign_id: UUID, cursor: UUID | None, limit: int
    ) -> tuple[AnalysisRun, ...]:
        owned = sorted(
            (
                row
                for row in self.runs.values()
                if row.seller_id == seller_id
                and row.campaign_id == campaign_id
                and row.status in {"COMPLETED", "INSUFFICIENT_DATA"}
            ),
            key=lambda row: row.run_id,
        )
        if cursor is not None and not any(row.run_id == cursor for row in owned):
            return ()
        return tuple(row for row in owned if cursor is None or row.run_id > cursor)[:limit]
