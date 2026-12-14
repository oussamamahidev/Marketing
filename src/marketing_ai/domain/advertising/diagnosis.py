"""Grounded diagnosis facts and advisory policy, independent of AI/HTTP/SQL.

Owns evidence semantics and permissible suggestions, never campaign mutation.
Used by analysis loading/validation; tested by diagnosis unit and AI evaluations.
"""

import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from fractions import Fraction
from hashlib import sha256
from uuid import UUID

from marketing_ai.domain.advertising.analytics import Metric, MetricStatus


class DiagnosisSignal(StrEnum):
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    STOCK_RISK = "STOCK_RISK"
    HIGH_RETURNS = "HIGH_RETURNS"
    HIGH_CANCELLATIONS = "HIGH_CANCELLATIONS"
    LOW_MARGIN = "LOW_MARGIN"
    MIXED_SIGNALS = "MIXED_SIGNALS"
    LOSS_MAKING = "LOSS_MAKING"
    POSITIVE_CONTRIBUTION = "POSITIVE_CONTRIBUTION"


class RecommendationType(StrEnum):
    MONITOR = "MONITOR"
    REVIEW_INVENTORY = "REVIEW_INVENTORY"
    REVIEW_FULFILLMENT = "REVIEW_FULFILLMENT"
    REVIEW_CREATIVE = "REVIEW_CREATIVE"
    PAUSE = "PAUSE"
    INCREASE_BUDGET = "INCREASE_BUDGET"
    REDUCE_BUDGET = "REDUCE_BUDGET"


class Confidence(StrEnum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"


SUMMARIES = {
    DiagnosisSignal.INSUFFICIENT_DATA: "Insufficient data for a grounded campaign diagnosis.",
    DiagnosisSignal.STOCK_RISK: "Measured stock is at or below the configured pause floor.",
    DiagnosisSignal.HIGH_RETURNS: "Measured return/refusal risk exceeds the configured limit.",
    DiagnosisSignal.HIGH_CANCELLATIONS: "Measured cancellation risk exceeds the configured limit.",
    DiagnosisSignal.LOW_MARGIN: "Measured product margin is below the configured minimum.",
    DiagnosisSignal.MIXED_SIGNALS: "Meta-reported results and delivered contribution point in different directions.",
    DiagnosisSignal.LOSS_MAKING: "Estimated delivered contribution after advertising is negative.",
    DiagnosisSignal.POSITIVE_CONTRIBUTION: "Estimated delivered contribution after advertising is nonnegative.",
}

CAUSES = {
    DiagnosisSignal.STOCK_RISK: "Limited measured stock constrains continued advertising.",
    DiagnosisSignal.HIGH_RETURNS: "Return/refusal outcomes warrant fulfillment review.",
    DiagnosisSignal.HIGH_CANCELLATIONS: "Cancellation outcomes warrant confirmation review.",
    DiagnosisSignal.LOW_MARGIN: "Low measured gross margin constrains available contribution.",
    DiagnosisSignal.MIXED_SIGNALS: "Provider attribution does not establish delivered profitability.",
    DiagnosisSignal.LOSS_MAKING: "Recognized revenue does not cover the measured and estimated costs.",
    DiagnosisSignal.POSITIVE_CONTRIBUTION: "Recognized revenue covers the measured and estimated costs in this cohort.",
}


@dataclass(frozen=True)
class DiagnosisPolicy:
    minimum_age_days: int
    minimum_budget_centimes: int
    maximum_budget_centimes: int
    seller_budget_ceiling_centimes: int
    maximum_increase_pct: Fraction
    minimum_hours_between_changes: int
    stock_pause_floor: int
    minimum_stock: int
    minimum_margin_pct: Fraction
    maximum_return_pct: Fraction
    maximum_cancellation_pct: Fraction

    def __post_init__(self) -> None:
        if (
            any(
                type(value) is not int
                for value in (
                    self.minimum_age_days,
                    self.minimum_budget_centimes,
                    self.maximum_budget_centimes,
                    self.seller_budget_ceiling_centimes,
                    self.minimum_hours_between_changes,
                    self.stock_pause_floor,
                    self.minimum_stock,
                )
            )
            or any(
                not isinstance(value, Fraction) or not 0 <= value <= 100
                for value in (
                    self.maximum_increase_pct,
                    self.minimum_margin_pct,
                    self.maximum_return_pct,
                    self.maximum_cancellation_pct,
                )
            )
            or self.minimum_age_days <= 0
            or self.minimum_budget_centimes <= 0
            or not self.minimum_budget_centimes
            <= self.maximum_budget_centimes
            <= self.seller_budget_ceiling_centimes
            or self.minimum_hours_between_changes <= 0
            or not 0 < self.maximum_increase_pct <= 100
            or not 0 <= self.stock_pause_floor < self.minimum_stock
        ):
            raise ValueError("Diagnosis policy requires configured, ordered limits")


@dataclass(frozen=True)
class CampaignDiagnosisFacts:
    seller_id: UUID
    campaign_id: UUID
    product_id: UUID
    published_at: datetime | None
    external_status: str | None
    published: bool
    fingerprint: str
    # A proposal budget alone is not a current provider budget. Unknown by default.
    current_budget_centimes: int | None = None
    seller_active_budget_centimes: int | None = None
    last_budget_change_at: datetime | None = None

    def __post_init__(self) -> None:
        if (
            not all(
                isinstance(value, UUID)
                for value in (self.seller_id, self.campaign_id, self.product_id)
            )
            or type(self.published) is not bool
            or self.external_status not in {None, "ACTIVE", "PAUSED", "UNKNOWN"}
            or any(
                value is not None and (not isinstance(value, datetime) or value.tzinfo is None)
                for value in (self.published_at, self.last_budget_change_at)
            )
            or any(
                value is not None and (type(value) is not int or value < 0)
                for value in (self.current_budget_centimes, self.seller_active_budget_centimes)
            )
        ):
            raise ValueError("Campaign diagnosis requires typed owned facts")


@dataclass(frozen=True)
class ProductDiagnosisFacts:
    seller_id: UUID
    product_id: UUID
    stock_units: int | None
    gross_margin_pct: Fraction | None

    def __post_init__(self) -> None:
        if self.stock_units is not None and (
            type(self.stock_units) is not int or self.stock_units < 0
        ):
            raise ValueError("Stock requires a measured nonnegative integer")
        if self.gross_margin_pct is not None and (
            not isinstance(self.gross_margin_pct, Fraction) or not 0 <= self.gross_margin_pct <= 100
        ):
            raise ValueError("Margin requires an exact measured percentage")


@dataclass(frozen=True)
class DiagnosisContext:
    campaign: CampaignDiagnosisFacts
    date_start: str
    date_end: str
    as_of: datetime
    evidence: tuple[tuple[str, Metric], ...]
    data_complete: bool
    provenance: tuple[str, ...]

    def __post_init__(self) -> None:
        units = {
            "campaign.age_days": "days",
            "stock.available_units": "units",
            "product.gross_margin_pct": "percent",
            "budget.current_centimes": "centimes",
            "budget.seller_active_centimes": "centimes",
            "policy.stock_pause_floor": "units",
            "policy.minimum_margin_pct": "percent",
            "policy.maximum_return_pct": "percent",
            "policy.maximum_cancellation_pct": "percent",
            "metrics.meta_roas": "ratio",
            "metrics.delivered_order_roas": "ratio",
            "metrics.breakeven_delivered_roas": "ratio",
            "metrics.estimated_contribution_centimes": "centimes",
            "metrics.return_rate_pct": "percent",
            "metrics.cancellation_rate_pct": "percent",
        }
        if (
            not isinstance(self.as_of, datetime)
            or self.as_of.tzinfo is None
            or type(self.data_complete) is not bool
            or len({key for key, _ in self.evidence}) != len(self.evidence)
            or any(
                key not in units
                or not isinstance(metric, Metric)
                or metric.unit != units[key]
                or metric.value is not None
                and type(metric.value) is not int
                and not isinstance(metric.value, Fraction)
                or not isinstance(metric.status, MetricStatus)
                for key, metric in self.evidence
            )
        ):
            raise ValueError("Diagnosis context contains unsupported or malformed evidence")

    def metric(self, identifier: str) -> Metric | None:
        return dict(self.evidence).get(identifier)

    def value(self, identifier: str) -> int | Fraction | None:
        metric = self.metric(identifier)
        return None if metric is None or metric.status is MetricStatus.UNAVAILABLE else metric.value

    def canonical_evidence(self) -> tuple[dict[str, object], ...]:
        return tuple(evidence_value(key, metric) for key, metric in self.evidence)

    def digest(self) -> str:
        value = {
            "campaign": self.campaign.fingerprint,
            "date_start": self.date_start,
            "date_end": self.date_end,
            "evidence": self.canonical_evidence(),
            "provenance": self.provenance,
        }
        return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def evidence_value(identifier: str, metric: Metric) -> dict[str, object]:
    rational = metric.value if isinstance(metric.value, Fraction) else None
    return {
        "id": identifier,
        "value": f"{rational.numerator}/{rational.denominator}"
        if rational is not None
        else metric.value,
        "unit": metric.unit,
        "status": metric.status.value,
        "reason": None if metric.reason is None else metric.reason.value,
        "numerator": None if rational is None else rational.numerator,
        "denominator": None if rational is None else rational.denominator,
    }


def classify(context: DiagnosisContext, policy: DiagnosisPolicy) -> DiagnosisSignal:
    campaign = context.campaign
    if (
        not campaign.published
        or campaign.published_at is None
        or campaign.published_at.tzinfo is None
        or context.as_of - campaign.published_at < timedelta(days=policy.minimum_age_days)
        or not context.data_complete
        or any(
            context.value(key) is None
            for key in (
                "metrics.delivered_order_roas",
                "metrics.estimated_contribution_centimes",
                "metrics.return_rate_pct",
                "metrics.cancellation_rate_pct",
            )
        )
    ):
        return DiagnosisSignal.INSUFFICIENT_DATA
    stock = context.value("stock.available_units")
    if stock is not None and stock <= policy.stock_pause_floor:
        return DiagnosisSignal.STOCK_RISK
    returns = context.value("metrics.return_rate_pct")
    if returns is not None and returns > policy.maximum_return_pct:
        return DiagnosisSignal.HIGH_RETURNS
    cancellations = context.value("metrics.cancellation_rate_pct")
    if cancellations is not None and cancellations > policy.maximum_cancellation_pct:
        return DiagnosisSignal.HIGH_CANCELLATIONS
    margin = context.value("product.gross_margin_pct")
    if margin is not None and margin < policy.minimum_margin_pct:
        return DiagnosisSignal.LOW_MARGIN
    contribution = context.value("metrics.estimated_contribution_centimes")
    assert contribution is not None
    if contribution < 0:
        meta, breakeven = (
            context.value("metrics.meta_roas"),
            context.value("metrics.breakeven_delivered_roas"),
        )
        if meta is not None and breakeven is not None and meta > breakeven:
            return DiagnosisSignal.MIXED_SIGNALS
        return DiagnosisSignal.LOSS_MAKING
    return DiagnosisSignal.POSITIVE_CONTRIBUTION


def signal_evidence(signal: DiagnosisSignal) -> tuple[str, ...]:
    return {
        DiagnosisSignal.STOCK_RISK: ("stock.available_units", "policy.stock_pause_floor"),
        DiagnosisSignal.HIGH_RETURNS: ("metrics.return_rate_pct", "policy.maximum_return_pct"),
        DiagnosisSignal.HIGH_CANCELLATIONS: (
            "metrics.cancellation_rate_pct",
            "policy.maximum_cancellation_pct",
        ),
        DiagnosisSignal.LOW_MARGIN: ("product.gross_margin_pct", "policy.minimum_margin_pct"),
        DiagnosisSignal.MIXED_SIGNALS: (
            "metrics.meta_roas",
            "metrics.estimated_contribution_centimes",
            "metrics.breakeven_delivered_roas",
        ),
        DiagnosisSignal.LOSS_MAKING: ("metrics.estimated_contribution_centimes",),
        DiagnosisSignal.POSITIVE_CONTRIBUTION: ("metrics.estimated_contribution_centimes",),
        DiagnosisSignal.INSUFFICIENT_DATA: ("campaign.age_days",),
    }[signal]


def allowed_types(signal: DiagnosisSignal) -> frozenset[RecommendationType]:
    if signal is DiagnosisSignal.INSUFFICIENT_DATA:
        return frozenset()
    if signal is DiagnosisSignal.STOCK_RISK:
        return frozenset({RecommendationType.REVIEW_INVENTORY, RecommendationType.PAUSE})
    if signal in {DiagnosisSignal.HIGH_RETURNS, DiagnosisSignal.HIGH_CANCELLATIONS}:
        return frozenset(
            {
                RecommendationType.REVIEW_FULFILLMENT,
                RecommendationType.PAUSE,
                RecommendationType.REDUCE_BUDGET,
            }
        )
    if signal in {
        DiagnosisSignal.LOW_MARGIN,
        DiagnosisSignal.LOSS_MAKING,
        DiagnosisSignal.MIXED_SIGNALS,
    }:
        return frozenset(
            {
                RecommendationType.REVIEW_FULFILLMENT,
                RecommendationType.REVIEW_CREATIVE,
                RecommendationType.REDUCE_BUDGET,
                RecommendationType.PAUSE,
            }
        )
    return frozenset({RecommendationType.MONITOR, RecommendationType.INCREASE_BUDGET})


def requires_approval(kind: RecommendationType) -> bool:
    return kind in {
        RecommendationType.PAUSE,
        RecommendationType.INCREASE_BUDGET,
        RecommendationType.REDUCE_BUDGET,
    }


def budget_suggestion_allowed(
    context: DiagnosisContext,
    policy: DiagnosisPolicy,
    kind: RecommendationType,
    suggested: int | None,
) -> bool:
    facts = context.campaign
    current, active, changed = (
        facts.current_budget_centimes,
        facts.seller_active_budget_centimes,
        facts.last_budget_change_at,
    )
    if (
        type(suggested) is not int
        or type(current) is not int
        or type(active) is not int
        or current <= 0
        or active < current
        or changed is None
        or changed.tzinfo is None
        or context.as_of - changed < timedelta(hours=policy.minimum_hours_between_changes)
        or facts.external_status != "ACTIVE"
        or not policy.minimum_budget_centimes <= suggested <= policy.maximum_budget_centimes
        or active - current + suggested > policy.seller_budget_ceiling_centimes
    ):
        return False
    if kind is RecommendationType.REDUCE_BUDGET:
        return suggested < current
    stock = context.value("stock.available_units")
    margin = context.value("product.gross_margin_pct")
    return (
        kind is RecommendationType.INCREASE_BUDGET
        and suggested > current
        and (suggested - current) * 100 <= current * policy.maximum_increase_pct
        and stock is not None
        and stock >= policy.minimum_stock
        and margin is not None
        and margin >= policy.minimum_margin_pct
    )
