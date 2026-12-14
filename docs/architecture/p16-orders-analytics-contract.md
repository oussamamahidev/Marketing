# P16 Orders aggregate contract

This document describes the **read contract added to the marketing client**, not an endpoint verified to exist in the deployed Orders service. The Orders owner must implement or confirm it and approve its attribution semantics before live profitability can be accepted. The existing P06 product-risk endpoint remains unchanged and cannot substitute for campaign attribution. See [the binding profitability model](profitability.md) and [the P16 learning chapter](../learning/P16-commerce-profitability-analytics.md).

## Request

```text
GET /v1/sellers/{seller_id}/campaigns/{campaign_id}/commerce-outcomes
```

The client supplies `product_id`, `external_campaign_id`, `date_start`, `date_end`, `as_of`, `attribution_window_days`, and `cohort_timezone=UTC`. `campaign_id` is the marketing draft/campaign UUID, not the Meta identifier. Dates form a half-open range: include the start, exclude the end. The worker requests the configured attribution lookback ending the day after the original task bucket's UTC date. `as_of` is the actual collection timestamp, so a later retry can include subsequently observed fulfillment for that same cohort.

Existing internal transport supplies the protected service identity, requested seller header, request/correlation identifiers, configured deadline and bounded GET retries. Credentials belong in protected headers, never query parameters. Shared deployments use the existing HTTPS origin rules.

## Response schema

`CommerceBatchPayload` and `CommerceDayPayload` in `infrastructure/integrations/orders/analytics.py` are the executable schema. Unknown fields are rejected, including customer data. The following is the field contract rather than a deployable sample with arbitrary policy values:

| Batch field | Meaning |
|---|---|
| `seller_id`, `campaign_id`, `product_id`, `external_campaign_id` | Echo the exact requested identity tuple; mismatch rejects the response |
| `date_start`, `date_end` | Echo the exact requested half-open range |
| `observed_at` | A timezone-aware source observation time no later than requested `as_of` |
| `currency` | `MAD`; no foreign exchange conversion |
| `attribution_basis` | `tracked_campaign_interaction` or `unavailable` |
| `attribution_rule_version` | Nonempty, bounded source-approved rule version, or null when attribution is unavailable |
| `attribution_window_days` | Exact requested `PROFITABILITY_ATTRIBUTION_WINDOW_DAYS` |
| `revenue_basis` | `recognized_delivery_gross` |
| `cohort_timezone` | `UTC` |
| `source_version` | Nonempty, bounded Orders aggregate revision/version identifier |
| `days` | Exactly one normalized entry per requested UTC cohort date; no gaps or duplicate dates |

All day fields must be present; a nullable field can explicitly carry `null`:

| Day field | Meaning |
|---|---|
| `cohort_date` | Date of the source-approved tracked campaign interaction cohort |
| `placed` | Orders uniquely assigned to this cohort |
| `confirmed` | Confirmed orders, or null if the stage is not available |
| `shipped` | Orders reaching shipment |
| `delivered` | Orders with recognized delivery, retaining original delivery count after a subsequent return |
| `cancelled` | Source-defined pre-delivery cancellations in the confirmation-eligible cohort |
| `returned` | Returns/refusals counted as risk in the delivery-attempted cohort |
| `pending` | Source-defined unresolved orders; null means unresolved coverage is unknown |
| `confirmation_eligible` | Denominator specifically eligible for cancellation measurement |
| `delivery_attempted` | Denominator specifically eligible for return/refusal measurement |
| `delivered_revenue_centimes` | Gross recognized revenue on delivery before explicitly recognized return reversals |
| `returned_revenue_centimes` | Revenue reversals for previously recognized deliveries only |
| `cogs_centimes` | Authoritative attributed COGS after source-approved inventory/cost reversals; null if unavailable |
| `complete` | Whether the source considers the cohort's accounting/outcome coverage complete at observation |

Counts and money must be nonnegative integers below the PostgreSQL signed BIGINT ceiling. Booleans, fractions, floats and numeric strings are rejected. `complete` is a strict boolean. Recognized zero is `0`; missing measurement is `null`. No names, emails, addresses, phone numbers, order identifiers or raw order rows are accepted.

If attribution is unavailable, `attribution_rule_version` must be null, each day's numeric fact must be null, and `complete` must be false. A missing endpoint or a malformed response is an upstream failure, not an all-zero measurement.

## Semantics the Orders owner must establish

The marketing service deliberately does not invent an attribution algorithm. Orders must define and version which tracked interaction anchors the cohort, how an order is assigned when several campaigns have eligible interactions, how the configured attribution window is applied, and how duplicate fulfillment, return and inventory events are normalized. An order must not be counted in competing campaign cohorts contrary to the agreed rule.

The marketing service verifies identity, shape, coverage, currency and rule consistency. A nonempty rule string alone is not proof that a deployed rule has been reviewed. The service integration acceptance record must establish the actual rule and compare known order outcomes against the aggregate.

Refusal before delivery can increase the returned-risk counter but must not reverse unrecognized revenue or remove delivery COGS that never existed. A post-delivery return reverses only the amount actually recognized and reversed by Orders. Its original delivery remains counted for delivery-cost estimation. Marketing does not infer returned inventory recovery from the return count.

## Periods and revisions

Meta snapshots are reporting-day cumulative observations. Reads select the latest observation for each reporting date, never sum cadence buckets. P16 accepts an optional `reporting_timezone` from the Meta insights contract; legacy records remain unknown. Cross-source delivered ROAS, cost per delivered order and estimated contribution require the selected Meta observations to report `UTC`, matching the commerce cohort boundary. A different/unknown timezone leaves these combined metrics unavailable. Converting daily totals to UTC without sub-day source facts is unsupported.

Each commerce observation stores its Orders source version, attribution rule/window, the delivery-cost assumption converted from `DELIVERY_COST_PER_ORDER_MAD`, and a digest of formula/delivery-cost/window/confidence configuration. Replaying the same campaign/cohort/bucket preserves the first accepted observation. A later bucket can store a revised view of an earlier cohort. Reads choose the latest visible revision per cohort at request time; they do not add revisions.

The configured lookback is bounded. Fulfillment or accounting revisions after a cohort leaves that lookback are not automatically refreshed by P16. Historical repair requires an explicitly agreed/backfilled integration workflow; an audit ledger or complete accounting system is not added here.

## Acceptance with the real services

Verify service authentication and seller scope first. Then compare a source-approved tracked cohort containing delivery, refusal, partial return, unresolved orders and missing COGS against both the aggregate payload and the marketing API. Confirm net revenue and spend cover the same period and that the Meta adapter really reports UTC boundaries. Repeat collection in one bucket, then in a later bucket after a known correction. Retain safe IDs, timestamps and aggregate revisions as evidence; never retain credentials or customer-level records in marketing logs.

Repository, HTTP contract-double and isolated container checks validate the local implementation. They do not replace this real Orders/Meta acceptance.
