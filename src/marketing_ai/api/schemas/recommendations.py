"""Allowlisted diagnosis API requests and persisted advisory responses.

Owns transport fields, never authorization, financial rules or executable actions.
Recommendation routes use it; API tests verify shape/extra-field rejection.
"""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from marketing_ai.ai.analysis_schemas import CampaignDiagnosis
from marketing_ai.application.recommendations.contracts import AnalysisRun


class AnalyzeCampaignBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    date_start: date
    date_end: date


class RecommendationQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cursor: UUID | None = None
    limit: int | None = None


class AnalysisRunOut(BaseModel):
    run_id: UUID
    campaign_id: UUID
    status: Literal["RUNNING", "COMPLETED", "INSUFFICIENT_DATA", "FAILED"]
    requested_at: datetime
    prompt_version: str
    model_versions: tuple[str, ...]
    evidence_digest: str | None
    evidence_snapshot: dict[str, object] | None
    diagnosis: CampaignDiagnosis | None
    executable: Literal[False] = False


class RecommendationListOut(BaseModel):
    items: tuple[AnalysisRunOut, ...]
    next_cursor: UUID | None


def analysis_output(run: AnalysisRun) -> AnalysisRunOut:
    return AnalysisRunOut(
        run_id=run.run_id,
        campaign_id=run.campaign_id,
        status=run.status,
        requested_at=run.requested_at,
        prompt_version=run.prompt_version,
        model_versions=run.model_versions,
        evidence_digest=run.evidence_digest,
        evidence_snapshot=run.evidence_snapshot,
        diagnosis=run.diagnosis,
    )
