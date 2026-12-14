# PostgreSQL restore verification and incident recovery

Purpose: restore an actual backup, prove critical state is readable, and avoid
new spending while local and remote histories disagree. Responsibility: isolated
verification and operator-led incident sequence; not automatic cutover or Meta
mutation. Dependencies: [backup policy](database-backup.md), typed Settings,
GnuPG, Docker/PostgreSQL and existing tenant repository. Used by database operations;
tested by `tests/dr/test_restore_procedure.py`.

## Owner, prerequisites and objective clock

The incident commander authorizes the incident fence and approves cutover with
database operations/security owners. Record accountable names in the private
inventory. RPO_MINUTES and RTO_MINUTES are owner-approved, not suggested defaults:
15 minutes of maximum lost database history and 60 minutes to recover service.
Measure incident/drill start in UTC, latest recovered commit/snapshot point from
trusted evidence, and full read/mutation readiness. RPO is incident time minus
recovered point. RTO includes provisioning, download, decryption, restore, checks,
reconciliation and cutover. A short local SQL import does not prove full-service RTO.

For CLI verification: private config/artifact/keyring, unlocked authorized key
access, expected signer fingerprint, compatible reviewed immutable PostgreSQL
image digest already present locally, Docker daemon, locked environment and
migrations for the backup's application release. The trusted signer is the exact
actual signing-key/subkey fingerprint supplied during capture; a primary fingerprint
does not implicitly approve every signing subkey. Reject unsigned ciphertext,
signed plaintext, unavailable decryption keys and revoked/expired signatures. Docker administrative access is
trusted; run this on a dedicated encrypted recovery host with a local Unix-socket Docker daemon with no live credentials
in its Docker context. Temporary plaintext is sensitive; use encrypted temporary
storage/swap and exclude it from backups/indexers. Keys never enter the sandbox.

## Exact isolated verification

```bash
uv sync --locked
umask 077
# Supply these reviewed private-inventory values; no target DB URL is accepted.
# dr_restore_config contains explicit RESTORE_COMMAND_TIMEOUT_SECONDS.
# dr_postgres_image is postgres@sha256:<reviewed-digest>, cached beforehand.
# dr_incident_at is recorded when the incident/drill starts, before downloads/provisioning.
uv run --locked python scripts/verify_restore.py \
  --config-file "$dr_restore_config" \
  --backup "$dr_backup_file" \
  --keyring "$dr_restore_keyring" \
  --trusted-signer "$dr_signer" \
  --postgres-image "$dr_postgres_image" \
  --incident-at "$dr_incident_at" > "$dr_receipt"
```

Zero exit plus the final JSON **PASS** proves only the named isolated logical
restore checks. Nonzero is a failure even if earlier stages succeeded. Settings'
DATABASE_URL is required by the shared configuration model but is **never used as
a restore target**. The verifier generates its own UUID container, tmpfs database,
private Unix socket and owner/SELECT-only roles. No published port, existing named
volume, production host or Redis connection is accepted. PostgreSQL networking
is disabled; arbitrary restored SQL cannot contact Meta/commerce providers.

1. Verify private input permissions, encryption integrity, expected signature,
   archive member allowlist and dump checksum. No arbitrary tar paths are extracted.
2. Reject backups from a different Alembic head. Use the corresponding reviewed
   application release to verify older backups, then rehearse reviewed upgrades
   separately in the clone. Never upgrade a bad restore to hide its schema mismatch.
3. Reject future/unknown recovery points or RPO/RTO violations before restore.
   Each subprocess has its explicit watchdog and the remaining RTO budget. A Linux
   whole-phase signal watchdog also bounds synchronous schema/Python work. Normal
   SIGTERM/SIGINT cancellation uses cleanup; SIGKILL/daemon loss cannot guarantee it.
4. Restore the custom archive with `pg_restore --no-owner --no-acl
   --single-transaction --exit-on-error`. A partial restore cannot become PASS.
5. Compare migration revision, columns/defaults, constraints/validation flags,
   indexes, function definitions and enabled trigger state to the signed snapshot.
   Compare the restored schema with current SQLAlchemy metadata without applying DDL.
6. Match every public table's exact snapshot count. Require critical campaign,
   audit and singleton write-control state. A changed count or missing trigger is fatal.
7. Read the witness through `CampaignDraftRepository.get(seller_id=..., draft_id=...)`
   using a SELECT-only role in a READ ONLY transaction. Compare budget/version/status/
   payload digest and prove a different seller cannot retrieve it. No API provider,
   LLM or financial write is called.
8. Remove only the owned disposable container and plaintext temporary files in a
   finally block. Cleanup failure is a verification failure. The final receipt reports
   RPO and elapsed verification time including setup and cleanup. It explicitly says
   managed PITR, reconciled service recovery and production acceptance are unproven.

If killed with SIGKILL or the Docker daemon is unreachable, automatic cleanup may
be impossible. Stop the exercise and inspect `docker ps -a --filter
label=marketing-ai.recovery` on the recovery host. Remove only the container whose
request ID belongs to the interrupted run, after confirming ownership. Delete its
owned private temporary directory and revoke temporary access. Never run global
`docker system prune`, shared Compose `down -v`, or drop a production database.

## Real production incident steps

1. Start the UTC objective clock, freeze deployments, preserve existing logs/provider
   receipts, record the suspected failure and latest trustworthy recovery point.
2. Fence all application/worker financial dispatch **before** connecting recovered
   history to services. On the reviewed Docker host with private host metadata:

   ```bash
   docker compose --env-file "$dr_host_env" \
     -f docker-compose.production.yml stop app worker beat
   ```

   Also block Meta mutation egress/credentials at the incident control boundary.
   An old backup may restore the SQL kill switch as enabled; do not rely solely on
   that restored row. Do not clear/recreate provider campaigns or erase old evidence.
3. Restore managed PITR into a new provider-isolated cluster at the approved UTC
   target. Verify the selected timeline, WAL completeness and actual recovered point.
   Keep old storage read-only for investigation. Record provider operation identity
   and independently verify encrypted key/TLS/role/network settings. A logical export
   restored successfully does not prove managed PITR; do both exercises before launch.
4. In the isolated cluster, validate the expected release/head, constraints, tenant
   state, approvals, executions, idempotency history, audit, cost ledger, snapshots,
   encrypted-token references and write controls. Recreate least-privilege roles
   separately from the migration owner. Restore P07 keys through their protected
   custody workflow; never print or decrypt tokens as an integrity probe.
5. Verify the recovered database with the corresponding application release.
   If using this portable verifier, capture a signed logical verification export
   from the PITR clone and record a separate verification-drill start after capture.
   That receipt proves clone readability only. Preserve the **original incident
   start and actual provider recovery point** in the independent incident receipt;
   the clone's new logical snapshot/drill timestamps must never replace those when
   calculating production RPO or full-service RTO. An original incident timestamp
   earlier than the new clone export is intentionally rejected by the logical verifier.
6. Keep mutations fenced and Redis workers stopped. Inventory remote Meta activity
   since the recovered point, including effects whose execution/idempotency rows were
   lost. Compare independently retained provider references/request correlation and
   immutable off-site evidence. Reconcile all uncertain effects with authorized reads.
   P13 can reconcile retained intents; it cannot discover every lost intent by magic.
   Missing provider lookup/history is an unresolved incident, never permission to retry.
7. Expired approvals remain expired; uncertain approval use/remote writes require
   review and fresh exact-payload authorization if another write is proposed. Recheck
   seller membership, permissions, stock, margin, currency and all budget reservations.
   Do not infer unused approval from a snapshot taken before external dispatch.
8. Restore Redis as described in [Redis loss](redis-loss.md); rebuild work from SQL,
   use one Beat instance and retain write fencing during replay/reconciliation.
9. Perform protected read-only HTTP smoke, privacy/tenant checks, worker readiness
   and backlog observations. Measure full elapsed incident time; exceeding RTO fails
   the objective even when eventually recovered. Obtain explicit incident approval
   before routing traffic and lifting the independent mutation fence. Resume gradually
   and monitor the configured operational thresholds.
10. Record actual recovered point, lost-history interval, whole-service RTO, accepted
    image/cluster identity, reconciliation exceptions, approvals, key recovery, cleanup
    and follow-up work. Redact credentials/customer payloads. Revisit recovery capacity
    using representative production size, not the tiny CI fixture.

## Abort and escalation

Abort on wrong tenant/schema/image, bad signature/encryption/checksum, missing keys,
WAL gap, stale or unknown recovery point, inconsistent critical state, missing
constraints/audit protection, unreadable witness, failed cleanup, deadline, lost
provider evidence or remaining ambiguous spend. Restore another verified chain in
another disposable target; never retry against a partly restored database. Escalate
to the incident commander/security owner. Reads may be enabled under an explicit
incident policy; financial mutation remains fenced until authority is restored.

## Run the reproducible local drill

```bash
uv run --locked pytest -q tests/dr/test_restore_procedure.py
uv run --locked pytest -q -m database tests/dr/test_restore_procedure.py
```

The first selects pure fail-closed/boundary tests; the second creates a source
schema and nonempty campaign/audit state, exports a consistent snapshot, signs and
encrypts it using disposable keys, restores it independently and reads it through
the real repository. It also checks wrong signer/corruption, altered counts,
constraints/audit triggers, wrong smoke expectations and read-only behavior. This
is real PostgreSQL recovery with synthetic data, not a live account/production drill.
Reference: [PostgreSQL pg_restore](https://www.postgresql.org/docs/17/app-pgrestore.html).
