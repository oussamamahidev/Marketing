"""Validate preloaded authorized evidence and establish deterministic sufficiency.

Uses domain facts/policy only. No raw order, seller text or provider tools enter
the graph. Application supplies scoped context; graph and AI evaluations use it.
"""

from marketing_ai.ai.analysis_schemas import insufficient_diagnosis
from marketing_ai.domain.advertising.diagnosis import (
    DiagnosisContext,
    DiagnosisPolicy,
    DiagnosisSignal,
    classify,
)


def load_campaign_metrics(context: DiagnosisContext, policy: DiagnosisPolicy) -> dict[str, object]:
    signal = classify(context, policy)
    return {
        "context": context,
        "signal": signal,
        "diagnosis": insufficient_diagnosis(context)
        if signal is DiagnosisSignal.INSUFFICIENT_DATA
        else None,
    }
