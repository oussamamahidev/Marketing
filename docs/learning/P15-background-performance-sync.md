# P15 — Redis, Celery, and scheduled performance synchronization

> Current checkpoint: the project now contains code through P15. This chapter explains its original phase; use the [project guide](PROJECT_GUIDE.md) for current composition and gaps, the [learning index](README.md) for all chapters, and the [manual walkthrough](MANUAL_WALKTHROUGH.md) for running-stack commands. Historical validation counts below are checkpoint evidence, not a new live integration result.

## 1. What We Built

Before P15, the service could read Meta insights on demand and manage published campaigns, but it had no Celery broker wiring or durable performance observations. This phase adds scheduled reads, workers, bounded dispatch, ephemeral coordination, and an authoritative PostgreSQL snapshot table. It preserves the existing HTTP and financially sensitive publication behavior.

```text
P14 published campaigns + P08 insights gateway
    ↓
Celery Beat → bounded ID dispatcher → sync tasks
    ↓
Seller/account credential check + one read + PostgreSQL snapshot
    ↓
Performance data available for later commerce/profitability calculations
```

The schedule uses `PERFORMANCE_SYNC_INTERVAL_MINUTES`. Each campaign receives at most one stored observation per UTC cadence bucket. These observations contain cumulative Meta reporting-day metrics, not incremental hourly spend. `observed_at`, `date_start`, and `date_end` preserve that distinction. Do not add cumulative values from multiple observation buckets to calculate spend.

## 2. Objectives of This Phase

| Requirement category | Implementation | Why it matters |
| --- | --- | --- |
| Functional | Periodic dispatcher pages through published campaign IDs and schedules individual reads | Work scales without one unbounded database query/task |
| Architecture | `SyncCampaignPerformance` coordinates repository/reader/coordination protocols | Application behavior can run independently of Celery |
| Security | JSON-only task payloads carry seller/campaign IDs and a bucket; credentials are resolved locally | Broker inspection does not reveal Meta tokens |
| Reliability | Late acknowledgements, worker-loss rejection, bounded retries, unique PostgreSQL insertion | Redelivery can recover interrupted work without duplicate snapshots |
| Operations | Configurable concurrency/batches/timeouts, degraded Redis readiness, low-cardinality metrics | Operators can bound load and identify dependency failures |
| Testing | Real PostgreSQL, real Redis, actual Celery consumption, provider transport simulations | Checks cross the boundaries where races and integration mistakes occur |

## 3. Files Created

Paths below are relative to the repository root.

| File | Purpose | Layer | Used By |
| --- | --- | --- | --- |
| `src/marketing_ai/application/campaigns/sync_performance.py` | Typed sync protocols, UTC window validation, use case | Application | Sync worker |
| `src/marketing_ai/infrastructure/database/models/performance.py` | Authoritative observation model | Infrastructure | Repository/Alembic |
| `src/marketing_ai/infrastructure/database/repositories/performance.py` | Scoped lookups, bounded scan/prune, unique insertion | Infrastructure | Worker/use case |
| `src/marketing_ai/infrastructure/redis/__init__.py` | Redis adapter package | Infrastructure | Imports |
| `src/marketing_ai/infrastructure/redis/client.py` | URL validation, lazy bounded client, readiness probe | Infrastructure | Lifespan/worker |
| `src/marketing_ai/infrastructure/redis/locks.py` | Owner-token leases and atomic quota counters | Infrastructure | Sync use case |
| `src/marketing_ai/infrastructure/integrations/meta/performance.py` | Active account reader and vault resolver composition | Infrastructure | Worker |
| `src/marketing_ai/workers/celery_app.py` | Safe lazy Celery factory/configuration | Worker composition | CLI/Beat |
| `src/marketing_ai/workers/campaign_sync.py` | Dispatch, resource cleanup, transactions, retries, metrics | Worker composition | Celery |
| `migrations/versions/0007_create_performance_snapshots.py` | Snapshot schema and seller foreign-key identity | Migration | Alembic |
| `tests/integration/workers/conftest.py` | Synthetic operational settings | Test support | Worker tests |
| `tests/integration/workers/test_celery_config.py` | Config, CLI, dispatch, correlation, retry checks | Tests | Pytest |
| `tests/integration/workers/test_campaign_sync.py` | Flow, database constraints, rollback, full pipeline | Tests | Pytest |
| `tests/integration/workers/test_redis_coordination.py` | Real Redis leases/quotas and real Celery delivery | Tests | Container selection |
| `tests/resilience/test_redis_unavailable.py` | Redis failure and degraded readiness | Tests | Pytest |
| `tests/support/performance.py` | Typed isolated test doubles | Test support | Sync/resilience tests |
| `docs/learning/P15-background-performance-sync.md` | Phase teaching document | Documentation | Developer |
| `docs/architecture/p15-validation.md` | Verification evidence and scope | Documentation | Reviewer |

### `application/campaigns/sync_performance.py`

**Purpose:** synchronize one authorized local campaign observation. **Responsibility:** validate time/tenant inputs, deduplicate, coordinate a read, validate returned evidence, request persistence. **Must NOT do:** open database connections, select arbitrary provider tools, publish advertisements, or store secrets. **Main components:** `SyncTarget`, `PerformanceRepository`, `PerformanceReader`, `SyncCoordination`, `performance_bucket`, `validate_sync_window`, `SyncCampaignPerformance`. **Dependencies:** standard library, canonical errors, the framework-independent `MetaCampaignInsights` value. **Used by:** worker composition and integration tests.

### Database model/repository and migration

**Purpose:** make observations durable independently of Redis. **Responsibility:** enforce tenant identity, one campaign/bucket row, integer money, nonnegative counts, explicit reporting dates, and caller-bounded scans/pruning. **Must NOT do:** commit transactions or call Meta. **Main components:** `CampaignPerformanceSnapshotModel`, `CampaignPerformanceRepository`, migration `0007_performance_snapshots`. **Dependencies:** SQLAlchemy/PostgreSQL and application/domain values. **Used by:** task composition and Alembic; verified on disposable PostgreSQL.

### Redis client and coordination adapters

**Purpose:** limit redundant reads and provider traffic. **Responsibility:** validate connection configuration, bound I/O, acquire expiring leases, release only the owner's lease, and atomically consume seller/account quota. **Must NOT do:** decide whether a snapshot exists or retain campaign state. **Main components:** `redis_url`, `create_redis_client`, `redis_ready`, `RedisSyncCoordination`. **Dependencies:** redis-py and application protocol values. **Used by:** lifespan and worker; verified with real Redis and outage doubles.

### Meta performance reader

**Purpose:** compose a read through the existing P08 gateway and P07 protected credential reference. **Responsibility:** require an active, connected, unexpired seller/account binding and use a trusted deployment resolver factory. **Must NOT do:** take tokens from messages, substitute an in-memory production vault, or mutate campaigns. **Main components:** `ConnectedPerformanceReader`, `load_credential_resolver`. **Dependencies:** existing connection repository, gateway/resolver protocols, trusted deployment settings. **Used by:** `run_campaign_sync`.

### Celery factory and task module

**Purpose:** turn scheduler deliveries into bounded application work. **Responsibility:** safe JSON configuration, acknowledgements, dispatch, task-scoped clients/sessions, correlation, retries, cleanup, metrics. **Must NOT do:** become a business database or bypass the application use case. **Main components:** `create_celery_app`, `register_sync_tasks`, `scan_sync_batch`, `run_campaign_sync`, `RetryableSyncError`. **Dependencies:** Celery, existing configuration/errors/logging and infrastructure composition. **Used by:** worker/Beat CLI and tests. Importing either module does not load settings or connect; requesting `celery_app:app` explicitly constructs the configured application.

## 4. Files Modified

| File | What Changed | Why |
| --- | --- | --- |
| `pyproject.toml`, `uv.lock` | Add Celery/Redis dependencies; declare missing third-party typing for Celery/Kombu/Billiard only | Reproducible worker installation; retain strict typing in project code |
| `core/config.py` | Optional typed operational fields, empty normalization, deadline/lease relationships | Preserve HTTP-only startup while worker startup rejects incomplete settings |
| `BUSINESS_CONSTANTS.md` | Section 12 documents required operational configuration and ownership | Centralize deployment limits without inventing production defaults |
| `.env.example` | Blank worker settings and separate Compose broker URL | Protect real secrets and distinguish host/container addressing |
| `main.py` | Register/close an optional Redis client per lifespan | Bounded background readiness and correct resource ownership |
| `api/v1/health.py` | Report degraded background capability when only Redis fails | PostgreSQL failure remains canonical 503 |
| `core/logging.py` | Allowlist sync events, controlled outcomes and UUID fields | Worker events remain useful without leaking arbitrary extras |
| `database/models/campaigns.py` | Composite unique seller/draft identity | Permit a tenant-preserving snapshot foreign key |
| `migrations/env.py` | Register snapshot metadata | Migration/schema comparison includes the new table |
| `docker-compose.yml`, `docker-compose.dev.yml` | Worker/Beat profiles, environment reuse, local operational values | Start all components from the same non-root read-only image |
| `README.md` | Current Redis readiness and background run instructions | Existing setup guidance reflects P15 behavior |
| `tests/unit/test_database.py`, `tests/integration/database/test_migrations.py` | New head/table expectations | Assert intentional schema expansion |
| `tests/test_p00_documentation.py` | Validate explicitly declared operational names against Settings while preserving approved numeric-policy checks | Documented runtime settings are configuration, not new business defaults |
| `tests/unit/test_foundation.py` | Allow explicitly configured Redis URL in app, still exclude PostgreSQL bootstrap password | P15 now legitimately passes broker/probe configuration |
| `infrastructure/crypto/token_vault.py`, `tests/unit/meta/test_token_vault.py` | Reject noncanonical base64 signature aliases; exhaustive last-character regression | Full regression reproduced the prior intermittent forgery assertion; rejecting aliases preserves security |

Pre-existing P13/P14 working-tree changes were preserved; they are not P15 edits.

## 5. Architecture Explanation

```text
Celery Beat
    │ ID-only tasks over Redis broker
    ▼
Worker composition (fresh Database/session/client; explicit commit)
    │
    ▼
SyncCampaignPerformance (application)
    ├── PerformanceRepository ◄── PostgreSQL repository
    ├── SyncCoordination      ◄── Redis lease/quota adapter
    └── PerformanceReader    ◄── ConnectedPerformanceReader
                                      │ seller/account check
                                      ▼
                              MetaAdsGateway ◄── P08 MCP adapter
```

The application depends on protocols and domain values. Concrete adapters implement those contracts, so it does not import Celery, Redis, HTTP clients, or ORM sessions. Worker code is a composition entry point, analogous to `main.py`. Existing FastAPI business routes remain thin; no new sync endpoint is introduced. No AI call is involved.

## 6. Request / Data Flow

1. Beat sends `marketing_ai.start_performance_sync` at the configured cadence.
2. Start creates a UTC bucket and sends `marketing_ai.dispatch_performance_sync`.
3. Dispatcher scans a configured page of published local campaigns ordered by UUID. This trusted system scan crosses tenants only to discover IDs. It also prunes a bounded page of expired observations.
4. It enqueues one `marketing_ai.sync_campaign_performance` per seller/campaign ID; a full page schedules a continuation using the last campaign ID.
5. Task parsing validates IDs and the bucket, installs canonical request/correlation UUID context, and opens fresh resources for that event loop.
6. PostgreSQL verifies the seller-owned published campaign and current external ID. An existing observation returns `duplicate` without contacting Meta or acquiring Redis locks.
7. The application acquires an expiring owner-token lease, rechecks duplicate state, and consumes an atomic seller/account quota.
8. The read adapter verifies the connected, unexpired seller/account binding. The protected resolver retrieves the token locally; the HTTP adapter sends it only in the Authorization header.
9. A single read requests `bucket.date()` through the allowlisted insights tool. Response schema and application checks verify identity, UTC reporting dates and nonnegative counts that fit PostgreSQL BIGINT storage.
10. The repository rechecks the external binding and executes `ON CONFLICT DO NOTHING`. Composition commits explicitly; session exit on failure/cancellation rolls back.
11. The task records a controlled outcome/latency. Context and clients are cleaned up. Celery acknowledges completed work; transient reads use bounded retry.

## 7. Theory You Need to Understand

For upstream option semantics, see the official [Celery configuration documentation](https://docs.celeryq.dev/en/stable/userguide/configuration.html), [Celery Redis broker documentation](https://docs.celeryq.dev/en/stable/getting-started/backends-and-brokers/redis.html), and [Redis Python client documentation](https://redis.io/docs/latest/develop/clients/redis-py/).

### At-least-once delivery

**Definition:** a message can run more than once. **Why it exists:** acknowledging only after execution allows recovery after a worker dies. **How we use it:** late acknowledgements and rejection on worker loss permit redelivery. **What could go wrong:** the read finishes and commit succeeds, then the worker dies before acknowledgement. A duplicate is inevitable; PostgreSQL uniqueness makes it harmless. This is not a promise of exactly-once transport.

### Idempotency and database uniqueness

**Definition:** repeated work has the same durable effect as one invocation. **Why it exists:** retries and concurrent consumers are normal in distributed systems. **How we use it:** `(seller_id, campaign_id, time_bucket)` is unique and insertion ignores conflicts. **What could go wrong:** an application-only “check then insert” races. The database constraint, not the Redis lease, is the final authority.

### Expiring leases

**Definition:** temporary ownership with a deadline. **Why it exists:** a crashed process cannot release its lock. **How we use it:** Redis `SET NX EX` plus a random owner token; a fixed Lua script deletes only a matching token. **What could go wrong:** an expired lock is acquired by another worker and the original worker deletes the new lock. Owner comparison prevents that. PostgreSQL still protects correctness if leases disappear.

### Atomic rate budgets

**Definition:** shared counters limit requests within a time window. **Why it exists:** process-local limits multiply with worker concurrency. **How we use it:** one Lua script checks/increments seller and account counters together, applying the approved percentage buffer. **What could go wrong:** separate GET/INCR commands race and exceed the quota. Local Meta quotas are illustrative; production requires an actual provider-approved capacity.

### Transactions and cancellation

**Definition:** a transaction commits all changes or rolls them back. **Why it exists:** failures can occur between provider reads, insertion and commit. **How we use it:** each task owns a fresh session and explicit commit. **What could go wrong:** sharing an async session across tasks or event loops causes cross-task transaction state and driver errors. An HTTP read has no external mutation to reconcile; failures leave no partial snapshot.

### Observation time versus reporting time

**Definition:** the time data was fetched differs from the interval it describes. **Why it exists:** the existing gateway reports date-level cumulative metrics. **How we use it:** store cadence bucket, observation timestamp and reporting dates separately. **What could go wrong:** adding every hourly observation double-counts the same day's spend. Historical backfill records late observations of prior reporting days, not reconstructed historic hourly measurements.

## 8. Practical Implementation Explanation

`performance_bucket` floors UTC epoch time by the configured interval; equivalent offset timestamps are normalized to UTC before deriving reporting dates; `validate_sync_window` rejects naive, future, misaligned or overly old buckets. `SyncCampaignPerformance.execute` accepts UUIDs, a bucket and current time and returns `created` or `duplicate`. Missing local resources are canonical 404-equivalent errors, foreign responses are invalid upstream evidence, and failed coordination prevents a provider read.

`RedisSyncCoordination` derives a buffered integer capacity using exact integer-ratio arithmetic. The result is independent of ambient Decimal precision, so rounding cannot permit an extra provider request. Celery startup uses the same calculation. Seller counters are shared across accounts; each account also has a counter. Quota rejection waits at least until the next minute on task retry. Transport retries are disabled for sync reads, so each task retry passes the distributed quota again.

`run_campaign_sync` composes the real repository, active connection reader, existing MCP gateway and Redis adapter. It validates even duplicate requests before short-circuiting. `META_CREDENTIAL_RESOLVER_FACTORY` is the protected-vault deployment extension point: `module:callable`, accepting `Settings` and returning an object with `resolve(reference)`. There is no bundled cloud-vault provider or credential fallback. Missing composition fails clearly when a real campaign needs a read.

Celery uses prefork workers with environment-supplied concurrency, prefetch one, soft/hard time limits and a visibility timeout greater than the hard limit and the maximum retry countdown, preventing Redis from redelivering a queued retry before its ETA. Unexpected failures are sanitized; timeouts/outages/quotas/contention retry within `MAX_RETRIES_META_WRITE`. Permanent authorization/missing-resource/malformed-response errors do not spin in a retry loop. `RetryableSyncError` carries only a canonical code through Celery's internal exception handling.

## 9. Important Classes, Functions, Interfaces, and Schemas

| Name | Type | File | Responsibility |
| --- | --- | --- | --- |
| `SyncTarget` | Immutable dataclass | `application/campaigns/sync_performance.py` | Safe campaign/account binding |
| `PerformanceRepository`, `PerformanceReader`, `SyncCoordination` | Protocols | Same file | Narrow application dependencies |
| `SyncCampaignPerformance` | Use case | Same file | Validate/deduplicate/read/store |
| `CampaignPerformanceSnapshotModel` | ORM model | `database/models/performance.py` | Durable observation schema |
| `CampaignPerformanceRepository` | Adapter | `database/repositories/performance.py` | Scoped persistence and bounded system scan |
| `RedisSyncCoordination` | Adapter | `redis/locks.py` | Ephemeral lease and rate control |
| `ConnectedPerformanceReader` | Adapter | `integrations/meta/performance.py` | Credential/account read boundary |
| `create_celery_app` | Factory | `workers/celery_app.py` | Explicit validated worker configuration |
| `run_campaign_sync`, `scan_sync_batch` | Composition functions | `workers/campaign_sync.py` | Fresh resources, explicit transaction completion |
| `HealthResponse` | Pydantic response | `api/v1/health.py` | Optional background capability status |

## 10. Database Changes

Revision `0007_performance_snapshots` follows `0006_create_campaign_executions`. It adds the composite unique identity `(seller_id, draft_id)` on `campaign_drafts` and creates `campaign_performance_snapshots`.

The snapshot primary key is a UUID. Tenant/campaign IDs are UUIDs; external IDs are bounded strings. UTC bucket and observation timestamps use timezone-aware timestamps. Reporting dates use `DATE`. Spend in centimes, impressions and clicks use `BIGINT`. The tenant/campaign foreign key references the composite draft identity, so Seller B cannot attach a row to Seller A's campaign. The seller/campaign/bucket unique constraint prevents duplicate insertion. Checks reject negative metrics and inverted reporting dates. Seller and bucket indexes support scoped reads and retention scans.

```text
campaign_drafts (seller_id, draft_id) UNIQUE
       │ composite tenant-preserving foreign key
       └──< campaign_performance_snapshots
              UNIQUE(seller_id, campaign_id, time_bucket)
```

Repositories flush/execute without committing. Worker composition explicitly commits, and uncommitted task exit rolls back. Retention deletes only rows strictly older than the configured retention window, with a configured batch limit and `SKIP LOCKED`. This system operation does not accept seller input.

## 11. API Changes

`GET /health/live` remains unauthenticated, dependency-free, and returns `200 {"status":"alive"}`.

`GET /health/ready` remains unauthenticated. Healthy PostgreSQL and configured Redis return `200 {"status":"ready","background":"available"}`. Redis failure alone returns `200 {"status":"degraded","background":"unavailable"}`. Any mandatory probe failure, including PostgreSQL, returns the existing canonical 503 envelope. HTTP-only installations with no Redis retain `{"status":"ready"}`. Redis is probed within its explicit socket/readiness deadline. No seller-facing performance API was added.

## 12. Security Considerations

Only JSON task/result serialization is accepted. Kombu rejects pickle and YAML messages before decoding. Celery construction also rejects library-specific environment overrides that could bypass the centrally validated broker or enable a result backend; configuration errors include variable names only, never secret values. There is no result backend or stored task traceback. Messages contain IDs/time only; neither secrets nor raw seller context. Broker access is a trusted internal boundary: deployment must use ACLs and prevent public/seller access. Staging/production require `rediss` with ACL credentials and certificate verification. Redis keys hash the external account identifier; counter keys/lease tokens expire.

Every campaign and connection lookup at execution is seller-scoped. A global scheduler page contains safe IDs; that discovery is not authorization. Active account links, unexpired connection records and a granted `ads_read` or `ads_management` scope are required before credential use. Tokens remain within the protected resolver/Authorization header, never snapshots or messages. Fixed SQL expressions/Lua/tools prevent SQL/script/tool injection. Structured formatters omit arbitrary payloads and exception text, allow only canonical UUID IDs and controlled outcomes. Metric labels contain only outcome, never seller/campaign/request IDs.

Full regression found a pre-existing OAuth encoding alias failure; canonical signature encoding now rejects all alternate last-character encodings. It does not change identity signing, OAuth expiry or ownership rules.

## 13. Error Handling

| Failure | Expected Behavior | Why |
| --- | --- | --- |
| Missing/foreign campaign | `RESOURCE_NOT_FOUND`, no provider call | Preserve tenancy |
| Missing/malformed task IDs, cursor, or bucket | `VALIDATION_FAILED` before resource composition/dispatch | Permanent bad inputs must not become dependency retries |
| Invalid/future/naive/old bucket | `VALIDATION_FAILED` | Bound backfill and reject ambiguous timestamps |
| Expired/revoked connection | `FORBIDDEN`, no provider request | Require usable credentials |
| Redis lease/rate outage | `DEPENDENCY_UNAVAILABLE`, bounded retry | Avoid uncontrolled traffic |
| Lease busy | `STATE_CONFLICT`, bounded retry | Another read may already be in progress |
| Rate exhausted / provider 429 | `RATE_LIMITED`, minute-aware bounded retry | Allow quota replenishment |
| Provider timeout | `UPSTREAM_TIMEOUT`, bounded read retry | Read-only work is safe to repeat |
| Wrong IDs/dates/malformed metrics | `UPSTREAM_INVALID_RESPONSE`, no persistence | Untrusted evidence must be validated |
| DB read/commit failure | `DEPENDENCY_UNAVAILABLE`, bounded retry | Uncertain commit is resolved by unique insertion |
| Missing vault/MCP composition | Clear configuration failure mapped to safe task error | No fake credential fallback |
| Cancellation/worker loss | Resource cleanup/rollback or duplicate detection after commit | Redelivery must preserve business data |

There is no external write here, so publication ambiguity is not created. An uncertain database commit is resolved by looking up/inserting the unique bucket on redelivery.

## 14. Testing Strategy

**Unit/isolated integration:** actual Celery configuration/CLI construction, ID-only bounded dispatch, task context cleanup, safe logging, transient/permanent errors, retry ceiling, setting relationships, UTC bucket/backfill limits, malformed identities and cancellation. Application doubles isolate these behaviors without a broker.

**Real integration:** disposable PostgreSQL applies the migration, compares metadata, tests composite tenant foreign keys, concurrent inserts without Redis locking, uncommitted worker rollback/redelivery, retention and stable multi-seller paging. The full worker composition uses real DB records plus simulated MCP HTTP transport, exercising token headers/schema mapping/commit and failures.

**API/security/failure:** degraded Redis readiness preserves PostgreSQL failure semantics; outage tests prove no Meta request or snapshot write; shared Redis URL configuration rejects insecure transport; credential canaries stay out of HTTP body/errors. OAuth alias coverage exhausts every alternative signature last character.

**Real Redis/Celery:** isolated containers prove lease exclusion, owner-safe release, atomic concurrent quota boundaries, cross-account seller limits and independent sellers. An actual Celery worker consumes JSON messages through Redis. That embedded test worker uses `solo`; deployment uses configured prefork. Before-commit crash is modeled by ending an actual uncommitted transaction; the suite does not claim a production worker kill/failover exercise.

The supplied TESTING and VALIDATION P15 prompts were executed on 2026-10-02. Adversarial tests reproduced and fixed precision-dependent quota rounding, library environment overrides, correlation loss, dispatcher input validation, and missing task payload errors. Dispatch now carries the original correlation through every page and rejects invalid windows/cursors before database scanning. Missing task fields return canonical validation errors and restore task context.

Additional checks cover every required operational field, malformed identifiers, unsafe content types, empty/singleton/full batches, and partial broker success. After partial dispatch, retry uses the original cursor; previously sent IDs can be delivered again safely. A real PostgreSQL acknowledgement-loss check confirms a committed snapshot deduplicates during a later Redis outage. An execution awaiting reconciliation is neither scheduled nor read.

Boundary tests use the approved named constants for business thresholds. Operational fixture values are synthetic. Results: 565 ordinary tests, 49 real PostgreSQL tests and 5 container tests pass; 54 overlapping security/contract tests also pass explicitly. Ruff, formatting, strict mypy and development Compose validation pass. The [validation report](../architecture/p15-validation.md) maps scenarios to evidence and explains applicability. Sync has no new authenticated/admin route, budget/text input, LLM invocation or Meta mutation; existing regression suites cover those prior behaviors.

The broker access boundary and seller-scoped execution remain applicable security controls. Crash simulations cover rollback before commit and acknowledgement loss after commit, not production failover benchmarking. Live Meta access still requires deployment credentials and a protected resolver.

## 15. Commands Used

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest -q
uv run --locked pytest -q -m database
uv run --locked pytest -q -m container
uv run --locked pytest -q tests/security tests/contract
```

Host worker/Beat commands require explicit environment settings from section 12 and a migrated database:

```bash
uv run --locked celery -A marketing_ai.workers.celery_app:app worker --loglevel=INFO
uv run --locked celery -A marketing_ai.workers.celery_app:app beat --loglevel=INFO --schedule=/tmp/celerybeat-schedule --pidfile=/tmp/celerybeat.pid
```

Run one Beat instance per deployment. Worker count/concurrency and pool capacity multiply database connection usage.

## 16. How to Test It Manually

Use the development overlay for a local stack. These commands preserve existing volumes.

```bash
cd ~/Documents/marketing_ai
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app up -d --build --wait postgres redis app
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app exec app alembic upgrade head
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app exec app alembic current
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app --profile background up -d worker beat
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app --profile background ps
curl -i http://127.0.0.1:8000/health/ready
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile background exec worker celery -A marketing_ai.workers.celery_app:app call marketing_ai.start_performance_sync
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile background logs --tail=50 worker beat
docker compose -f docker-compose.yml -f docker-compose.dev.yml exec postgres psql -U marketing_ai -d marketing_ai -c 'SELECT seller_id, campaign_id, time_bucket, observed_at, spend_centimes, impressions, clicks FROM campaign_performance_snapshots ORDER BY observed_at DESC LIMIT 20;'
```

On a fresh database with no published campaigns, the scheduler legitimately creates no snapshots. A real data check requires a P12-published campaign, its active/unexpired P07 account connection, `META_MCP_BASE_URL`, and a deployed protected-vault resolver factory. Configure the two Meta settings through protected environment configuration, then recreate the worker. This phase supplies the composition contract, not a live Meta account or cloud-vault provider.

For a connected campaign, send the same task twice with identical bucket and IDs, replacing the example IDs with your own. The bucket must be UTC-aligned to the configured interval (the approved initial cadence is hourly):

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile background exec worker celery -A marketing_ai.workers.celery_app:app call marketing_ai.sync_campaign_performance --kwargs='{"seller_id":"YOUR_SELLER_UUID","campaign_id":"YOUR_CAMPAIGN_UUID","bucket":"YOUR_ALIGNED_UTC_BUCKET"}'
```

Expect `created` then `duplicate` in worker logs and one database row. Use an earlier aligned UTC bucket within `SYNC_BACKFILL_MAX_DAYS` for an explicit reporting-day backfill. It represents metrics fetched now for that reporting date.

To check degradation, stop only local Redis, call readiness, then restore it:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml stop redis
curl -i http://127.0.0.1:8000/health/ready
curl -i http://127.0.0.1:8000/health/live
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --wait redis
```

Readiness should report degraded background capability, and liveness should stay alive. Broker reconnect has a bounded startup retry ceiling; restart worker/Beat if they exited during the outage. Redis queue loss can lose pending jobs; PostgreSQL snapshots survive. The next periodic scan discovers current eligible IDs; explicit backfill handles missed historical reporting dates. No outbox or guaranteed historical queue reconstruction was added.

## 17. Design Decisions

**Database uniqueness plus Redis lease:** the lease reduces redundant requests and the database guarantees identity. An authoritative Redis lock alone fails on expiration/loss; database-only coordination would allow unnecessary provider traffic.

**Individual tasks after bounded dispatcher pages:** one failing seller does not roll back another seller's snapshot. One large task would tie many reads to one deadline and make partial recovery harder.

**JSON and no result backend:** PostgreSQL already owns outputs; another persistent result store adds conflicting authority and secret retention. JSON narrows deserialization risk.

**Explicit operational configuration:** production concurrency, real Meta quotas and time limits need capacity data. Local demonstration settings belong in the dev overlay; silently choosing production defaults would conceal that decision.

**Degraded HTTP readiness:** synchronous APIs can remain useful with healthy PostgreSQL while workers cannot run. A mandatory Redis failure would unnecessarily mark PostgreSQL-backed APIs unavailable. Consumers must inspect `background` if they require background capability.

**Application protocols and protected-vault extension:** retain the existing gateway/vault boundaries rather than inventing a provider-specific secret service in this phase. The deployment must supply the actual resolver.

## 18. What I Should Learn From This Phase

- [ ] Explain why late acknowledgement makes duplicate execution possible.
- [ ] Demonstrate why Redis lock loss cannot defeat a PostgreSQL unique constraint.
- [ ] Distinguish observation buckets from cumulative reporting-day metrics.
- [ ] Trace IDs through a JSON task to seller-scoped database/credential checks.
- [ ] Explain the difference between safe read retries and ambiguous external-write reconciliation.
- [ ] Size worker concurrency and database pools together.
- [ ] Diagnose background degradation independently of PostgreSQL failure.
- [ ] Reproduce the real DB/Redis tests without touching developer volumes.

## 19. Interview Questions From This Phase

**Q: Why is Redis not the source of truth?** Its ephemeral data and queue can disappear; campaign observations must survive independently in PostgreSQL.

**Q: Can Celery guarantee exactly-once execution?** This implementation assumes redelivery. A unique durable business identity makes repeated execution safe.

**Q: Why does a lease have a random owner token?** It prevents a worker with an expired lease from deleting another worker's newer lease.

**Q: Why is prefetch one useful here?** Workers reserve fewer long-running reads ahead of available capacity, improving fairness and bounding reserved work.

**Q: How does a cross-seller campaign ID get rejected?** The target query includes seller ID, and snapshot foreign keys include seller and campaign together.

**Q: Why disable transport retries for sync reads?** Each task attempt consumes the distributed rate budget; hidden transport retries would bypass that accounting.

**Q: What happens after commit but before acknowledgement?** Redelivery finds the unique snapshot and returns `duplicate` without another provider read.

**Q: Why not sum hourly observations to get daily spend?** The provider value is cumulative over the reporting day; adding observations repeats earlier spend.

**Q: Why can `/health/ready` return 200 with `degraded`?** PostgreSQL-backed synchronous capability remains ready, while the response explicitly marks background unavailability.

**Q: Why create an async engine per Celery invocation?** Each sync function owns an event loop; sharing an async pool across separate loops risks driver failures and unsafe session reuse.

## 20. Common Mistakes

- Passing tokens or credential references in task arguments exposes them to broker readers. Pass local IDs and resolve credentials inside the worker.
- Treating a Redis lock as duplicate protection fails after lease expiration. Preserve the PostgreSQL constraint/upsert.
- Reusing an `AsyncSession` across tasks mixes transactions. Use a fresh session and explicit commit.
- Retrying malformed responses indefinitely wastes quota. Only transient read errors retry within the configured ceiling.
- Deploying the trust-auth development overlay to shared infrastructure removes expected credential controls. Supply protected production Redis/PostgreSQL settings instead.
- Adding every observation's spend silently double-counts cumulative reports. Use reporting dates and observation semantics explicitly.

## 21. Debugging Guide

**Problem:** worker configuration error. **Possible cause:** section 12 operational values missing or inconsistent. **How to diagnose:** read controlled missing-field names; compare deadlines and environment-specific concurrency. **How to fix:** configure fields explicitly; soft < hard < visibility, and lease TTL > hard.

**Problem:** worker runs but snapshots stay empty. **Possible cause:** no eligible published campaigns, missing MCP/vault composition, expired account connection, or quota rejection. **How to diagnose:** inspect safe sync outcomes and seller-owned connection/campaign records. **How to fix:** restore real prerequisites; do not seed plaintext tokens or bypass ownership.

**Problem:** insert errors after update. **Possible cause:** migration not applied before starting workers. **How to diagnose:** `alembic current` must show `0007_performance_snapshots`. **How to fix:** apply migrations with the appropriate migration role before worker/Beat startup.

**Problem:** HTTP is alive but background is degraded. **Possible cause:** Redis unavailable or wrong host/container URL. **How to diagnose:** readiness capability field and Redis health. **How to fix:** use container host `redis` in `COMPOSE_REDIS_URL`, restore Redis and restart processes if reconnect attempts exhausted.

**Problem:** concurrent delivery sees `STATE_CONFLICT`. **Possible cause:** another live sync holds the lease. **How to diagnose:** check safe outcomes and lease expiry, not credential values. **How to fix:** allow bounded retry; PostgreSQL uniqueness resolves any duplicate. Do not force-delete another owner's lease.

## 22. Connection to Previous Phases

P01 supplies packaging/locked dependencies/container tooling. P02 supplies typed settings, canonical errors, tracing/log formatters and health. P03 supplies fresh async sessions, explicit persistence and Alembic. P04 supplies the tenant boundary used by existing campaign records. P07 supplies active connection metadata and protected credential-reference contracts. P08 supplies the read gateway and strict MCP response schemas. P12 supplies durable external campaign identities. P13 supplies bounded backoff reused for read retry timing; its publication reconciler is not invoked by sync. P14 supplies the seller campaign state/read model that this trusted worker queries.

## 23. Preparation for the Next Phase

The next dependent performance/profitability work can consume durable seller/campaign observations with integer centime spend, reporting dates, observation time and a unique bucket identity. It must combine those observations with authoritative delivered commerce outcomes and preserve cumulative-data semantics. P15 does not calculate delivered ROAS, contribution, recommendations or budget changes.

## 24. Final Phase Summary

### In one sentence

P15 adds safely bounded background performance reads with ephemeral Redis coordination and duplicate-resistant PostgreSQL observations.

### Before this phase

Meta performance was available on demand, without Celery scheduling or a durable observation table.

### After this phase

Worker/Beat processes can discover published campaigns, schedule authorized reads and persist observations safely under duplicate delivery and dependency failures, using explicit operational and live integration prerequisites.

### Most important engineering lesson

Queue delivery and temporary locks can repeat or disappear; durable business correctness belongs in database constraints and transactions.
