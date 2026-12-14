Implementation: PASS
Unit Tests: PASS
Integration Tests: PASS
Security: PASS
Architecture: PASS
Regression: PASS
Overall: PASS

# P16 validation — commerce-aware profitability analytics

Reviewed on 2026-10-04 using verification executed on 2026-10-03 against the supplied P16 implementation, testing and validation prompts, `PROJECT_CONTEXT.md`, `BUSINESS_CONSTANTS.md`, and [the profitability model](profitability.md). Scope is the P16 code and necessary integration edits, not pre-existing unfinished production work or live service acceptance.

## Acceptance evidence

| Criterion | Behavioral evidence |
|---|---|
| Decimal-safe money | Integer-centime amounts and exact Fraction division; low Decimal-context and large integer tests; only final response strings are rounded |
| Commerce-derived delivery | Provider purchases and delivered counts intentionally differ in formula, API and PostgreSQL tests; provider ROAS remains informational |
| No duplicated snapshots | Concurrent independent SQL sessions race on the unique cohort/bucket key; repeated bucket preserves first captured assumption; subsequent bucket selects a correction |
| Validated analytics requests | Empty/inverted/future/expired/oversized ranges, invalid UUIDs/cursors, page bounds and unsupported extra query rejected before evidence access |

Formula checks include gross recognized delivery minus authoritative recognized reversals, retained original delivery cost after return, partial return amounts, missing COGS, zero spend/deliveries, sample boundaries and cross-cohort accounting contradictions. Each risk rate uses its own eligible denominator. Unknown or incompatible attribution and provider reporting periods suppress affected outputs; they never become invented zeros.

## Architecture, persistence and performance review

Financial invariants live in `domain/advertising/analytics.py`. Application coordinates owned evidence and collection through typed protocols. Infrastructure supplies strict internal-service mapping and SQL; presentation parses/authorizes, calls use cases and maps selected fields. Imports introduce no I/O, settings load or new package/service.

Migration `0008_analytics_snapshots` extends P15 performance evidence without fabricating legacy purchase/timezone data and adds normalized commerce snapshots. Disposable PostgreSQL verifies full upgrade/schema agreement and existing migration behavior. The composite tenant/campaign foreign key, unique cohort/bucket key and nonnegative value checks complement application validation. Repositories leave commit/rollback to callers.

Latest-per-day PostgreSQL queries batch all campaign bindings in the selected page. They select cumulative provider observations and commerce revisions before aggregation; there is no query per campaign for evidence. A cursor ownership lookup adds one bounded lookup when present. Seller/campaign/date/observation indexes support these queries, and retention uses bounded skip-locked deletion. No production load benchmark or immutable cross-page report snapshot is claimed.

The worker commits Meta before attempting commerce. A real PostgreSQL worker-composition test injects an Orders timeout: one Meta row remains and commerce remains empty. Retry reads that durable duplicate, collects the commerce lookback and does not issue another Meta read. External I/O occurs before the short parent lock used for validated bulk persistence. Cancellation rolls back uncommitted commerce and propagates; canonical retryable errors retain the existing bounded Celery policy.

## Security and observability review

All analytics routes require verified `ads.read`; anonymous, management-only and foreign-seller requests exercise 401/403/404. Repository queries and current external bindings are seller-scoped. A database foreign-key test rejects foreign-seller attachment. Analytics outputs contain aggregate facts/provenance only; the strict Orders contract rejects unknown fields, PII extras, malformed money and identity mismatches. Existing transport preserves protected header-only service identity and request/correlation tracing. No raw response, token or customer row is persisted or logged here.

Commerce success/duplicate/unavailable/failure counts and latency use only bounded outcome labels. The logging formatter admits the controlled completion event and validated safe identifiers, not arbitrary upstream payloads. Metrics remain process-local like P15; deployment export/aggregation is not introduced.

## Applicability of the testing prompt's conditional cases

| Case | Applies? Why and evidence |
|---|---|
| Invalid/missing identifiers/configuration | Yes: query/path/task IDs and positive configured limits are validated; existing configuration/worker suites cover missing operational fields |
| Budget maximum, budget changes, stock mutation | No new action in P16: analytics only reads/collects measurements. Prior domain/publication/policy suites run as regressions |
| Seller instruction length, LLM output or prompt injection | No P16 LLM or seller-text flow exists. Aggregate schemas are untrusted and strict; prior AI safety suites remain in the regression run |
| Invalid state/binding | Yes: owned published external binding is required for worker collection and rechecked before persistence; existing P15 tests exclude unpublished/reconciliation executions |
| Timeout, outage, malformed response, rate limit | Yes: Orders/Meta doubles and contract checks prove safe failures without fabricated snapshots; partial worker failure uses real PostgreSQL |
| Expired Meta credentials | Applies to the unchanged Meta-read half: existing connection/performance-reader tests remain regression evidence. No new OAuth or credential authority is added by P16 |
| Admin path capability | No admin endpoint is introduced; all three routes are verified seller read APIs |
| Concurrency/idempotency/partial success | Yes: real concurrent insertion, repeated bucket, correction/rollback and worker Meta-commit/Orders-retry checks |
| Redis/Celery integration | Existing composition remains relevant: isolated real Redis/container tests run separately, while the P16 partial-source transaction test controls coordination to isolate PostgreSQL durability |

## Operational prerequisites and limits

The [Orders campaign aggregate contract](p16-orders-analytics-contract.md) is an explicit client extension. A real Orders owner must implement/confirm its endpoint, interaction attribution rule, unique assignment, recognized reversal and COGS semantics. An arbitrary nonempty rule string does not prove business approval. Meta must supply verifiable UTC reporting-day boundaries to combine its daily totals with UTC commerce cohorts. Unknown/different periods remain unavailable; conversion from daily aggregates is unsupported.

Scheduled commerce refresh covers only the configured attribution lookback. Historical corrections after that lookback need an agreed repair/backfill workflow; P16 is not an accounting/audit system. Contribution remains estimated under the captured MVP delivery-cost assumption and must not be labeled complete net profit. Safe local checks do not certify real Meta/Orders results or authorize live campaign writes.

## Commands and final results

| Command / check | Result |
|---|---|
| `uv run --locked ruff check .` | PASS |
| `uv run --locked ruff format --check .` | PASS; 254 Python files formatted |
| `uv run --locked mypy src tests` | PASS; 199 source files checked |
| `uv run --locked pytest -q` | 618 passed; 59 infrastructure tests deselected by the default marker |
| `uv run --locked pytest -q -m database` | 54 passed; disposable real PostgreSQL |
| `uv run --locked pytest -q -m container` | 5 passed; isolated image, real Redis and Celery checks |
| Learning-document review | 24 ordered mandatory sections, 12 answered interview questions, existing file paths, six syntax-checked shell blocks and valid JSON example |
| `git diff --check` | PASS |

The 59 default deselections are exactly the 54 database and 5 container tests executed separately; no critical infrastructure test is left skipped. New route/table additions required extending existing exact inventory assertions in unit/image/migration checks; assertions were retained rather than weakened. All demonstrated failures were resolved and the relevant suites rerun.

The locked environment is used; database fixtures and container checks are disposable and preserve development volumes. The phase review is PASS for the implemented safe analytics behavior. This is not approval of a production launch, unverified source attribution, or a later implementation phase without that phase's own requirements.
