"""Narrow authorized context, ledger and transaction interfaces for diagnosis.

Application owns these ports and typed records; infrastructure implements them.
Used by analyze/list use cases; unit/API/PostgreSQL tests verify their behavior.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from marketing_ai.ai.analysis_schemas import CampaignDiagnosis
from marketing_ai.application.analytics.metrics import AnalyticsWindow
from marketing_ai.domain.advertising.diagnosis import (
    CampaignDiagnosisFacts,
    DiagnosisContext,
    ProductDiagnosisFacts,
)


@dataclass(frozen=True)
class AnalysisLimits:
    maximum_runs_per_day: int
    maximum_cost_centimes_per_day: int
    idempotency_ttl_hours: int
    default_page_size: int
    maximum_page_size: int

    def __post_init__(self) -> None:
        if (
            any(type(value) is not int or value <= 0 for value in self.__dict__.values())
            or self.default_page_size > self.maximum_page_size
        ):
            raise ValueError("Analysis limits require configured positive ordered bounds")


@dataclass(frozen=True)
class AnalysisRun:
    run_id: UUID
    seller_id: UUID
    campaign_id: UUID
    actor_id: UUID
    request_digest: str
    status: str
    requested_at: datetime
    expires_at: datetime
    reserved_cost_centimes: int
    prompt_version: str
    diagnosis: CampaignDiagnosis | None = None
    evidence_digest: str | None = None
    model_versions: tuple[str, ...] = ()
    input_tokens: int = 0
    output_tokens: int = 0
    cost_centimes: int = 0
    failure_code: str | None = None
    evidence_snapshot: dict[str, object] | None = None


class AnalysisContextReader(Protocol):
    async def load(
        self, *, seller_id: UUID, campaign_id: UUID, window: AnalyticsWindow, now: datetime
    ) -> DiagnosisContext: ...


class AnalysisProductReader(Protocol):
    async def read(self, *, seller_id: UUID, product_id: UUID) -> ProductDiagnosisFacts: ...


class AnalysisTransaction(Protocol):
    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...


class RecommendationRepository(Protocol):
    async def campaign_facts(
        self, *, seller_id: UUID, campaign_id: UUID
    ) -> CampaignDiagnosisFacts | None: ...
    async def by_key(self, *, seller_id: UUID, key: str) -> AnalysisRun | None: ...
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
    ) -> tuple[AnalysisRun, bool]: ...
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
    ) -> AnalysisRun: ...
    async def list(
        self, *, seller_id: UUID, campaign_id: UUID, cursor: UUID | None, limit: int
    ) -> tuple[AnalysisRun, ...]: ...
