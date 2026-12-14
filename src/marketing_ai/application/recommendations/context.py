"""Load P16 calculations and minimal current commerce facts within seller scope.

Owns evidence selection, not SQL/HTTP or attribution algorithms. Depends on
application ports and domain values. Graph/application use the resulting context;
no titles, instructions, customer rows or credential references are selected.
"""

from datetime import datetime
from fractions import Fraction
from uuid import UUID

from marketing_ai.application.analytics.metrics import AnalyticsWindow, GetCampaignAnalytics
from marketing_ai.application.recommendations.contracts import (
    AnalysisProductReader,
    RecommendationRepository,
)
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.analytics import Metric, MetricReason
from marketing_ai.domain.advertising.diagnosis import DiagnosisContext, DiagnosisPolicy


class CampaignMetricsContext:
    def __init__(
        self,
        *,
        recommendations: RecommendationRepository,
        analytics: GetCampaignAnalytics,
        policy: DiagnosisPolicy,
        products: AnalysisProductReader | None = None,
    ) -> None:
        self.recommendations, self.analytics, self.policy, self.products = (
            recommendations,
            analytics,
            policy,
            products,
        )

    async def load(
        self, *, seller_id: UUID, campaign_id: UUID, window: AnalyticsWindow, now: datetime
    ) -> DiagnosisContext:
        facts = await self.recommendations.campaign_facts(
            seller_id=seller_id, campaign_id=campaign_id
        )
        if facts is None or facts.seller_id != seller_id or facts.campaign_id != campaign_id:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        summary = await self.analytics.execute(
            seller_id=seller_id, campaign_id=campaign_id, window=window, now=now
        )
        policy = self.policy
        values: dict[str, Metric] = {
            "campaign.age_days": Metric(
                None
                if facts.published_at is None
                else Fraction(
                    (now - facts.published_at).days * 86400 + (now - facts.published_at).seconds,
                    86400,
                ),
                "days",
            ),
            "metrics.meta_roas": summary.metrics.meta_roas,
            "metrics.delivered_order_roas": summary.metrics.delivered_order_roas,
            "metrics.estimated_contribution_centimes": summary.metrics.estimated_contribution_centimes,
            "metrics.breakeven_delivered_roas": summary.metrics.breakeven_delivered_roas,
            "metrics.return_rate_pct": summary.metrics.return_rate_pct,
            "metrics.cancellation_rate_pct": summary.metrics.cancellation_rate_pct,
            "stock.available_units": Metric(None, "units"),
            "product.gross_margin_pct": Metric(None, "percent"),
            "budget.current_centimes": Metric(facts.current_budget_centimes, "centimes"),
            "budget.seller_active_centimes": Metric(
                facts.seller_active_budget_centimes, "centimes"
            ),
            "policy.stock_pause_floor": Metric(policy.stock_pause_floor, "units"),
            "policy.minimum_margin_pct": Metric(policy.minimum_margin_pct, "percent"),
            "policy.maximum_return_pct": Metric(policy.maximum_return_pct, "percent"),
            "policy.maximum_cancellation_pct": Metric(policy.maximum_cancellation_pct, "percent"),
        }
        complete = (
            summary.performance_complete
            and summary.commerce_complete
            and summary.period_alignment_available
            and not summary.provisional
        )
        # Missing/young/incomplete campaigns terminate without optional service or LLM calls.
        if (
            complete
            and facts.published
            and facts.published_at is not None
            and (now - facts.published_at).days >= policy.minimum_age_days
            and self.products is not None
        ):
            product = await self.products.read(seller_id=seller_id, product_id=facts.product_id)
            if product.seller_id != seller_id or product.product_id != facts.product_id:
                raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
            values["stock.available_units"] = Metric(product.stock_units, "units")
            values["product.gross_margin_pct"] = Metric(product.gross_margin_pct, "percent")
        from marketing_ai.domain.advertising.analytics import MetricStatus

        values = {
            key: Metric(None, metric.unit, MetricStatus.UNAVAILABLE, MetricReason.MISSING_COMMERCE)
            if metric.value is None
            else metric
            for key, metric in values.items()
        }
        return DiagnosisContext(
            facts,
            window.date_start.isoformat(),
            window.date_end.isoformat(),
            now,
            tuple(values.items()),
            complete,
            summary.source_versions
            + summary.configuration_versions
            + summary.attribution_rule_versions,
        )
