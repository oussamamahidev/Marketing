# Backward-compatible database release strategy

PostgreSQL is authoritative. Migration commands run explicitly before rollout;
API/worker startup never runs migrations. P22 introduces no business-table
revision. Existing head is `0011_audit_notifications`.

## Expand, migrate, contract

Expand: add compatible tables/nullable fields/indexes and keep old readers and
workers working. Review locking, index construction, time/resource impact and
how old/new versions interpret data. CI tests alone cannot establish compatibility.

Migrate: backfill deterministically in bounded, restartable batches using existing
operational limits and a separately reviewed plan. Maintain old/new reads during
the intended release window. Do not assume a large backfill belongs in one
blocking deployment transaction.

Contract: remove old columns/tables/paths only after the documented compatibility
window closes, old workers are drained and rollback/backups have been reviewed.
The automated P22 controller rejects contract migrations and obvious destructive
DDL. Contract operations need a separate maintenance procedure; do not bypass
the guard or automatically downgrade after rollout failure.

## Required compatibility review

Supply a private JSON matching `CompatibilityReview` in
`operations/releases.py`. It binds source commit, exact target head, accepted
current heads, previous immutable image, schema heads that previous image can
read, expand-only phase, reviewed pending-revision hashes and reviewer identity.
No sample digest/approval is deployed automatically.

```json
{
  "source_sha": "<exact CI source commit>",
  "target_head": "<candidate schema head>",
  "allowed_current_heads": ["<current database head>"],
  "rollback_image": "ghcr.io/<owner>/<repository>@sha256:<previous digest>",
  "rollback_supported_heads": ["<candidate schema head>"],
  "migration_phase": "expand",
  "reviewed_revision_hashes": {"<pending revision>": "<reviewed file SHA-256>"},
  "reviewer": "<responsible reviewer>",
  "bootstrap": false
}
```

For this P22 release, with an existing database already at the candidate head,
there are no pending business migrations and the hash map is empty. An explicitly
reviewed fresh bootstrap has null previous image, `bootstrap=true` and a hash for
every revision that will run. A typo/unknown head, changed file, incompatible
previous digest or unreviewed chain blocks migration.

The Python guard reads revision metadata without executing it, requires a linear
chain and matches exact pending file bytes. It rejects obvious destructive
upgrade calls such as drop/rename/alter. Review remains essential: Python helpers,
dynamic SQL and semantic data changes cannot be certified safe by an AST check.
The environment reviewer must inspect all reviewed hashes and business/schema
compatibility. Hash matching is evidence of the reviewed input, not proof of safety.

## Failure handling

1. A failed preflight/migration/head verification returns nonzero; no service
   rollout or successful release receipt follows it. Existing services remain.
2. Inspect actual Alembic current head and transactional outcome through a
   protected operator session. PostgreSQL transactional DDL rolls back supported
   failed revisions; non-transactional work can need explicit cleanup.
3. Fix forward with a new reviewed revision/image. If a revision already applied,
   do not edit its historical file or use `stamp` to conceal the failure.
4. Retry only after determining the authoritative head and updating the exact
   compatibility review if partial progress requires it.
5. If migration succeeded but application smoke fails, restore only the reviewed
   compatible previous image. Leave the expanded schema intact.

Test failed migrations and downgrade/re-upgrade exercises only on disposable
PostgreSQL databases. Production backup/restore and recovery objectives remain
P23 scope; P22 does not claim those procedures have been implemented or verified.
