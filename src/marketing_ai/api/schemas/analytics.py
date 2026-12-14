"""Safe aggregate analytics responses with exact ratios and availability labels.

Owns public fields/formatting, not financial policy or order details. Depends on
application/domain types and Pydantic; analytics routes use it. API tests verify
scope, rounding, labels and secret/PII exclusion.
"""

from datetime import date, datetime
from fractions import Fraction
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from marketing_ai.application.analytics.metrics import AnalyticsSummary
from marketing_ai.domain.advertising.analytics import Metric, MetricReason, MetricStatus


def display_ratio(value: Fraction) -> str:
    """Six decimal places, half away from zero, using integer arithmetic only.

    Precision is a transport-format choice; the exact rational accompanies it.
    No displayed ratio is reused as persisted financial input.
    """
    scale = 10**6
    quotient, remainder = divmod(abs(value.numerator) * scale, value.denominator)
    rounded = quotient + int(remainder * 2 >= value.denominator)
    sign = "-" if value < 0 and rounded else ""
    return f"{sign}{rounded // scale}.{rounded % scale:06d}"


class MetricOut(BaseModel):
    value: int | str | None
    unit: str
    status: MetricStatus
    reason: MetricReason | None
    numerator: int | None = None
    denominator: int | None = None


def metric_output(metric: Metric) -> MetricOut:
    rational = metric.value if isinstance(metric.value, Fraction) else None
    return MetricOut(
        value=display_ratio(rational) if rational is not None else metric.value,
        unit=metric.unit,
        status=metric.status,
        reason=metric.reason,
        numerator=None if rational is None else rational.numerator,
        denominator=None if rational is None else rational.denominator,
    )


class CommerceCountsOut(BaseModel):
    placed: int | None
    confirmed: int | None
    shipped: int | None
    delivered: int | None
    cancelled: int | None
    returned: int | None
    pending: int | None
    confirmation_eligible: int | None
    delivery_attempted: int | None


class ProfitabilityOut(BaseModel):
    meta_roas: MetricOut = Field(description="Meta-reported — informational only.")
    delivered_order_roas: MetricOut
    cost_per_delivered_order: MetricOut = Field(
        description="Advertising spend divided by recognized delivered orders, in centimes per order."
    )
    cancellation_rate_pct: MetricOut = Field(
        description="Cancelled / confirmation-eligible cohort; suppressed below configured confidence."
    )
    return_rate_pct: MetricOut = Field(
        description="Returns including refusals / delivery-attempted cohort; suppressed below configured confidence."
    )
    net_revenue_centimes: MetricOut
    delivery_cost_centimes: MetricOut
    cogs_centimes: MetricOut
    estimated_contribution_centimes: MetricOut = Field(
        description="Estimated under the captured MVP delivery-cost assumption; not complete accounting net profit."
    )
    breakeven_delivered_roas: MetricOut


class AnalyticsOut(BaseModel):
    campaign_id: UUID
    product_id: UUID
    date_start: date
    date_end: date = Field(description="Exclusive end of half-open UTC reporting/cohort dates.")
    currency: Literal["MAD"] = "MAD"
    reporting_basis: Literal["LATEST_PROVIDER_REPORTING_DAY_OBSERVATION"] = (
        "LATEST_PROVIDER_REPORTING_DAY_OBSERVATION"
    )
    cohort_basis: Literal["ORDERS_TRACKED_CAMPAIGN_INTERACTION"] = (
        "ORDERS_TRACKED_CAMPAIGN_INTERACTION"
    )
    formula_version: Literal["commerce-profitability-v1"] = "commerce-profitability-v1"
    meta_label: Literal["Meta-reported — informational only."] = (
        "Meta-reported — informational only."
    )
    spend_centimes: int | None
    impressions: int | None
    clicks: int | None
    meta_purchases: int | None = Field(
        description="Meta-reported — informational only. Never delivered orders."
    )
    commerce: CommerceCountsOut
    metrics: ProfitabilityOut
    performance_days: int
    commerce_days: int
    performance_complete: bool
    commerce_complete: bool
    provisional: bool
    performance_observed_at: datetime | None
    commerce_observed_at: datetime | None
    attribution_rule_versions: tuple[str, ...]
    source_versions: tuple[str, ...]
    configuration_versions: tuple[str, ...]
    reporting_timezones: tuple[str, ...]
    period_alignment_available: bool


def analytics_output(summary: AnalyticsSummary) -> AnalyticsOut:
    values = summary.metrics
    return AnalyticsOut(
        campaign_id=summary.campaign_id,
        product_id=summary.product_id,
        date_start=summary.window.date_start,
        date_end=summary.window.date_end,
        spend_centimes=summary.spend_centimes,
        impressions=summary.impressions,
        clicks=summary.clicks,
        meta_purchases=summary.meta_purchases,
        commerce=CommerceCountsOut.model_validate(summary.counts),
        metrics=ProfitabilityOut(
            meta_roas=metric_output(values.meta_roas),
            delivered_order_roas=metric_output(values.delivered_order_roas),
            cost_per_delivered_order=metric_output(values.cost_per_delivered_order),
            cancellation_rate_pct=metric_output(values.cancellation_rate_pct),
            return_rate_pct=metric_output(values.return_rate_pct),
            net_revenue_centimes=metric_output(values.net_revenue_centimes),
            delivery_cost_centimes=metric_output(values.delivery_cost_centimes),
            cogs_centimes=metric_output(values.cogs_centimes),
            estimated_contribution_centimes=metric_output(values.estimated_contribution_centimes),
            breakeven_delivered_roas=metric_output(values.breakeven_delivered_roas),
        ),
        performance_days=summary.performance_days,
        commerce_days=summary.commerce_days,
        performance_complete=summary.performance_complete,
        commerce_complete=summary.commerce_complete,
        provisional=summary.provisional,
        performance_observed_at=summary.performance_observed_at,
        commerce_observed_at=summary.commerce_observed_at,
        attribution_rule_versions=summary.attribution_rule_versions,
        source_versions=summary.source_versions,
        configuration_versions=summary.configuration_versions,
        reporting_timezones=summary.reporting_timezones,
        period_alignment_available=summary.period_alignment_available,
    )


class AnalyticsListOut(BaseModel):
    items: tuple[AnalyticsOut, ...]
    next_cursor: UUID | None


class AnalyticsDailyOut(BaseModel):
    items: tuple[AnalyticsOut, ...]
    next_cursor: date | None


class AnalyticsRangeQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    date_start: date
    date_end: date


class AnalyticsListQuery(AnalyticsRangeQuery):
    cursor: UUID | None = None
    limit: int | None = None


class AnalyticsDailyQuery(AnalyticsRangeQuery):
    cursor: date | None = None
    limit: int | None = None
