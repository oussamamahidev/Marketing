"""Independent accounting fixtures, confidence boundaries and missing evidence."""

from dataclasses import replace
from decimal import Decimal, localcontext
from fractions import Fraction
from typing import Any

import pytest

from marketing_ai.api.schemas.analytics import display_ratio
from marketing_ai.application.analytics.profitability import (
    CommerceEvidence,
    calculate_profitability,
)
from marketing_ai.core.config import Settings
from marketing_ai.domain.advertising.analytics import MetricReason, MetricStatus
from marketing_ai.domain.advertising.value_objects import Money
from tests.support.analytics import day


def test_delivered_accounting_never_uses_meta_purchases(settings: Settings) -> None:
    facts = day(settings)
    assert facts.delivered is not None
    cost = Money.from_decimal(
        settings.DELIVERY_COST_PER_ORDER_MAD, settings.PLATFORM_CURRENCY
    ).centimes
    result = calculate_profitability(
        spend_centimes=100_000,
        meta_purchase_value_centimes=9_000_000,
        commerce=(CommerceEvidence(facts, cost),),
        minimum_rate_sample=settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
    )
    assert result.meta_roas.value == 90
    assert result.delivered_order_roas.value == 9
    assert result.net_revenue_centimes.value == 900_000
    assert facts.delivered is not None
    assert result.delivery_cost_centimes.value == facts.delivered * cost
    assert (
        result.estimated_contribution_centimes.value
        == 900_000 - 100_000 - facts.delivered * cost - 200_000
    )
    assert result.estimated_contribution_centimes.status == MetricStatus.ESTIMATED
    assert result.cost_per_delivered_order.value == Fraction(100_000, facts.delivered)


def test_decimal_context_does_not_change_money_or_exact_ratio(settings: Settings) -> None:
    with localcontext() as context:
        context.prec = 2
        cost = Money.from_decimal(settings.DELIVERY_COST_PER_ORDER_MAD, "MAD").centimes
        result = calculate_profitability(
            spend_centimes=999_999_999_999_999,
            meta_purchase_value_centimes=None,
            commerce=(CommerceEvidence(day(settings), cost),),
            minimum_rate_sample=settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
        )
    assert result.delivered_order_roas.value == Fraction(900_000, 999_999_999_999_999)
    assert display_ratio(Fraction(1, 3)) == "0.333333"
    assert display_ratio(Fraction(-1, 2_000_000)) == "-0.000001"


@pytest.mark.parametrize("offset", [-1, 0, 1])
def test_confidence_uses_each_eligible_denominator(settings: Settings, offset: int) -> None:
    sample = settings.MIN_ORDERS_FOR_RATE_CONFIDENCE + offset
    facts = day(
        settings,
        placed=sample * 2,
        shipped=sample,
        delivered=sample,
        delivery_attempted=sample,
        confirmation_eligible=sample,
    )
    result = calculate_profitability(
        spend_centimes=100,
        meta_purchase_value_centimes=None,
        commerce=(CommerceEvidence(facts, 0),),
        minimum_rate_sample=settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
    )
    if offset < 0:
        assert (
            result.cancellation_rate_pct.reason
            == result.return_rate_pct.reason
            == MetricReason.INSUFFICIENT_DATA
        )
    else:
        assert result.cancellation_rate_pct.value == Fraction(200, sample)
        assert result.return_rate_pct.value == Fraction(300, sample)


@pytest.mark.parametrize(
    "changes,expected",
    [
        ({"delivered_revenue_centimes": None}, MetricReason.MISSING_REVENUE),
        ({"cogs_centimes": None}, MetricReason.MISSING_COGS),
        ({"returned_revenue_centimes": 1_000_001}, MetricReason.INCONSISTENT_ACCOUNTING),
    ],
)
def test_missing_costs_and_inconsistent_reversals_do_not_fake_profit(
    settings: Settings, changes: dict[str, Any], expected: MetricReason
) -> None:
    result = calculate_profitability(
        spend_centimes=100,
        meta_purchase_value_centimes=None,
        commerce=(CommerceEvidence(replace(day(settings), **changes), 0),),
        minimum_rate_sample=settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
    )
    assert result.estimated_contribution_centimes.value is None
    assert result.estimated_contribution_centimes.reason == expected
    if expected == MetricReason.MISSING_COGS:
        assert result.delivered_order_roas.value == Fraction(900_000, 100)


def test_zero_spend_does_not_erase_contribution(settings: Settings) -> None:
    result = calculate_profitability(
        spend_centimes=0,
        meta_purchase_value_centimes=0,
        commerce=(CommerceEvidence(day(settings), 0),),
        minimum_rate_sample=settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
    )
    assert result.delivered_order_roas.reason == MetricReason.ZERO_AD_SPEND
    assert result.estimated_contribution_centimes.value == 700_000


def test_cancellation_and_refusal_without_recognized_delivery(settings: Settings) -> None:
    sample = settings.MIN_ORDERS_FOR_RATE_CONFIDENCE
    facts = day(
        settings,
        delivered=0,
        cancelled=sample,
        returned=sample,
        delivered_revenue_centimes=0,
        returned_revenue_centimes=0,
        cogs_centimes=0,
    )
    result = calculate_profitability(
        spend_centimes=100,
        meta_purchase_value_centimes=None,
        commerce=(
            CommerceEvidence(
                facts, Money.from_decimal(settings.DELIVERY_COST_PER_ORDER_MAD, "MAD").centimes
            ),
        ),
        minimum_rate_sample=sample,
    )
    assert result.net_revenue_centimes.value == 0
    assert result.estimated_contribution_centimes.value == -100
    assert result.cost_per_delivered_order.reason == MetricReason.NO_DELIVERED_ORDERS
    assert result.return_rate_pct.value == 100
    assert result.breakeven_delivered_roas.reason == MetricReason.NOT_VIABLE


def test_return_does_not_erase_original_delivery_cost_and_partial_refund(
    settings: Settings,
) -> None:
    facts = day(settings, returned_revenue_centimes=12_345)
    cost = Money.from_decimal(settings.DELIVERY_COST_PER_ORDER_MAD, "MAD").centimes
    result = calculate_profitability(
        spend_centimes=100,
        meta_purchase_value_centimes=None,
        commerce=(CommerceEvidence(facts, cost),),
        minimum_rate_sample=settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
    )
    assert result.net_revenue_centimes.value == 987_655
    assert facts.delivered is not None
    assert result.delivery_cost_centimes.value == facts.delivered * cost


def test_captured_configuration_and_cogs_corrections_are_not_current_price_guesses(
    settings: Settings,
) -> None:
    original = day(settings)
    corrected = replace(original, cogs_centimes=100_000)
    result = calculate_profitability(
        spend_centimes=100,
        meta_purchase_value_centimes=None,
        commerce=(CommerceEvidence(original, 1), CommerceEvidence(corrected, 2)),
        minimum_rate_sample=settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
    )
    assert original.delivered is not None
    assert result.delivery_cost_centimes.value == original.delivered * 3
    assert result.cogs_centimes.value == 300_000


@pytest.mark.parametrize("value", [True, -1, 1.5, Decimal("1"), 1 << 63])
def test_invalid_money_and_counts_rejected_before_storage(
    settings: Settings, value: object
) -> None:
    with pytest.raises(ValueError):
        day(settings, delivered_revenue_centimes=value)


def test_cross_cohort_bad_reversal_cannot_cancel_out(settings: Settings) -> None:
    good = day(settings)
    bad = replace(good, delivered_revenue_centimes=1, returned_revenue_centimes=2)
    result = calculate_profitability(
        spend_centimes=100,
        meta_purchase_value_centimes=None,
        commerce=(CommerceEvidence(good, 0), CommerceEvidence(bad, 0)),
        minimum_rate_sample=settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
    )
    assert result.net_revenue_centimes.reason == MetricReason.INCONSISTENT_ACCOUNTING
