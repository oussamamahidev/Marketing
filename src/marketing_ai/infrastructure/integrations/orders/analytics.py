"""Strict aggregate-only Orders contract for tracked-interaction UTC cohorts.

Maps normalized counts/revenue/cost facts, rejecting PII and mismatched scope.
No attribution heuristic or HTTP here; OrdersClient and sync use this mapper.
Tested by contract/internal/test_orders_analytics_contract.py.
"""

from datetime import date, datetime
from typing import Literal, Mapping
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, ValidationError

from marketing_ai.application.analytics.commerce import CommerceBatch
from marketing_ai.application.analytics.metrics import AnalyticsWindow
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.analytics import CommerceDay


class CommerceDayPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    cohort_date: date
    placed: StrictInt | None = Field(ge=0, lt=1 << 63)
    confirmed: StrictInt | None = Field(ge=0, lt=1 << 63)
    shipped: StrictInt | None = Field(ge=0, lt=1 << 63)
    delivered: StrictInt | None = Field(ge=0, lt=1 << 63)
    cancelled: StrictInt | None = Field(ge=0, lt=1 << 63)
    returned: StrictInt | None = Field(ge=0, lt=1 << 63)
    pending: StrictInt | None = Field(ge=0, lt=1 << 63)
    confirmation_eligible: StrictInt | None = Field(ge=0, lt=1 << 63)
    delivery_attempted: StrictInt | None = Field(ge=0, lt=1 << 63)
    delivered_revenue_centimes: StrictInt | None = Field(ge=0, lt=1 << 63)
    returned_revenue_centimes: StrictInt | None = Field(ge=0, lt=1 << 63)
    cogs_centimes: StrictInt | None = Field(ge=0, lt=1 << 63)
    complete: StrictBool


class CommerceBatchPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    seller_id: UUID
    campaign_id: UUID
    product_id: UUID
    external_campaign_id: str = Field(min_length=1, max_length=255)
    date_start: date
    date_end: date
    observed_at: datetime
    currency: Literal["MAD"]
    attribution_basis: Literal["tracked_campaign_interaction", "unavailable"]
    revenue_basis: Literal["recognized_delivery_gross"]
    cohort_timezone: Literal["UTC"]
    attribution_rule_version: str | None = Field(min_length=1, max_length=128)
    attribution_window_days: StrictInt = Field(gt=0)
    source_version: str = Field(min_length=1, max_length=128)
    days: tuple[CommerceDayPayload, ...]


def parse_commerce_batch(payload: Mapping[str, object]) -> CommerceBatch:
    try:
        value = CommerceBatchPayload.model_validate(payload)
        if (value.attribution_basis == "unavailable") != (value.attribution_rule_version is None):
            raise ValueError("Attribution basis and rule must agree")
        return CommerceBatch(
            value.seller_id,
            value.campaign_id,
            value.product_id,
            value.external_campaign_id,
            AnalyticsWindow(value.date_start, value.date_end),
            value.observed_at,
            value.currency,
            value.attribution_rule_version,
            value.attribution_window_days,
            value.source_version,
            tuple(CommerceDay(**day.model_dump()) for day in value.days),
        )
    except ValidationError, ValueError, TypeError:
        raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE) from None
