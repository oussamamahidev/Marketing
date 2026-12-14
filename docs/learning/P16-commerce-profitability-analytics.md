# P16 — Performance snapshots and commerce-aware profitability analytics

Read [the project guide](PROJECT_GUIDE.md), [P15 background synchronization](P15-background-performance-sync.md), and [the binding profitability specification](../architecture/profitability.md) alongside this chapter. The [Orders contract](../architecture/p16-orders-analytics-contract.md) explains the new service integration prerequisite; [validation evidence](../architecture/p16-validation.md) records local verification. This chapter describes implemented P16 code, not a claim of live Orders/Meta acceptance or production readiness.

## 1. What We Built

P16 answers a concrete seller question: how much advertising produced **recognized delivered commerce revenue**, and what estimated contribution remains after advertising, delivery and product costs? Meta's purchase counter cannot answer this question for cash-on-delivery commerce: a reported conversion may later be cancelled, refused or returned.

Before this phase, P15 stored cumulative daily Meta observations at scheduled cadence buckets. After P16, the worker also collects normalized Orders cohorts when Orders is configured, PostgreSQL retains their revisions, and three authenticated APIs return bounded summaries/daily views. Formulae operate on integer centimes and exact ratios. Responses explicitly mark unavailable, estimated and provisional results.

```text
P15 owned Meta observations + P06 trusted service transport
    ↓
P16 validated Orders cohorts + captured assumptions + daily selection
    ↓
Seller-scoped analytics with provenance and exact money
    ↓
Evidence that later diagnosis can explain without inventing finances
```

The delivery-cost setting remains the centralized MVP assumption approved by the user. Its default must be revisited with real Maroc Affiliate data before production. This implementation captures its value per observation; it does not distribute a new hard-coded default through formulae.

## 2. Objectives of This Phase

| Category | Requirement and implementation | Why it matters |
|---|---|---|
| Functional | Collect placed, optional confirmed, shipped, delivered, cancelled, returned and pending counts, recognized revenue/reversals and available COGS | Explain fulfillment rather than provider conversions |
| Functional | Calculate separate provider ROAS, delivered ROAS, cost per delivered order, risk rates, contribution and breakeven | Different measurements answer different questions |
| Architecture | Framework-independent formulae in the domain; typed application services; infrastructure adapters; thin routes | The same business calculation can serve HTTP and later diagnosis |
| Security | Verified `ads.read`, seller-scoped queries, composite snapshot tenant keys, aggregate-only external schemas | Prevent cross-seller access and order-level PII leakage |
| Reliability | Unique cohort/bucket insertion, source/configuration provenance, late revisions and separate Meta/Orders commits | Retry and evolving fulfillment must not duplicate or erase evidence |
| Testing | Formula, malformed contract, HTTP abuse, concurrent PostgreSQL and worker partial-failure checks | Prove behavior at the boundaries where misleading analytics arise |

Date spans use `SYNC_BACKFILL_MAX_DAYS`, history availability uses `PERFORMANCE_SNAPSHOT_RETENTION_DAYS`, page sizes use `DEFAULT_PAGE_SIZE`/`MAX_PAGE_SIZE`, and rate confidence uses `MIN_ORDERS_FOR_RATE_CONFIDENCE`. No additional business limit was invented.

## 3. Files Created

Paths below are relative to the repository root.

| File | Purpose | Layer | Used By |
|---|---|---|---|
| `src/marketing_ai/domain/advertising/analytics.py` | Exact facts, metric availability and profitability formulae | Domain | Analytics application services |
| `src/marketing_ai/application/analytics/__init__.py` | Analytics application package | Application | Python imports |
| `src/marketing_ai/application/analytics/metrics.py` | Windows, evidence, repository protocol and read use cases | Application | HTTP composition |
| `src/marketing_ai/application/analytics/profitability.py` | Application-facing exports of pure domain calculations | Application | Summary calculation |
| `src/marketing_ai/application/analytics/commerce.py` | Commerce reader/storage protocols, validation and sync use case | Application | Worker |
| `src/marketing_ai/infrastructure/database/models/analytics.py` | Typed commerce snapshot table | Infrastructure | Repository and Alembic |
| `src/marketing_ai/infrastructure/database/repositories/analytics.py` | Owned reads, latest-day selection, bulk insert and retention | Infrastructure | Read/sync application services |
| `src/marketing_ai/infrastructure/integrations/orders/analytics.py` | Strict aggregate-only Orders payload mapping | Infrastructure | Orders client |
| `src/marketing_ai/api/v1/analytics.py` | Authenticated analytics endpoints and dependency composition | Presentation | API router |
| `src/marketing_ai/api/schemas/analytics.py` | Query/output schemas and exact ratio formatting | Presentation | Analytics endpoints |
| `migrations/versions/0008_analytics_performance_snapshots.py` | Extend P15 performance evidence and create commerce snapshots | Persistence migration | Alembic |
| `tests/support/analytics.py` | Synthetic owned analytics evidence | Test support | Unit, contract, API and PostgreSQL checks |
| `tests/unit/analytics/test_profitability.py` | Financial and denominator edge cases | Unit tests | Pytest |
| `tests/unit/analytics/test_commerce_sync.py` | Sync validation, deduplication and uncertainty | Unit tests | Pytest |
| `tests/contract/internal/test_orders_analytics_contract.py` | Transport/response scope, shape and privacy contract | Contract tests | Pytest |
| `tests/integration/analytics/test_snapshot_repository.py` | Real PostgreSQL revisions, tenancy, concurrency and worker recovery | Integration tests | Database-marked Pytest |
| `tests/api/test_analytics.py` | Authorized HTTP reads, pagination and bounds | API tests | Pytest |
| `docs/architecture/p16-orders-analytics-contract.md` | Explicit service extension and acceptance prerequisites | Documentation | Orders/marketing developers |
| `docs/architecture/p16-validation.md` | P16 testing and review evidence | Documentation | Reviewers |
| `docs/learning/P16-commerce-profitability-analytics.md` | Implementation and theory teaching document | Documentation | Developer |

### Domain and application calculation files

**Purpose:** define the meaning of a financial result. **Responsibility:** `CommerceDay` validates normalized facts; `calculate_profitability` produces typed `Metric` values; `summarize` establishes usable evidence and provenance. **Must NOT do:** import FastAPI/SQLAlchemy, call Orders, match customers, or decide external campaign actions. **Main components:** `CommerceEvidence`, `ProfitabilityMetrics`, `AnalyticsWindow`, read use cases. **Dependencies:** Python/domain/core values only. **Used by:** HTTP summaries and tests; later consumers can reuse the same facts.

### Commerce sync and Orders mapping files

**Purpose:** turn an explicitly attributed external aggregate into safe durable observations. **Responsibility:** require the exact requested identity/range, typed normalized values, complete date coverage and versioned attribution. **Must NOT do:** invent a conversion-to-delivery relationship or commit from the repository. **Main components:** `CommerceBatch`, `CommerceOutcomeReader`, `SyncCommerceSnapshots`, `CommerceBatchPayload`, `parse_commerce_batch`. **Dependencies:** application protocols, domain facts and existing internal transport. **Used by:** worker composition; unit/contract checks validate the boundary.

### Persistence files

**Purpose:** retain evidence independently of Redis and task acknowledgements. **Responsibility:** enforce unique tenant/cohort/bucket identity, efficient latest revisions and atomic bulk insertion. **Must NOT do:** issue external HTTP, calculate domain profitability or silently commit. **Main components:** `CampaignCommerceSnapshotModel`, `CampaignAnalyticsRepository`, revision `0008_analytics_snapshots`. **Dependencies:** SQLAlchemy/PostgreSQL and application/domain values. **Used by:** Alembic, analytics routes and worker.

### API files

**Purpose:** present owned aggregate analytics safely. **Responsibility:** parse query dates/cursors, authorize, call a use case and map selected output fields. **Must NOT do:** fetch Orders synchronously, expose tokens/order rows, or recompute finance using rounded strings. **Main components:** query models, `AnalyticsOut`, `MetricOut`, `analytics_output`, the three routes. **Dependencies:** FastAPI/Pydantic and application/domain types; composition creates the repository. **Used by:** sellers through the registered API; API tests exercise actual read services with owned evidence.

## 4. Files Modified

| File | What Changed | Why |
|---|---|---|
| `src/marketing_ai/domain/advertising/meta_gateway.py` | Optional purchase value, purchase count and reporting timezone on insights | Preserve provider information without equating it with delivery |
| `src/marketing_ai/infrastructure/integrations/meta/schemas.py` | Bounded optional normalized insights fields | Reject malformed provider values |
| `src/marketing_ai/infrastructure/integrations/meta/gateway.py` | Map the optional fields into typed insights | Keep transport details outside application logic |
| `src/marketing_ai/application/campaigns/sync_performance.py` | Validate optional count/value/timezone fields | Prevent unsafe metrics entering persistence |
| `src/marketing_ai/infrastructure/database/models/performance.py` | Nullable optional metrics/timezone and reporting-date index | Retain legacy rows as unknown and support daily selection |
| `src/marketing_ai/infrastructure/database/repositories/performance.py` | Persist new optional insights values | Keep existing snapshot deduplication behavior |
| `src/marketing_ai/infrastructure/integrations/orders/client.py` | Add campaign commerce aggregate read through existing transport | P06 product outcomes alone lack campaign attribution |
| `src/marketing_ai/workers/campaign_sync.py` | Collect Orders after Meta commit, resume on duplicate, prune commerce, record bounded outcomes | Recover partial source failures without repeating successful Meta reads |
| `src/marketing_ai/core/logging.py` | Allow the controlled commerce completion event | Safe observability without raw payloads |
| `src/marketing_ai/api/v1/router.py` | Register analytics router | Expose the authorized read capability |
| `migrations/env.py` | Register analytics model metadata | Compare actual migrated schema against all models |
| `tests/integration/database/test_migrations.py` | Expect the new table | Preserve schema-inventory regression checks |
| `tests/unit/test_database.py` | Expect commerce metadata and the new single migration head | Keep structural contracts accurate |
| `tests/unit/test_imports.py` | Expect three analytics OpenAPI paths | Detect missing/accidental routes |
| `tests/integration/test_container.py` | Expect the analytics paths from the packaged image | Preserve the exact production-image route inventory |
| `README.md` | P16 behavior, current migration head and links | Installation guidance follows current code |
| `docs/learning/README.md` | Add current chapter and update implemented scope | Give the reader a coherent path |
| `docs/learning/PROJECT_GUIDE.md` | Current P16 architecture, table and limitations | Separate implementation from future diagnosis |
| `docs/learning/PROMPT_ROADMAP.md` | Link implemented P16; remaining phases start at P17 | Avoid describing completed work as planned |
| `docs/learning/MANUAL_WALKTHROUGH.md` | Current schema checkpoint and analytics reads | Permit running-stack checks beyond health endpoints |

Earlier uncommitted phase changes were preserved. P16 introduces no dependency/package, new service, broker or AI capability.

## 5. Architecture Explanation

```text
GET /api/v1/analytics/campaigns/...       P15 Celery campaign sync
       │ verified SellerContext                 │
       ▼                                        ▼
Get/List/DailyCampaignAnalytics          Meta snapshot commit
       │                                        │
       ▼                                        ▼
AnalyticsRepository protocol            SyncCommerceSnapshots
       ▲                                  │ reader protocol
       │                                  ▼
CampaignAnalyticsRepository             OrdersClient + strict mapper
       │                                  │ validate; no customer rows
       ▼                                  ▼
PostgreSQL latest/day reads              Bulk commerce insert + commit
       │
       ▼
summarize → domain calculate_profitability → selected response schema
```

The application defines narrow repository/reader protocols; infrastructure implements them. That is dependency inversion: use cases depend on capabilities, not a particular SQL query or HTTP library. Infrastructure is allowed to know application/domain values. Domain formulae know neither databases nor frameworks.

Routes assemble dependencies and translate SQL failures, while read use cases select owned evidence and invoke domain calculations. Worker composition owns client lifetime and explicit transactions. Meta and commerce are committed separately because an Orders outage must not erase a valid provider observation. PostgreSQL remains authoritative; Redis still provides only P15 queue/coordination. No LLM participates in financial calculation or attribution.

## 6. Request / Data Flow

For an analytics read:

1. P02 middleware creates safe request/correlation identifiers.
2. P04 verifies identity and requires `ads.read`; the seller comes from trusted context.
3. A strict query model parses dates, optional cursor and page size; unknown parameters fail validation.
4. The use case validates the half-open range against configured span/history limits and verifies ownership.
5. The repository loads current campaign bindings and performs batched latest-observation queries for the requested dates.
6. `summarize` checks date coverage, currency, attribution compatibility and reporting timezone.
7. Domain formulae calculate exact known values and explicit unavailable reasons.
8. Output mapping exposes aggregate facts, exact rational values, labels, provenance and provisional flags.

For scheduled collection:

1. Existing P15 dispatch sends only safe IDs and the original bucket.
2. Worker verifies the owned published campaign and existing connection/read controls.
3. Meta observation is read/validated and committed, or already exists for that bucket.
4. If Orders is configured, commerce sync requests its normalized attributed lookback.
5. Batch validation checks identities, dates, source observation time, values, currency and attribution.
6. The service rechecks the campaign binding. Repository locks the owned parent, rechecks it and bulk inserts all cohorts with conflict handling.
7. Worker commits commerce. Failure rolls back commerce and propagates the canonical retryable error when applicable.
8. Retrying the same bucket skips committed Meta evidence and fills the missing commerce batch. A later bucket refreshes older cohorts still in the lookback.

## 7. Theory You Need to Understand

### Cohorts and attribution

**Definition:** a cohort groups records by a shared starting event; attribution assigns an outcome to an eligible interaction/campaign. **Why it exists:** delivery can happen days after advertising or order placement. **How we use it here:** Orders owns a versioned tracked-interaction rule and UTC cohort dates. **What could go wrong:** joining today's delivery date to today's ad spend falsely assigns late outcomes; matching customer text would add privacy and correctness risks.

### Measurement time versus event/cohort time

**Definition:** event time describes when the underlying activity occurred; observation time describes when we learned about it. **Why it exists:** external systems correct and fulfill historical records. **How we use it here:** cohort/reporting date and `observed_at` are distinct; later snapshots revise the same cohort. **What could go wrong:** summing revisions duplicates facts, while overwriting loses the explanation of earlier observations.

### Cumulative counters versus increments

**Definition:** a cumulative observation already contains earlier activity in its reporting interval. **Why it exists:** Meta returns daily totals at successive collection times. **How we use it here:** PostgreSQL selects one latest row per reporting day, then sums across distinct days. **What could go wrong:** adding an early-day spend total to its later cumulative total double-counts the early spend.

### Exact financial representation

**Definition:** integer minor units represent money; a rational number represents division without approximation. **Why it exists:** binary floating point cannot exactly represent many decimal amounts; even Decimal division can depend on precision context. **How we use it here:** money remains integer centimes and ratios are `Fraction`; integer rounding creates six-decimal transport strings. **What could go wrong:** rounding during accumulation changes contribution or threshold interpretation. Exact numerator/denominator accompany displayed ratios.

### Missing data and three-valued knowledge

**Definition:** known zero, known positive/negative value and unknown are different states. **Why it exists:** absence of Orders evidence does not prove no deliveries or no COGS. **How we use it here:** nullable facts plus metric status/reason; a missing day makes its range aggregate unknown. **What could go wrong:** defaulting null costs to zero falsely makes campaigns profitable.

### Eligible denominators and sample confidence

**Definition:** a rate's denominator is the population that could experience its numerator event. **Why it exists:** all placed orders are not necessarily delivery attempts. **How we use it here:** cancellation uses `confirmation_eligible`, return/refusal uses `delivery_attempted`; each is checked against configured minimum sample. **What could go wrong:** a shared unrelated denominator understates risk, and tiny samples create misleading certainty. The implementation applies a sample gate, not a statistical confidence interval.

### Idempotency and transactional uniqueness

**Definition:** repeating the same logical collection does not create an additional result. **Why it exists:** acknowledgements can be lost and workers can race. **How we use it here:** PostgreSQL unique keys plus `ON CONFLICT DO NOTHING`, with one transaction for a cohort batch. **What could go wrong:** a Redis-only lock disappears and duplicate observations inflate analytics. The lock is not the durable invariant.

### Keyset pagination and batch queries

**Definition:** a cursor resumes after an ordered key; a batch query loads many requested entities together. **Why it exists:** offset scans and one query per campaign grow expensive. **How we use it here:** UUID ordering for campaign pages, date ordering for daily pages, two latest-observation queries for the selected campaign page. **What could go wrong:** N+1 queries and unbounded ranges overload PostgreSQL. Pagination is stable by key but is not an immutable cross-request report snapshot.

## 8. Practical Implementation Explanation

`CommerceDay` receives already normalized counts and centimes from Orders. It rejects bool-as-int, negative/fractional/overflowing values and counters exceeding known eligible cohorts. It deliberately does not infer COGS or revenue from a product price or return count.

For a compatible, fully covered range, formulae are:

```text
net recognized revenue = delivered gross revenue − recognized return reversals
provider ROAS           = Meta purchase value / Meta spend
delivered-order ROAS    = net recognized revenue / aligned ad spend
cost per delivered     = aligned ad spend / recognized delivered count
cancellation percent   = cancelled × 100 / confirmation-eligible count
return percent         = returned × 100 / delivery-attempted count
estimated delivery     = sum(delivered count × captured delivery cost per cohort)
estimated contribution = net revenue − ad spend − estimated delivery − authoritative COGS
breakeven delivered ROAS = net revenue / (net revenue − COGS − estimated delivery)
```

Breakeven requires positive net revenue and a positive contribution before advertising. Delivery-dependent amounts and breakeven are estimated because the delivery cost is an assumption. Contribution is not complete accounting net profit. Missing COGS suppresses contribution and breakeven, but need not suppress known delivered revenue. Zero spend suppresses ROAS; it can still permit a known contribution calculation. Zero delivered orders suppresses cost per delivered order.

A refusal before recognition adds risk without subtracting nonexistent revenue. A partial post-delivery return reverses only its authoritative amount. The original delivered count still incurs captured delivery cost. Source-authoritative COGS is used as supplied; marketing does not invent inventory reversals. Reversals greater than gross revenue in any one cohort make financial outputs unavailable even if another cohort could hide that inconsistency in a sum.

`configuration_version` hashes formula version, captured delivery cost, attribution window and confidence setting. This is provenance, not an authorization signature. A replay preserves the earlier captured cost. A later observation stores current configuration alongside its new source revision; readers can see multiple contributing versions.

`summarize` requires one row per requested day before it exposes full-range totals. It does not prorate missing days. If Meta timezone is unknown/different from UTC, combined spend/commerce metrics are unavailable, while separately measured source facts remain visible. `provisional` flags incomplete coverage, unresolved outcomes, partial-day provider observations and period uncertainty.

## 9. Important Classes, Functions, Interfaces, and Schemas

| Name | Type | File | Responsibility |
|---|---|---|---|
| `CommerceDay` | Frozen domain value | `domain/advertising/analytics.py` | Normalized per-cohort facts/invariants |
| `Metric`, `MetricStatus`, `MetricReason` | Value/enums | Same domain file | Exact result and availability explanation |
| `calculate_profitability` | Pure function | Same domain file | Deterministic financial/risk formulae |
| `AnalyticsWindow`, `AnalyticsLimits` | Values | `application/analytics/metrics.py` | Half-open dates and centralized bounds |
| `AnalyticsRepository` | Protocol | Same application file | Owned lookup/list/evidence capabilities |
| `GetCampaignAnalytics` | Use case | Same application file | Owned range summary |
| `ListCampaignAnalytics` | Use case | Same application file | Bounded campaign summary page |
| `GetCampaignDailyAnalytics` | Use case | Same application file | Bounded daily series including unknown days |
| `CommerceBatch` | Frozen value | `application/analytics/commerce.py` | Versioned source batch and identity |
| `CommerceOutcomeReader`, `CommerceSnapshotRepository` | Protocols | Same commerce file | Collection/storage boundaries |
| `SyncCommerceSnapshots`, `validate_batch` | Use case/function | Same commerce file | Recheck binding, validate and store |
| `CampaignCommerceSnapshotModel` | SQLAlchemy model | `database/models/analytics.py` | Commerce evidence schema |
| `CampaignAnalyticsRepository` | Repository | `database/repositories/analytics.py` | Tenant-aware SQL implementation |
| `CommerceBatchPayload`, `CommerceDayPayload` | Strict schemas | `integrations/orders/analytics.py` | Untrusted aggregate boundary |
| `MetricOut`, `AnalyticsOut`, query models | Pydantic schemas | `api/schemas/analytics.py` | Safe transport contract |
| `sync_commerce_observation` | Composition function | `workers/campaign_sync.py` | Client/session commit/rollback/metrics |

The application-facing `profitability.py` explicitly exports the domain function rather than duplicating finance in a second layer. API formatting is the only place where ratios become strings; persisted financial facts remain integers.

## 10. Database Changes

Revision `0008_analytics_snapshots` follows `0007_performance_snapshots`. It preserves the existing P15 table and adds nullable `purchase_value_centimes`, `purchases`, `reporting_timezone` plus a reporting-date index and nonnegative optional-value check. Existing rows stay valid; absent provider facts/timezone are unknown.

New `campaign_commerce_snapshots` stores UUID identity, owned/external campaign binding, cohort date, timezone-aware observation/bucket timestamps, currency, source/attribution/configuration versions, captured delivery cost, nullable BIGINT counters/revenue/reversals/COGS, and completeness. The primary key is `snapshot_id`; unique `(seller_id, campaign_id, cohort_date, time_bucket)` prevents repeated collection. Composite `(seller_id, campaign_id)` references the draft's seller/draft identity, preventing foreign-seller attachment at the database layer.

```text
campaign_drafts (seller_id, draft_id)
       ├──< campaign_performance_snapshots (seller_id, campaign_id)
       └──< campaign_commerce_snapshots    (seller_id, campaign_id)
```

Indexes support seller/campaign/cohort/observation selection and bucket retention. PostgreSQL `DISTINCT ON` picks the latest observation with deterministic bucket/UUID tie-breaking. Binding predicates include external identifiers so evidence from another provider binding is not silently mixed.

Repository methods never commit. Bulk commerce insertion is one transaction; the owned draft is locked only for persistence/rechecking, after external I/O. Retention deletes are bounded and use skip-locked selection. Downgrade removes P16 additions, preserving P15 structures, but loses P16 evidence; do not downgrade a working database casually.

## 11. API Changes

All endpoints require the existing verified identity and `ads.read`. Seller scope is derived from trusted context; there is no seller override query. Range queries require `date_start` and exclusive `date_end` as ISO dates.

| Endpoint | Use case | Request / response |
|---|---|---|
| `GET /api/v1/analytics/campaigns` | `ListCampaignAnalytics` | Dates, optional UUID `cursor` and integer `limit`; `items` and nullable UUID `next_cursor` |
| `GET /api/v1/analytics/campaigns/{campaign_id}` | `GetCampaignAnalytics` | Dates and UUID path; one `AnalyticsOut` |
| `GET /api/v1/analytics/campaigns/{campaign_id}/daily` | `GetCampaignDailyAnalytics` | Dates, optional date `cursor` and `limit`; daily `items` and nullable date `next_cursor` |

Campaign cursor resumes after the UUID; daily cursor resumes after the returned date. The daily range remains the original requested range on later pages. It includes requested days without evidence as unavailable, not fake zero rows. Current only daily granularity is supported; an extra `granularity=hour` parameter is rejected rather than silently ignored.

Successful reads return 200, including an empty owned campaign list or an owned campaign with missing measurements. Errors use the P02 canonical envelope and request ID: malformed/invalid date, cursor, bounds or extra query 422; missing identity 401; insufficient permission 403; missing/foreign campaign 404; database unavailable 503. Upstream 502/504 affect worker collection, not synchronous analytics reads, which only use PostgreSQL.

Example metric shape, illustrating exact representation rather than an operational fixture:

```json
{"value":"1.500000","unit":"ratio","status":"AVAILABLE","reason":null,"numerator":3,"denominator":2}
```

An unavailable metric carries null `value` and a reason; an estimated amount carries `ESTIMATED`. Provider purchase metrics always carry the informational label. Response timestamps, day coverage, completeness/provisional flags, source/configuration/attribution versions and reporting timezones allow consumers to assess evidence.

## 12. Security Considerations

P04 authentication/permissions prevent anonymous access and require read privilege even if a token has management-only privilege. All campaign/list/cursor/evidence queries include seller scope. Application services also reject injected foreign campaign values. Composite foreign keys prevent attaching Seller B evidence to Seller A's campaign through SQL.

Orders schema allowlists aggregate fields and rejects unknown payload keys, including customer email. Typed fixed SQL expressions avoid string-built SQL. Fixed service-origin transport and existing header-only service authentication remain in use. No provider token, protected credential reference, raw response or customer row appears in analytics output. Logs allow controlled outcomes and approved canonical IDs; Prometheus labels contain only outcomes.

This phase performs reads and snapshot writes, not ad mutations. It does not change approval, budget, stock, token encryption, OAuth expiry or publication permission rules. Provenance is evidence about calculations, not a new authority to act.

## 13. Error Handling

| Failure | Expected Behavior | Why |
|---|---|---|
| Missing/foreign campaign | Canonical tenant-scoped 404 | Avoid ownership disclosure |
| Invalid date/page/cursor or unsupported query | Canonical 422 | Bound work and reject ambiguous requests |
| No observations or missing cohort day | 200 with unavailable metrics/coverage | Missing measurement is a valid report state |
| Unknown/incompatible attribution | Commerce-derived values unavailable | A product-level total cannot establish campaign delivery |
| Unknown/non-UTC provider timezone | Combined spend/commerce metrics unavailable | Prevent misaligned date arithmetic |
| Zero spend / zero delivered | Undefined ratios unavailable | Division by zero is not meaningful infinity/zero |
| Missing COGS | Contribution/breakeven unavailable | Do not fabricate zero cost |
| Contradictory recognized reversals | Financial outputs unavailable | Do not hide bad accounting across cohorts |
| Malformed/mismatched Orders payload | Safe upstream 502; no commerce insertion | Treat external facts as untrusted |
| Orders timeout/outage | Canonical error, rollback commerce; bounded worker retry when applicable | Preserve the preceding Meta commit |
| Binding changed during collection | Canonical state conflict | Collected evidence belongs to the original binding |
| Database error | Canonical 503 | No stack traces or driver payloads |
| Cancellation | Rollback uncommitted commerce and propagate | Never pretend an interrupted collection succeeded |

```text
External payload / SQL failure
    → controlled ApplicationError or repository failure
    → worker retry / HTTP error handler
    → safe code, request ID and bounded lifecycle event
```

## 14. Testing Strategy

**Unit tests:** exact separate provider/delivered ROAS, negative contribution, zero denominator, missing revenue/COGS, recognized reversals, refusals, captured cost assumptions, low Decimal context, invalid counts, and per-cohort accounting inconsistency. Sync doubles prove same-bucket replay avoids another Orders call and later buckets revisit older cohorts.

**Integration tests:** disposable real PostgreSQL applies/checks the full migration chain. Tests prove latest cumulative day selection, seller isolation, composite foreign keys, concurrent unique insertion, immutable first-bucket assumptions, late revision selection and rollback. Worker composition is exercised with real PostgreSQL and controlled external readers: Orders timeout preserves one Meta row; retry collects commerce without another Meta read.

**API tests:** actual application services with authenticated HTTP and synthetic aggregate repositories verify selected fields, exact ratios, labels, request/correlation IDs, unknown days, list/date cursors and unsupported queries. They do not claim a live provider.

**Security tests:** anonymous 401, management-only 403, foreign campaign 404, foreign cursor without leakage, and external identity mismatch rejection. Contract tests reject PII extras and malformed/overflowing values without returning unsafe payload text.

**Failure tests:** timeout/unavailability, malformed batch, incomplete attribution, missing timezone and partial source commits. Existing P15 Redis/credential tests remain regression evidence for the unchanged first half of worker collection.

**Boundary tests:** confidence just below/at/above the configured sample; request span below/at/above its maximum; BIGINT and integer-type limits; zero values; partial coverage. Pagination remains bounded by centralized settings.

**Concurrency/idempotency tests:** separate SQL sessions race to store the same cohort/bucket and produce one row. Later delivery/return corrections occupy a different bucket, while a rollback cannot become the latest report. Assertions compare actual business outcomes, not only call counts.

## 15. Commands Used

From the repository root:

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest -q
uv run --locked pytest -q -m database
uv run --locked pytest -q -m container
uv run --locked pytest -q tests/unit/analytics tests/api/test_analytics.py tests/contract/internal/test_orders_analytics_contract.py
uv run --locked pytest -q -m database tests/integration/analytics/test_snapshot_repository.py
```

Use `uv run --locked` so FastAPI/Pydantic/mypy come from the project environment. The default suite excludes infrastructure markers; PostgreSQL/container commands are separate verification. Database fixtures create disposable test databases and never reset the development Compose volume. Docker is required for the marked infrastructure suites.

## 16. How to Test It Manually

**Step 1 — Start the current local stack and migrate, preserving volumes.**

```bash
cd ~/Documents/marketing_ai
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app up -d --build --wait postgres redis app
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app exec app alembic upgrade head
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app exec app alembic current
curl -i http://127.0.0.1:8000/health/ready
```

Expect `0008_analytics_snapshots` and readiness 200. Local Docker contains its local configuration; host Uvicorn still requires valid host settings. Do not replace the actual compose filenames with `compose.yaml`.

**Step 2 — Create the local development token using [walkthrough step 5](MANUAL_WALKTHROUGH.md#5-create-a-local-only-development-identity).** Keep its `TOKEN` in the same shell. Real service authentication uses the platform identity provider, not local signing keys.

**Step 3 — Read yesterday's half-open UTC analytics range.**

```bash
read -r analytics_start analytics_end < <(uv run --locked python - <<'PY'
from datetime import UTC, datetime, timedelta
end = datetime.now(UTC).date()
print(end - timedelta(days=1), end)
PY
)
curl -i "http://127.0.0.1:8000/api/v1/analytics/campaigns?date_start=$analytics_start&date_end=$analytics_end"
curl -sS -H "Authorization: Bearer $TOKEN" "http://127.0.0.1:8000/api/v1/analytics/campaigns?date_start=$analytics_start&date_end=$analytics_end" | uv run --locked python -m json.tool
```

Expect 401 without authentication, then 200 with `items`/`next_cursor`. A fresh database has an empty list. An existing owned draft can appear with unavailable measurements; that does not prove provider collection worked.

**Step 4 — Inspect an actual owned campaign.** Obtain its UUID from the list or your existing campaign API. Set `analytics_campaign_id` to that UUID, then:

```bash
curl -sS -H "Authorization: Bearer $TOKEN" "http://127.0.0.1:8000/api/v1/analytics/campaigns/$analytics_campaign_id?date_start=$analytics_start&date_end=$analytics_end" | uv run --locked python -m json.tool
curl -sS -H "Authorization: Bearer $TOKEN" "http://127.0.0.1:8000/api/v1/analytics/campaigns/$analytics_campaign_id/daily?date_start=$analytics_start&date_end=$analytics_end&limit=1" | uv run --locked python -m json.tool
curl -i -H "Authorization: Bearer $TOKEN" "http://127.0.0.1:8000/api/v1/analytics/campaigns?date_start=$analytics_end&date_end=$analytics_start"
curl -i -H "Authorization: Bearer $TOKEN" "http://127.0.0.1:8000/api/v1/analytics/campaigns?date_start=$analytics_start&date_end=$analytics_end&granularity=hour"
```

Expect the last two requests to fail with 422. Repeat detail using another seller's identity: expect 404. For multiple-day daily pages, reuse the returned date `next_cursor` with the original dates; no date should repeat. A foreign campaign-list cursor returns no owned result beyond that foreign resource.

**Step 5 — Inspect stored normalized evidence.**

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml exec postgres psql -U marketing_ai -d marketing_ai -c 'SELECT campaign_id, date_start, time_bucket, observed_at, spend_centimes, purchase_value_centimes, purchases, reporting_timezone FROM campaign_performance_snapshots ORDER BY observed_at DESC LIMIT 20;'
docker compose -f docker-compose.yml -f docker-compose.dev.yml exec postgres psql -U marketing_ai -d marketing_ai -c 'SELECT campaign_id, cohort_date, time_bucket, observed_at, delivered, returned, delivered_revenue_centimes, returned_revenue_centimes, cogs_centimes, delivery_cost_per_order_centimes, configuration_version FROM campaign_commerce_snapshots ORDER BY observed_at DESC LIMIT 20;'
```

These local operator queries are administrative diagnostics, not tenant APIs. Empty tables are expected until a published/connected campaign has been collected.

**Step 6 — Verify real collection only after the integration prerequisites exist.** Provide the actual protected Meta resolver/origin and a valid published campaign as explained in P15. Provide `ORDERS_SERVICE_BASE_URL` and the existing internal identity/timeout/retry settings through protected configuration, and have Orders implement/confirm [the P16 contract](../architecture/p16-orders-analytics-contract.md). Confirm Meta reports UTC boundaries; timezone absent or different will deliberately suppress combined profitability.

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app --profile background up -d --build worker beat
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile background exec worker celery -A marketing_ai.workers.celery_app:app call marketing_ai.start_performance_sync
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile background logs --tail=50 worker beat
```

The submitted task ID acknowledges dispatch, not completed collection. Wait for actual completion/evidence. Re-submit within the same cadence bucket: rows must not multiply. Later change a controlled source outcome, collect in a later bucket, and compare the same cohort's latest revenue/reversal/COGS. Check the exact formula manually using source-approved aggregates, not Meta purchases. Stop at unavailable metrics if attribution/cost/timezone is missing; a passing health endpoint cannot establish profitability correctness.

## 17. Design Decisions

**Keep formulae in the domain.** This supports framework-free reasoning and reuse. Putting them in routes would tie financial correctness to HTTP; duplicating them for later AI would create inconsistent explanations.

**Reuse P15 performance storage and extend it.** A second provider snapshot table would duplicate observations and ownership constraints. Nullable additions preserve earlier evidence honestly; backfilling unknown purchase values/timezones with zero/UTC would fabricate knowledge.

**Require attributed Orders aggregates.** Product-risk summaries, Meta conversions or customer matching are inadequate substitutes. The strict campaign contract costs integration work but leaves missing evidence explicit.

**Select latest per day before aggregating.** Summing all cadence buckets is incorrect for cumulative daily totals. Persisting only increments would require a different provider contract and reset/correction handling.

**Use exact rational division.** Decimal is appropriate for configured amount conversion, while Fraction preserves ratios without context loss. Float is unsuitable for financial calculations; display strings carry exact numerator/denominator for consumers.

**Commit Meta before commerce.** A single cross-source local transaction would discard good provider evidence on an Orders failure. Separate commits expose partial coverage and permit targeted replay; they do not provide a distributed all-source snapshot.

**Preserve historical assumptions.** Captured delivery cost/configuration prevents today's policy from silently changing older evidence. Storing only the current configuration would lose this provenance. Full immutable accounting/audit remains separate work.

**Bound reads using existing settings.** Range spans reuse the already configured backfill bound, with separate retention history and page limits. A new arbitrary analytics ceiling would add an unapproved business constant.

**Withhold incompatible periods.** Daily totals in another timezone cannot be truthfully split into UTC using only aggregate observations. Supporting conversion later would require finer-grained trusted source facts and a reviewed reporting policy.

## 18. What I Should Learn From This Phase

- [ ] Explain why Meta purchases and delivered orders are distinct.
- [ ] Trace seller scope through route, use case, SQL and composite foreign key.
- [ ] Calculate recognized net revenue, delivered ROAS and estimated contribution in centimes.
- [ ] Distinguish zero, unknown, estimated and provisional measurements.
- [ ] Explain each rate denominator and its minimum-sample gate.
- [ ] Distinguish cohort/reporting date, observation time and task bucket.
- [ ] Explain why cumulative observations require latest-per-day selection.
- [ ] Demonstrate concurrent idempotency and partial-source recovery.
- [ ] Identify the real Orders attribution and provider timezone prerequisites.
- [ ] Read provenance before explaining a historical profitability result.

## 19. Interview Questions From This Phase

**Q1: Why can a high provider ROAS coexist with poor delivered performance?**

**Answer:** Provider purchase attribution is not fulfillment. Cancellations, refusals and returns change recognized revenue; COGS and delivery costs also affect contribution.

**Q2: Why are missing COGS not set to zero?**

**Answer:** Missing measurement cannot establish zero cost. Using zero would overstate contribution, so cost-dependent metrics are unavailable.

**Q3: Why use a separate return denominator?**

**Answer:** Return/refusal risk applies to delivery attempts; cancellation eligibility is a different cohort. A shared total orders denominator can distort both rates.

**Q4: How does the system avoid summing hourly cumulative spend twice?**

**Answer:** A latest-row query selects one observation per campaign/reporting day before the application sums distinct days.

**Q5: What does the unique snapshot key protect against?**

**Answer:** Concurrent workers and redelivered tasks cannot create another row for the same tenant/campaign/cohort/bucket. PostgreSQL enforces this even if Redis coordination disappears.

**Q6: What happens if Orders times out after Meta succeeds?**

**Answer:** Meta was already committed. Commerce rolls back; a retry sees the Meta duplicate and resumes Orders collection without another Meta read.

**Q7: Why persist both observation time and cohort date?**

**Answer:** A later observation may correct fulfillment for an earlier cohort. Both dates are necessary to explain evolving results and select revisions correctly.

**Q8: Why can a returned order still incur estimated delivery cost?**

**Answer:** An original recognized delivery happened. A later revenue reversal does not erase that delivery event or justify an invented cost recovery.

**Q9: Why return numerator and denominator with a formatted ratio?**

**Answer:** The string is a rounded presentation. The exact rational preserves correctness for consumers without promoting rounding into financial input.

**Q10: Does a nonempty attribution-rule version prove the business algorithm is approved?**

**Answer:** No. It proves shape/provenance presence. Actual Orders integration acceptance must establish the agreed rule and reconcile known outcomes.

**Q11: Why not call Orders inside the analytics endpoint?**

**Answer:** Persisted evidence makes reads predictable, bounded and explainable; background collection handles external failures. Synchronous multi-provider reads would create latency and partial-failure ambiguity.

**Q12: What limitation does the current correction lookback have?**

**Answer:** Cohorts that leave the configured lookback are not refreshed automatically. Late historical accounting changes need an agreed repair/backfill workflow.

## 20. Common Mistakes

**Adding every stored Meta bucket:** cumulative totals overlap. Select the latest observation for each day, then add distinct days.

**Subtracting price times return count:** some returns are refusals before revenue recognition, and post-delivery reversals can be partial. Use Orders' recognized reversal amount.

**Removing returned deliveries from the cost denominator:** the delivery already occurred. Retain original delivery facts and apply source-approved accounting separately.

**Calling `float` for convenience:** approximate money/ratios can change financial results. Keep centimes and exact Fraction values until output formatting.

**Treating an empty campaign list as a live integration pass:** an empty database proves only authorized read/setup behavior. It contains no fulfillment evidence.

**Trusting IDs because a scheduler produced them:** task discovery is not authorization. Revalidate owned published records and external binding at execution and persistence.

**Mixing unknown provider timezone with UTC cohorts:** equal date strings do not guarantee equal reporting intervals. Respect period-alignment availability.

**Reading configuration afresh for every historical calculation:** it rewrites older assumptions invisibly. Use the captured delivery cost and expose provenance.

## 21. Debugging Guide

| Problem | Possible cause | Diagnose | Fix |
|---|---|---|---|
| API 404 | Foreign/missing campaign or wrong local UUID | Verify token seller and owned campaign listing | Use the owned local campaign UUID |
| API 422 | Inverted/oversized/old range, cursor/limit error, extra query | Inspect canonical error and ISO query | Use half-open dates within configured bounds |
| Missing commerce metrics | Orders unconfigured, no collection or unavailable attribution | Check coverage/source versions and controlled worker outcomes | Configure/verify the actual aggregate service; never seed fake production evidence |
| Contribution unavailable but revenue visible | Missing COGS, spend or reporting alignment | Inspect individual metric reasons/timezones | Obtain authoritative missing inputs or compatible source periods |
| Risk rates unavailable | Missing denominator or low eligible sample | Inspect returned cohort counts and sample setting | Wait for evidence or fix the source denominator |
| Meta rows exist but commerce table empty | Orders failure after Meta commit | Check worker canonical outcome and contract acceptance | Fix dependency and replay the original bucket |
| Old cohorts stop changing | They left the attribution lookback | Compare cohort date with requested sync range | Agree a bounded historical repair workflow |
| Spend appears overstated in manual SQL | Operator summed all cadence rows | Group/select latest by reporting date | Follow repository selection semantics |
| New columns/table missing | Migration not applied | Run `alembic current` in app container | Upgrade head before starting workers |
| Mypy/Pytest cannot import packages | Global command used outside project environment | Compare with `uv run --locked` commands | Use the locked project environment |

Never copy authorization headers or raw provider responses into debugging evidence. Keep safe campaign IDs, request IDs, versions and aggregate measurements.

## 22. Connection to Previous Phases

P00 supplies binding profitability/accounting assumptions and centralized constants. P02 supplies safe canonical errors, correlation and logging. P03 supplies SQL sessions, transaction ownership and migrations. P04 supplies authenticated seller scope and read permission. P05 supplies integer-centime money and domain discipline. P06 supplies protected internal GET transport and typed adapters. P07/P08 supply valid connection/credential and normalized Meta boundaries. P09–P14 supply the campaign's durable ownership, publication binding and safe lifecycle. P15 supplies scheduled collection, Redis/Celery coordination and existing performance snapshots.

P16 consumes these boundaries without granting analytics permission to publish, adjust budget, change stock or reinterpret an approval.

## 23. Preparation for the Next Phase

Later diagnosis can consume `AnalyticsSummary`, metric statuses/reasons, separate provider/commerce measurements and source/configuration provenance. It can explain exact deterministic facts and acknowledge gaps instead of deriving financial values from free-form text.

P16 does not add diagnosis graphs, recommendations or automated campaign changes. Young-campaign judgement, model grounding and recommendation policy belong to the next phase's explicit implementation/testing gate. Live service acceptance and late-correction limits remain relevant inputs to that work.

## 24. Final Phase Summary

P16 adds safe commerce cohorts, exact financial/risk calculation, latest-per-day analytics and three seller-authorized read endpoints. PostgreSQL retains unique observations and historical assumptions; worker retry recovers partial collection. Missing attribution, costs, coverage or compatible periods remain explicit rather than fabricated. The executable contract and learning/manual evidence describe the implementation; real Orders/Meta acceptance is still required before claiming a live delivered-profitability result.
