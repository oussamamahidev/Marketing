# PostgreSQL schema and persistence

## Document responsibility

This guide maps durable tables, constraints, migration lineage, tenant boundaries
and query indexes. It does not authorize direct SQL repair or choose pool/retention
policy. It depends on [ORM registration](../../src/marketing_ai/infrastructure/database/models/__init__.py),
[Alembic migration environment](../../migrations/env.py),
[Settings](../../src/marketing_ai/core/config.py) and
[BUSINESS_CONSTANTS](../../BUSINESS_CONSTANTS.md). Engineers/recovery operators use
it. [P24 checks](../../tests/test_p24_documentation.py) compare the inventory to
metadata and migration heads; real [migration tests](../../tests/integration/database/test_migrations.py)
verify PostgreSQL constraints, indexes and triggers.

## Authority and storage

PostgreSQL owns local proposals, approvals, executions, usage receipts, snapshots,
assistant history, audits and controls. Redis owns ephemeral queues, leases and
request counters, with no Celery result backend. SQL loss closes critical work.
SQL cannot roll back a Meta call; an unresolved remote effect remains durable
reconciliation work, never a row to delete for convenience.

UUIDs identify local entities; provider account/object references are strings.
SQL timestamps use timezone-aware DateTime; reporting/cohort dates use Date.
Money uses Integer/BigInteger centimes, never float or Decimal columns. Application
calculations use exact arithmetic and serialize metric values/status/reasons;
unknown values remain null, not zero. JSON stores structured proposals; JSONB
stores diagnosis/evidence/assistant/audit payloads. These are versioned structured
facts, not a vector store or a copy of entire customer/provider objects.

## Durable table inventory

| Table | Primary key | Responsibility and important guards |
|---|---|---|
| `meta_connections` | connection_id | seller-scoped lifecycle, unique credential reference/state digest, expiry/revocation; never plaintext token |
| `meta_ad_account_links` | link_id | connection/account/currency authorization; unique seller/account |
| `campaign_drafts` | draft_id | selected references, positive budget/version, payload digest, optional seller/key, structured AI output and usage |
| `approvals` | approval_id | requested/decided actors and timestamps, proposal revision/hash; unique seller/draft/version/hash |
| `campaign_executions` | execution_id | approved publication intent and remote progress; seller/execution uniqueness; nonempty key |
| `idempotency_records` | record_id | unique seller/key and execution reference, expiry; retained execution evidence is separate |
| `campaign_performance_snapshots` | snapshot_id | seller/campaign/UTC observation bucket uniqueness, nonnegative spend/counters, reporting range |
| `campaign_commerce_snapshots` | snapshot_id | seller/campaign/cohort/observation uniqueness, source/configuration/attribution versions, captured delivery assumption and minimized outcome totals |
| `campaign_recommendations` | run_id | seller/key diagnosis receipt, request/evidence digests, usage/reservation, constrained result/status |
| `assistant_threads` | thread_id | seller/thread uniqueness, bounded positive lifetime |
| `assistant_operations` | operation_id | seller/key uniqueness, tenant thread FK, four intents, running/completed/failed result constraint |
| `assistant_messages` | message_id | tenant thread/operation FK, user/assistant role, unique operation/role |
| `audit_events` | event_id | append-only allowlisted changes, actors/objects/request links and source; privileged DDL remains outside trigger protection |
| `write_controls` | control_id | global write-control singleton, positive optimistic version; not seller-owned |
| `seller_notifications` | notification_id | unique seller/dedupe key, constrained kinds, created/read timestamps |

Alembic additionally maintains `alembic_version`. It is migration bookkeeping,
not an application aggregate. There is no separate `campaigns`, `sellers`, `orders`
or OAuth-token table: campaign read views project drafts plus execution state;
commerce and identity ownership remain with the existing platform. The protected
vault persists encrypted material outside this metadata boundary via its deployment
adapter. A backup of these tables alone does not recover its keys/credential store.

## Relationships and actual tenant enforcement

```mermaid
erDiagram
    meta_connections ||--o{ meta_ad_account_links : links
    campaign_drafts ||--o{ approvals : reviewed
    campaign_drafts ||--o{ campaign_executions : attempted
    approvals ||--o{ campaign_executions : authorizes
    campaign_executions ||--o| idempotency_records : replay
    campaign_drafts ||--o{ campaign_performance_snapshots : observed
    campaign_drafts ||--o{ campaign_commerce_snapshots : attributed
    campaign_drafts ||--o{ campaign_recommendations : diagnosed
    assistant_threads ||--o{ assistant_operations : contains
    assistant_operations ||--o{ assistant_messages : records
```

These cardinalities describe foreign-key relationships; they do not imply that
all child tables have composite tenant FKs. Performance, commerce, recommendations
and assistant children do have seller-composite references. Early connection,
approval and execution foreign keys reference a single UUID: their repository/use
case must also enforce seller consistency. There is no configured PostgreSQL RLS.
Never remove `seller_id` from a query on the assumption that a global UUID is safe.
Audit and notification object IDs deliberately do not require a live aggregate
foreign key so evidence can outlive its subject.

## Index rationale and limitations

The actual names are in the [models](../../src/marketing_ai/infrastructure/database/models/__init__.py)
and migrations. Unique constraints also create PostgreSQL uniqueness indexes.
The following are explicit composite indexes, not proposed indexes:

| Index | Query/use |
|---|---|
| `ix_performance_seller_campaign_reporting` | scoped reporting-date observations, latest observed facts |
| `ix_commerce_seller_campaign_cohort` | scoped cohort corrections/latest observation |
| `ix_commerce_time_bucket` | observation retention scans |
| `ix_analysis_seller_campaign_run` | scoped campaign diagnosis pagination |
| `ix_analysis_seller_requested` | seller/day admission and history |
| `ix_assistant_threads_seller_created` | owned thread history |
| `ix_assistant_threads_expiry` | bounded expiry/retention scan |
| `ix_assistant_operations_seller_requested` | daily usage/admission |
| `ix_assistant_messages_owned_time` | ordered owned-thread messages |
| `ix_audit_seller_time` | chronological seller audit evidence |
| `ix_audit_object` | incident history by object |
| `ix_notifications_seller_created` | seller list cursor ordering |
| `ix_notifications_seller_unread` | seller unread filtering |

Single-column indexes also support seller scope, draft/status lookup, generated
AI time, snapshot buckets and idempotency expiry. They are not proof every composite
filter is optimally indexed. Campaign views use execution joins; inspect query
plans with representative owned data before adding indexes or accepting throughput.
Keep bounded cursor/batch reads. Retention cleanup and operational backup counts
can scan data intentionally; measure their impact separately. No production-sized
EXPLAIN/soak proof is supplied by P24.

## Migration lineage

Run Alembic through the installed application environment. Do not use
`Base.metadata.create_all()` as a deployment migration or `alembic stamp head`
to hide a missing upgrade. File names are not always revision identifiers.

| Revision | Change |
|---|---|
| `0001_persistence_foundation` | baseline metadata/naming foundation |
| `0002_create_meta_connections` | connection/account metadata |
| `0003_create_campaign_drafts` | tenant drafts and creation idempotency |
| `0004_add_ai_proposal_fields` | structured output provenance and usage |
| `0005_create_approvals` | exact-payload human decisions |
| `0006_create_campaign_executions` | publication and replay records |
| `0007_performance_snapshots` | Meta observations |
| `0008_analytics_snapshots` | reporting fields and commerce snapshots |
| `0009_recommendations` | advisory runs and usage reservations |
| `0010_assistant_threads` | durable assistant receipts/history |
| `0011_audit_notifications` | audit/control/notification tables and triggers; current head |

The [README](../../README.md) provides actual migration commands for the selected
Compose stack. `upgrade head` changes its selected database; first check the project
and configuration. New migrations need an upgrade test against disposable PostgreSQL,
metadata/schema parity, meaningful constraints and a reviewed rollback compatibility
plan. Avoid automatic production downgrade: rollback may need an older application
that can read the new schema or an authorized forward fix.

## Transactions, audit and financial evidence

Publication prepares/commits, claims/commits, dispatches and persists/commits in
separate phases. Read [lifecycles](../architecture/request-lifecycles.md): a failed
last commit after provider success leaves an unknown outcome. Save actor/approval/
execution identity and payload hash; row locks/unique keys cannot bridge the remote
transaction. Seller budget/cost enforcement needs its own correct SQL serialization;
existing acceptance findings show that this remains unproven in important paths.

Migration 0011 emits allowlisted audit diffs from sensitive table changes inside
the same SQL transaction. Audit UPDATE/DELETE/TRUNCATE trigger failures protect
ordinary DML; an owner/superuser capable of disabling triggers can bypass them.
Use least-privilege runtime roles and separate migration/backup administration.
Triggers hash full source-row representations but retain only approved state fields;
never expose hashes as permission or place raw prompts/tokens in audit payloads.

Performance buckets are observations of daily cumulative provider counters; summing
every hourly snapshot double-counts spend. Commerce observations revise cohorts;
select the relevant latest authoritative observation. Capture configuration version
and delivery cost in a snapshot so later assumptions do not rewrite prior profit.
Missing attribution/COGS/revenue/timezone produces missing/partial reasons.
See [profitability](../architecture/profitability.md) and the
[Orders contract](../architecture/p16-orders-analytics-contract.md).

## Retention, backup and recovery

Use the named snapshot retention, idempotency TTL and assistant lifecycle limits
through Settings; TTL expiry does not erase unresolved execution/audit evidence.
Redis loss does not justify resetting SQL approvals/cost or republishing campaigns.
[Backup](../runbooks/database-backup.md) and [restore](../runbooks/database-restore.md)
retain the P23 recovery design; its root CLI wrappers are currently absent, as the
[readiness ledger](../architecture/production-readiness.md) records. A historical
logical restore receipt is not current managed PITR/full-service acceptance. Restore
SQL and protected keys together, fence writes, and reconcile remote effects before
reopening financial operations.
