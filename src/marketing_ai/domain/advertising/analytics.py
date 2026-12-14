"""Exact commerce accounting and explicit metric availability, without I/O.

Owns validated aggregate facts and financial invariants, not attribution policy
invention or order records. Application analytics and the Orders adapter use
these values; tests/unit/analytics/test_profitability.py verifies the rules.
"""

from dataclasses import dataclass, fields
from datetime import date
from enum import StrEnum
from fractions import Fraction


class MetricStatus(StrEnum):
    AVAILABLE = "AVAILABLE"
    ESTIMATED = "ESTIMATED"
    UNAVAILABLE = "UNAVAILABLE"


class MetricReason(StrEnum):
    MISSING_PERFORMANCE = "MISSING_PERFORMANCE"
    PERIOD_ALIGNMENT_UNAVAILABLE = "PERIOD_ALIGNMENT_UNAVAILABLE"
    MISSING_COMMERCE = "MISSING_COMMERCE"
    ATTRIBUTION_UNAVAILABLE = "ATTRIBUTION_UNAVAILABLE"
    INCOMPATIBLE_ATTRIBUTION = "INCOMPATIBLE_ATTRIBUTION"
    CURRENCY_MISMATCH = "CURRENCY_MISMATCH"
    ZERO_AD_SPEND = "ZERO_AD_SPEND"
    NO_DELIVERED_ORDERS = "NO_DELIVERED_ORDERS"
    MISSING_REVENUE = "MISSING_REVENUE"
    MISSING_COGS = "MISSING_COGS"
    MISSING_DENOMINATOR = "MISSING_DENOMINATOR"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    INCONSISTENT_ACCOUNTING = "INCONSISTENT_ACCOUNTING"
    META_VALUE_UNAVAILABLE = "META_VALUE_UNAVAILABLE"
    NOT_VIABLE = "NOT_VIABLE"


@dataclass(frozen=True)
class Metric:
    value: int | Fraction | None
    unit: str
    status: MetricStatus = MetricStatus.AVAILABLE
    reason: MetricReason | None = None


@dataclass(frozen=True)
class CommerceDay:
    """One tracked-interaction UTC cohort; no customer or order-level fields.

    Returned orders include refusals; returned revenue contains only reversals
    of previously recognized delivery. Eligible denominators are source facts.
    None is unknown; zero is a measured zero. Lifecycle counts can overlap.
    """

    cohort_date: date
    placed: int | None
    confirmed: int | None
    shipped: int | None
    delivered: int | None
    cancelled: int | None
    returned: int | None
    pending: int | None
    confirmation_eligible: int | None
    delivery_attempted: int | None
    delivered_revenue_centimes: int | None
    returned_revenue_centimes: int | None
    cogs_centimes: int | None
    complete: bool

    def __post_init__(self) -> None:
        if type(self.cohort_date) is not date or type(self.complete) is not bool:
            raise ValueError("Commerce requires a date and boolean completeness")
        for field in fields(self):
            if field.name in {"cohort_date", "complete"}:
                continue
            value = getattr(self, field.name)
            if value is not None and (type(value) is not int or not 0 <= value < (1 << 63)):
                raise ValueError("Commerce facts require nonnegative BIGINT values")
        for numerator, denominator in (
            (self.confirmed, self.placed),
            (self.shipped, self.placed),
            (self.delivered, self.placed),
            (self.cancelled, self.confirmation_eligible),
            (self.returned, self.delivery_attempted),
            (self.pending, self.placed),
        ):
            if numerator is not None and denominator is not None and numerator > denominator:
                raise ValueError("Commerce counters exceed their explicit eligible cohort")


@dataclass(frozen=True)
class ProfitabilityMetrics:
    meta_roas: Metric
    delivered_order_roas: Metric
    cost_per_delivered_order: Metric
    cancellation_rate_pct: Metric
    return_rate_pct: Metric
    net_revenue_centimes: Metric
    delivery_cost_centimes: Metric
    cogs_centimes: Metric
    estimated_contribution_centimes: Metric
    breakeven_delivered_roas: Metric


def unavailable(unit: str, reason: MetricReason) -> Metric:
    return Metric(None, unit, MetricStatus.UNAVAILABLE, reason)


def ratio(
    numerator: int | None,
    denominator: int | None,
    *,
    unit: str,
    missing: MetricReason,
    zero: MetricReason,
) -> Metric:
    if numerator is None or denominator is None:
        return unavailable(unit, missing)
    if denominator == 0:
        return unavailable(unit, zero)
    return Metric(Fraction(numerator, denominator), unit)


@dataclass(frozen=True)
class CommerceEvidence:
    facts: CommerceDay
    delivery_cost_per_order_centimes: int


def sum_known(values: tuple[int | None, ...]) -> int | None:
    """Do not make an empty or incomplete collection look like a measured zero."""
    return (
        sum(value for value in values if value is not None)
        if values and None not in values
        else None
    )


def calculate_profitability(
    *,
    spend_centimes: int | None,
    meta_purchase_value_centimes: int | None,
    commerce: tuple[CommerceEvidence, ...],
    minimum_rate_sample: int,
    commerce_reason: MetricReason | None = None,
    spend_alignment_available: bool = True,
) -> ProfitabilityMetrics:
    if type(minimum_rate_sample) is not int or minimum_rate_sample <= 0:
        raise ValueError("Rate confidence must be configured")
    for value in (spend_centimes, meta_purchase_value_centimes):
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError("Observed money requires nonnegative integer centimes")
    if any(
        type(item.delivery_cost_per_order_centimes) is not int
        or item.delivery_cost_per_order_centimes < 0
        for item in commerce
    ):
        raise ValueError("Delivery assumptions require nonnegative integer centimes")
    meta_roas = ratio(
        meta_purchase_value_centimes,
        spend_centimes,
        unit="ratio",
        missing=MetricReason.META_VALUE_UNAVAILABLE
        if meta_purchase_value_centimes is None
        else MetricReason.MISSING_PERFORMANCE,
        zero=MetricReason.ZERO_AD_SPEND,
    )
    reason = commerce_reason or (MetricReason.MISSING_COMMERCE if not commerce else None)
    if reason:
        return ProfitabilityMetrics(
            meta_roas,
            unavailable("ratio", reason),
            unavailable("centimes_per_order", reason),
            unavailable("percent", reason),
            unavailable("percent", reason),
            unavailable("centimes", reason),
            unavailable("centimes", reason),
            unavailable("centimes", reason),
            unavailable("centimes", reason),
            unavailable("ratio", reason),
        )
    facts = tuple(item.facts for item in commerce)
    delivered = sum_known(tuple(day.delivered for day in facts))
    gross = sum_known(tuple(day.delivered_revenue_centimes for day in facts))
    reversals = sum_known(tuple(day.returned_revenue_centimes for day in facts))
    net = None if gross is None or reversals is None else gross - reversals
    cogs = sum_known(tuple(day.cogs_centimes for day in facts))
    delivery = sum_known(
        tuple(
            None
            if item.facts.delivered is None
            else item.facts.delivered * item.delivery_cost_per_order_centimes
            for item in commerce
        )
    )
    # Per-cohort inconsistencies must not cancel out against another cohort's revenue.
    inconsistent = any(
        day.delivered_revenue_centimes is not None
        and day.returned_revenue_centimes is not None
        and day.returned_revenue_centimes > day.delivered_revenue_centimes
        for day in facts
    )
    financial_reason = (
        MetricReason.INCONSISTENT_ACCOUNTING
        if inconsistent
        else MetricReason.MISSING_REVENUE
        if net is None
        else None
    )
    net_metric = (
        unavailable("centimes", financial_reason) if financial_reason else Metric(net, "centimes")
    )
    delivered_roas = (
        unavailable("ratio", financial_reason or MetricReason.PERIOD_ALIGNMENT_UNAVAILABLE)
        if financial_reason or not spend_alignment_available
        else ratio(
            net,
            spend_centimes,
            unit="ratio",
            missing=MetricReason.MISSING_PERFORMANCE,
            zero=MetricReason.ZERO_AD_SPEND,
        )
    )
    cpd = ratio(
        spend_centimes,
        delivered,
        unit="centimes_per_order",
        missing=MetricReason.MISSING_PERFORMANCE
        if spend_centimes is None
        else MetricReason.MISSING_COMMERCE,
        zero=MetricReason.NO_DELIVERED_ORDERS,
    )
    if not spend_alignment_available:
        cpd = unavailable("centimes_per_order", MetricReason.PERIOD_ALIGNMENT_UNAVAILABLE)
    delivery_metric = (
        unavailable("centimes", MetricReason.MISSING_COMMERCE)
        if delivery is None
        else Metric(delivery, "centimes", MetricStatus.ESTIMATED)
    )
    cogs_metric = (
        unavailable("centimes", MetricReason.MISSING_COGS)
        if cogs is None
        else Metric(cogs, "centimes")
    )
    contribution_reason = (
        financial_reason
        or (MetricReason.PERIOD_ALIGNMENT_UNAVAILABLE if not spend_alignment_available else None)
        or (
            MetricReason.MISSING_COGS
            if cogs is None
            else MetricReason.MISSING_COMMERCE
            if delivery is None
            else MetricReason.MISSING_PERFORMANCE
            if spend_centimes is None
            else None
        )
    )
    if contribution_reason:
        contribution = unavailable("centimes", contribution_reason)
    else:
        assert (
            net is not None
            and spend_centimes is not None
            and delivery is not None
            and cogs is not None
        )
        contribution = Metric(
            net - spend_centimes - delivery - cogs, "centimes", MetricStatus.ESTIMATED
        )
    if financial_reason or cogs is None or delivery is None:
        breakeven = unavailable(
            "ratio",
            financial_reason
            or (MetricReason.MISSING_COGS if cogs is None else MetricReason.MISSING_COMMERCE),
        )
    elif net is None or net <= 0 or net - cogs - delivery <= 0:
        breakeven = unavailable("ratio", MetricReason.NOT_VIABLE)
    else:
        breakeven = Metric(Fraction(net, net - cogs - delivery), "ratio", MetricStatus.ESTIMATED)

    def rate(count: tuple[int | None, ...], denominator: tuple[int | None, ...]) -> Metric:
        numerator, sample = sum_known(count), sum_known(denominator)
        if numerator is None or sample is None:
            return unavailable("percent", MetricReason.MISSING_DENOMINATOR)
        if sample < minimum_rate_sample:
            return unavailable("percent", MetricReason.INSUFFICIENT_DATA)
        return Metric(Fraction(numerator * 100, sample), "percent")

    return ProfitabilityMetrics(
        meta_roas,
        delivered_roas,
        cpd,
        rate(
            tuple(day.cancelled for day in facts), tuple(day.confirmation_eligible for day in facts)
        ),
        rate(tuple(day.returned for day in facts), tuple(day.delivery_attempted for day in facts)),
        net_metric,
        delivery_metric,
        cogs_metric,
        contribution,
        breakeven,
    )
