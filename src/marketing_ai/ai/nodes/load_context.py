"""Load authorized facts and apply deterministic product eligibility before AI use."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from marketing_ai.core.errors import ErrorCode
from marketing_ai.domain.advertising.policies import (
    AdvertisingPolicyConfig,
    ProductEligibilityInput,
    product_eligibility,
)


class AuthorizedContextLoader(Protocol):
    async def load(self, *, seller_id: UUID, product_id: UUID, creative_id: UUID) -> object: ...


def _eligibility_result(
    context: object, policy: AdvertisingPolicyConfig
) -> tuple[ErrorCode, str | None] | None:
    try:
        decision = product_eligibility(
            ProductEligibilityInput(
                stock_units=getattr(getattr(context, "inventory"), "available_units"),
                gross_margin_pct=getattr(getattr(context, "product"), "gross_margin_pct"),
                orders_in_sample=getattr(getattr(context, "order_outcomes"), "orders_in_sample"),
                cancellation_rate_pct=getattr(
                    getattr(context, "order_outcomes"), "cancellation_rate_pct"
                ),
                return_rate_pct=getattr(getattr(context, "order_outcomes"), "return_rate_pct"),
            ),
            policy,
        )
    except AttributeError, TypeError, ValueError:
        return ErrorCode.UPSTREAM_INVALID_RESPONSE, None
    if decision.allowed:
        return None
    return ErrorCode.AI_POLICY_REJECTED, decision.reason_codes[0].value


async def load_context(
    state: dict[str, object],
    loader: AuthorizedContextLoader,
    policy: AdvertisingPolicyConfig,
) -> dict[str, object]:
    """Return only eligible, seller-authorized context; never defer facts to the model."""
    command = state["command"]
    seller_id = getattr(command, "seller_id")
    product_id = getattr(command, "product_id")
    creative_id = getattr(command, "creative_id")
    context = await loader.load(
        seller_id=seller_id,
        product_id=product_id,
        creative_id=creative_id,
    )
    try:
        identifiers_match = (
            getattr(context, "seller_id") == seller_id
            and getattr(getattr(context, "product"), "product_id") == product_id
            and getattr(getattr(context, "creative"), "creative_id") == creative_id
        )
    except AttributeError:
        return {"error_code": ErrorCode.UPSTREAM_INVALID_RESPONSE.value}
    if not identifiers_match:
        return {"error_code": ErrorCode.RESOURCE_NOT_FOUND.value}
    result = _eligibility_result(context, policy)
    if result is not None:
        code, reason = result
        return {"error_code": code.value, "policy_reason": reason}
    return {"context": context}
