# P15 testing and validation — 2026-10-02

```text
Implementation: PASS
Unit Tests: PASS
Integration Tests: PASS
Security: PASS
Architecture: PASS
Regression: PASS
Overall: PASS
```

This review executes the supplied TESTING and VALIDATION P15 prompts against the existing implementation. It adds adversarial checks and makes only fixes to proven defects. Approved business defaults remain unchanged. No critical failure remains in the tested scope; P16 can proceed.

## Defects reproduced and repaired

| Problem and root cause | Minimal fix | Regression evidence |
| --- | --- | --- |
| Buffered provider quota depended on ambient Decimal precision; rounding permitted one extra request | Exact integer-ratio arithmetic shared by Redis coordination and Celery startup validation | `test_rate_buffer_is_exact_under_low_decimal_precision` |
| Celery library environment overrides bypassed the validated broker and could enable a result backend | Reject broker/read/write/result environment overrides at factory construction; error names only, no values | `test_celery_environment_overrides_cannot_bypass_central_configuration` |
| Dispatcher replaced the original correlation ID with the current task ID | Carry the validated correlation context through campaign messages and subsequent pages | `test_dispatch_preserves_original_correlation_across_pages` |
| Malformed cursor types were retried as dependency failures; future, unaligned, or excessive backfill buckets reached scanning | Validate cursor and bucket before scanning or sending any message | `test_dispatch_invalid_cursor_fails_validation_without_scanning`, `test_dispatch_invalid_bucket_never_scans_or_enqueues` |
| Missing sync payload fields raised raw Python argument errors before canonical validation | Route absent fields through existing validation, with context cleanup; apply the same handling to an absent dispatch bucket | `test_missing_sync_payload_field_is_canonical_validation_failure`, `test_missing_dispatch_bucket_is_canonical_validation_failure` |

Production fixes are confined to `src/marketing_ai/infrastructure/redis/locks.py`, `src/marketing_ai/workers/celery_app.py`, and `src/marketing_ai/workers/campaign_sync.py`. The formal testing step adds 47 regression cases: 45 ordinary cases and two real PostgreSQL cases. No existing test was removed or weakened.

The earlier P15 implementation regression also reproduced the pre-existing OAuth signature-text alias defect. Canonical encoding verification and exhaustive alternative last-character tests remain in place, with expiry and ownership checks preserved. Pre-existing P13/P14 working-tree changes were preserved.

## Acceptance and failure evidence

| Check | Behavioral evidence | Result |
| --- | --- | --- |
| Duplicate/concurrent sync | Concurrent transactions without a Redis lease produce one snapshot; subsequent delivery avoids a provider call | PASS |
| Crash before commit | A real uncommitted PostgreSQL transaction rolls back; redelivery creates one snapshot | PASS |
| Lost acknowledgement after commit | Redelivery returns duplicate even during Redis outage, retaining one row and one provider read | PASS |
| Partial dispatcher success | A broker failure after the first message retries the original cursor; repeated IDs are safe and pagination advances only after a complete page | PASS |
| Actual broker delivery | A Celery worker consumes a JSON task through disposable real Redis | PASS |
| Redis failure | Lease/rate outage fails closed without provider traffic or a snapshot; authoritative PostgreSQL data remains intact | PASS |
| Lease/rate concurrency | Real Redis proves matching-owner release, lease exclusion, atomic quota limits, shared seller budgets and independent sellers | PASS |
| Tenant isolation | Foreign seller lookup fails before provider access; the real DB composite foreign key rejects foreign references | PASS |
| Campaign state | An execution awaiting reconciliation is absent from scheduling and cannot produce an observation | PASS |
| Provider failures | Worker/HTTP/DB checks exercise timeout, connection failure, malformed response, provider rate limit, expired credentials, missing read scope, and foreign seller | PASS |
| Input/configuration | Missing IDs/bucket, malformed IDs/cursor, invalid windows and every required operational field fail safely | PASS |
| Batch/boundary behavior | Empty, singleton and full batches; stable bounded multi-seller paging; exact backfill boundary; integer storage bounds | PASS |
| Safe serialization | Only JSON accepted; Kombu rejects pickle/YAML content before decoding; no result backend or task traceback storage | PASS |
| Secret handling | Task payloads contain IDs/time; credentials are locally resolved and confined to outbound headers; errors/logs use controlled codes | PASS |
| Observability | Correlation survives dispatch pages; context is restored; controlled event fields and low-cardinality outcome/latency metrics | PASS |
| Readiness | Redis-only failure degrades background capability; mandatory database failure still returns canonical 503 | PASS |
| Configuration/architecture | Explicit load/deadline settings, lazy composition, application protocols, repository-owned persistence without commits, task-owned transactions/cleanup | PASS |
| Docker Compose | Five services resolve without developer secrets; app/worker/Beat settings agree; workers remain read-only, restricted, and JSON-only | PASS |
| Migration | Real PostgreSQL metadata comparison, upgrade/downgrade, unique/index/constraint and transaction checks | PASS |

## Exact verification results

All commands ran from the project directory using the locked environment:

| Command | Result |
| --- | --- |
| `uv run --locked ruff check .` | PASS |
| `uv run --locked ruff format --check .` | PASS; 228 files formatted |
| `uv run --locked mypy src tests` | PASS; 183 source/test files |
| `uv run --locked pytest -q` | 565 passed; 54 intentionally deselected database/container cases |
| `uv run --locked pytest -q -m database` | 49 passed on disposable PostgreSQL |
| `uv run --locked pytest -q -m container` | 5 passed, including disposable Redis/Celery and rebuilt image checks |
| `uv run --locked pytest -q tests/security tests/contract` | 54 passed, including existing AI injection and provider/internal service contracts |
| Development Compose configuration validation | PASS; explicit empty env file, no local secrets read or existing containers changed |
| `git diff --check` | PASS |

The three main pytest selections cover all 619 collected cases. Deselection is intentional marker separation, not skipped security/integration coverage. No test was skipped and no warning reported omitted critical checks. The 54 explicit security/contract checks are overlapping regression coverage, not additional unique cases.

## Applicability decisions

- **401/403/admin endpoints:** P15 adds no authenticated or administrator endpoint. Broker access is a trusted internal deployment boundary, not a seller API. Existing API authentication/permission/admin regressions pass; sync-specific seller ownership, active connections and provider read permissions are explicitly exercised. Health probes intentionally remain public.
- **Budget maximum and oversized seller instructions:** sync accepts identifiers and observation time, performs read-only provider work, and does not change budget or consume seller instruction text. Those inputs are not applicable to this task schema; existing proposal/approval/policy regressions cover their controls.
- **Invalid state transitions:** sync does not transition campaign state. Eligibility is applicable: an unsettled execution must not be scheduled/read/persisted, and the real database case proves that guard.
- **LLM/AI checks:** P15 invokes no LLM. Existing AI security/regression tests still run, including the explicit security selection; no new AI evaluation is claimed.
- **External mutation ambiguity:** P15 performs no Meta write. Database commit/acknowledgement ambiguity and partial broker publication are applicable and tested with rollback, committed redelivery, and partial-dispatch replay.
- **Concurrency/idempotency:** snapshot persistence mutates local authoritative state. Real concurrent DB transactions, uniqueness/upsert, duplicate delivery and real Redis atomic coordination directly exercise these controls.

## Operational limits and unverified deployment scope

Approved P00 defaults remain MVP assumptions. New operational fields have no runtime defaults; the development overlay supplies local demonstration settings. Shared environments require Redis TLS/ACLs, appropriate process capacity, and an actual provider-approved request quota. Hard deadlines remain below broker visibility and lease TTL; visibility exceeds the maximum retry countdown. Unsupported Celery library overrides cannot silently change those configured broker/result guarantees.

Real Meta synchronization requires an existing active connection, MCP endpoint and deployed protected-vault resolver factory. Provider simulations use realistic gateway schemas plus real PostgreSQL; no live Meta account or production credentials were used. No production failover benchmark or cloud-vault implementation is claimed. The actual broker test uses an embedded solo worker; configured deployment workers use prefork. Crash/retry simulation exercises transaction rollback and committed acknowledgement loss, not an operating-system kill benchmark.

Redis queue loss can lose pending messages. PostgreSQL snapshots remain authoritative, later periodic scans rediscover current campaigns, and bounded operator-requested reporting-day backfill is available. There is no durable outbox or automatic historical gap reconstruction. Observations are cumulative daily metrics, so multiple observation buckets must not be added together as incremental spend.

Metrics remain in process-local Prometheus registries; no deployment-level multiprocess exporter is introduced. The mandatory 24-section [P15 learning document](../learning/P15-background-performance-sync.md) explains implementation, configuration, manual checks, failure behavior and these limits.
