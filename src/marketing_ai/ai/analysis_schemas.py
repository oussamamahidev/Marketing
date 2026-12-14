"""Strict grounded output and deterministic post-validation for diagnosis.

Owns model JSON shape/mapping, never write tools. Uses pure domain advice
policy; the analysis graph/API use it. AI evaluations test fabricated evidence,
unsafe advice and unsupported targeting alongside valid diagnoses.
"""

import json
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt

from marketing_ai.domain.advertising.diagnosis import (
    CAUSES,
    SUMMARIES,
    Confidence,
    DiagnosisContext,
    DiagnosisPolicy,
    DiagnosisSignal,
    RecommendationType,
    allowed_types,
    budget_suggestion_allowed,
    classify,
    requires_approval,
    signal_evidence,
)


class AnalysisSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class EvidenceReference(AnalysisSchema):
    id: str
    value: StrictInt | str | None
    unit: str
    status: Literal["AVAILABLE", "ESTIMATED", "UNAVAILABLE"]
    reason: str | None
    numerator: StrictInt | None
    denominator: StrictInt | None


class BudgetChange(AnalysisSchema):
    daily_budget_centimes: StrictInt = Field(gt=0, lt=1 << 63)


class LikelyCause(AnalysisSchema):
    signal: DiagnosisSignal
    statement: str
    evidence_ids: list[str] = Field(min_length=1)


class Recommendation(AnalysisSchema):
    type: RecommendationType
    suggested_change: BudgetChange | None
    evidence: list[EvidenceReference] = Field(min_length=1)
    confidence: Confidence
    caveats: list[str] = Field(min_length=1)
    requires_approval: StrictBool


class CampaignDiagnosis(AnalysisSchema):
    status: Literal["READY", "INSUFFICIENT_DATA"]
    signal: DiagnosisSignal
    summary: str
    evidence: list[EvidenceReference] = Field(min_length=1)
    likely_causes: list[LikelyCause]
    recommendations: list[Recommendation]
    confidence: Confidence
    caveats: list[str] = Field(min_length=1)


def caveats(context: DiagnosisContext) -> list[str]:
    result = [
        "Recommendations are advisory and cannot execute actions.",
        "Delivery costs use captured MVP assumptions; contribution is estimated.",
    ]
    if context.value("stock.available_units") is None:
        result.append("Stock is unavailable; inventory-sensitive advice is unsupported.")
    if (
        context.campaign.current_budget_centimes is None
        or context.campaign.last_budget_change_at is None
    ):
        result.append(
            "Current provider budget/change history is unavailable; budget advice is unsupported."
        )
    return result


def insufficient_diagnosis(context: DiagnosisContext) -> CampaignDiagnosis:
    return CampaignDiagnosis.model_validate_json(
        json.dumps(
            {
                "status": "INSUFFICIENT_DATA",
                "signal": DiagnosisSignal.INSUFFICIENT_DATA.value,
                "summary": SUMMARIES[DiagnosisSignal.INSUFFICIENT_DATA],
                "evidence": context.canonical_evidence(),
                "likely_causes": [],
                "recommendations": [],
                "confidence": Confidence.LOW.value,
                "caveats": caveats(context)
                + [
                    "Campaign age or measured cohort evidence is insufficient; no action is suggested."
                ],
            }
        )
    )


def validate_grounding(
    diagnosis: CampaignDiagnosis, context: DiagnosisContext, policy: DiagnosisPolicy
) -> bool:
    signal = classify(context, policy)
    supplied = {item["id"]: item for item in context.canonical_evidence()}
    required = set(signal_evidence(signal))

    def grounded(items: list[EvidenceReference]) -> bool:
        identifiers = [item.id for item in items]
        return len(identifiers) == len(set(identifiers)) and all(
            item.model_dump(mode="json") == supplied.get(item.id) for item in items
        )

    if (
        signal is DiagnosisSignal.INSUFFICIENT_DATA
        or diagnosis.status != "READY"
        or diagnosis.signal is not signal
        or diagnosis.summary != SUMMARIES[signal]
        or diagnosis.confidence is not Confidence.MODERATE
        or diagnosis.caveats != caveats(context)
        or not grounded(diagnosis.evidence)
        or not required <= {item.id for item in diagnosis.evidence}
        or not diagnosis.recommendations
        or not diagnosis.likely_causes
    ):
        return False
    if any(
        cause.signal is not signal
        or cause.statement != CAUSES[signal]
        or not required <= set(cause.evidence_ids)
        or any(identifier not in supplied for identifier in cause.evidence_ids)
        or len(cause.evidence_ids) != len(set(cause.evidence_ids))
        for cause in diagnosis.likely_causes
    ):
        return False
    if len({item.type for item in diagnosis.recommendations}) != len(diagnosis.recommendations):
        return False
    for advice in diagnosis.recommendations:
        if (
            advice.type not in allowed_types(signal)
            or not grounded(advice.evidence)
            or not required <= {item.id for item in advice.evidence}
            or advice.requires_approval is not requires_approval(advice.type)
            or advice.confidence is not Confidence.MODERATE
            or advice.caveats != caveats(context)
        ):
            return False
        if advice.type is RecommendationType.PAUSE and context.campaign.external_status != "ACTIVE":
            return False
        if advice.type in {RecommendationType.INCREASE_BUDGET, RecommendationType.REDUCE_BUDGET}:
            if (
                advice.suggested_change is None
                or context.value("budget.current_centimes")
                != context.campaign.current_budget_centimes
                or context.value("budget.seller_active_centimes")
                != context.campaign.seller_active_budget_centimes
                or not {"budget.current_centimes", "budget.seller_active_centimes"}
                <= {item.id for item in advice.evidence}
                or not budget_suggestion_allowed(
                    context, policy, advice.type, advice.suggested_change.daily_budget_centimes
                )
            ):
                return False
        elif advice.suggested_change is not None:
            return False
    return True
