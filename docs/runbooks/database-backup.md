# PostgreSQL backups and retention

Purpose: preserve authoritative PostgreSQL facts and prove they can be recovered.
Responsibility: backup policy, capture, isolation, evidence and retention; this
runbook never authorizes publication or changes business limits. Dependencies:
[central configuration](../../BUSINESS_CONSTANTS.md), PostgreSQL tools, protected
storage and key custody. Used by database operations; verified by
[the restore procedure](database-restore.md) and `tests/dr/test_restore_procedure.py`.

## Owner and prerequisites

Engineering's database operations owner configures backups and records evidence.
The security owner controls backup encryption keys and independent recovery access.
The incident commander owns restoration/cutover; the product owner approves
business-impacting recovery decisions. Name actual people and escalation contacts
in the private deployment inventory before launch. No provider has been selected
by this repository; Docker-host delivery does not choose the database provider.

Supply approved deployment values through `core/config.py`. Section 9 of
BUSINESS_CONSTANTS remains authoritative: RPO_MINUTES is 15, RTO_MINUTES is 60,
BACKUP_RETENTION_DAYS is 30, RESTORE_TEST_FREQUENCY_DAYS is 90. These supersede
P23's generic longer targets. RESTORE_COMMAND_TIMEOUT_SECONDS is explicitly
required for the CLI and has no production default. Test watchdogs are synthetic.

Backup operators need verified PostgreSQL TLS, a read-only role that can read all
application tables/export snapshots, a compatible `pg_dump`, GnuPG, a reviewed
signing key and encryption recipient. Keep private config/keyring directories on
an access-controlled encrypted host; keyrings must be owned by the command user
and mode 0700, config/artifacts mode 0600.
`dr_signer` is the full fingerprint of the actual signing-capable primary key or
signing subkey, not its name or an interchangeable certificate alias. Capture
forces that exact key; verification requires the identical signing fingerprint.
With an offline primary, approve and supply the actual online signing subkey's
fingerprint for both commands. A missing, expired or revoked pinned key must fail
instead of silently selecting a replacement. See [GnuPG key selection](https://www.gnupg.org/documentation/manuals/gnupg/Specify-a-User-ID.html). Secrets go in a protected configuration
file, never command arguments, source control, logs, build arguments or tickets.

## Configure managed recovery before launch

1. In the selected provider's reviewed configuration, enable automated base
   backups **and continuous WAL archiving/PITR**. Set the recoverable window to
   at least BACKUP_RETENTION_DAYS. Record the provider configuration export,
   database major version, cluster identity and earliest/latest recoverable points.
2. Set/verify archive upload and recovery-point freshness against RPO_MINUTES,
   including low traffic and archive upload failures. Provider claims about a
   scheduled backup are insufficient evidence of WAL continuity. Alert on a gap
   and fail the recovery gate; obtain approved alert values centrally under P21.
3. Enable encryption in transit and at rest using reviewed key management. Keep
   a recoverable independent key copy/authorization, including keys required by
   the P07 token vault. Expired/lost encryption keys can make good backups useless.
4. Store a recovery copy in a different failure/security boundary: a separate
   provider account/project or approved off-site storage. Restrict delete access
   separately from production runtime credentials. Enable reviewed immutability
   where supported. Same-disk dumps, replicas and Redis snapshots are insufficient.
5. Test provider recovery into a **new isolated cluster**, never overwrite the
   active database. Verify timeline/recovery-point evidence and archive completeness
   with the provider's documented restore API. Record the exact API/CLI for the
   selected provider in the private inventory; guessing a cloud-specific command
   before selection would be unsafe.
6. Preserve separately reviewed role grants, extensions, parameter/TLS settings,
   secret references, application image digest and vault key versions. `pg_dump`
   does not capture cluster-wide roles or infrastructure. Do not export role
   passwords into an ordinary evidence receipt.

PITR needs base backups plus a continuous WAL sequence. Logical exports are
supplementary portable recovery evidence, not a replacement for it. See
[PostgreSQL PITR](https://www.postgresql.org/docs/17/continuous-archiving.html).

## Suggested retention tiers

| Tier | Retain and verify | Policy boundary |
|---|---|---|
| Immediate recovery | Managed base backups and continuous WAL | Entire configured retention window; latest recovery point satisfies configured RPO |
| Independent recovery | Signed/encrypted logical exports and isolated restore receipts | Separate storage/credentials; retain at least the configured window |
| Long-term archive | Optional legal/finance-approved cold copies with recoverable keys | No extra duration is authorized; approve a new centralized constant before enabling |

Never expire the only proven recovery chain. Confirm a newer complete base/WAL
chain and independent restore proof before provider lifecycle deletion. Apply
holds for incidents/legal needs. Record deletion and key retirement separately;
retain compatible keys until every backup using them has expired under policy.

## Exact logical-capture commands

Run in the reviewed checkout, using a protected **backup-role** configuration
with all required Settings values, including RESTORE_COMMAND_TIMEOUT_SECONDS.
The commands below reference operator-supplied paths and reviewed fingerprints;
none supplies a production secret or numerical operating default.

```bash
uv sync --locked
umask 077
# dr_backup_config, dr_backup_keyring, dr_signer, dr_recipient,
# dr_backup_file, dr_seller_id and dr_draft_id come from the private inventory.
uv run --locked python scripts/create_backup.py \
  --config-file "$dr_backup_config" \
  --keyring "$dr_backup_keyring" \
  --signing-key "$dr_signer" \
  --recipient "$dr_recipient" \
  --seller-id "$dr_seller_id" --draft-id "$dr_draft_id" \
  --output "$dr_backup_file"
```

The smoke witness is a real, authorized, nonempty campaign draft from the source
snapshot. Its identifiers remain inside the encrypted artifact. An empty service
needs a separately reviewed synthetic witness in a disposable clone; the CLI
refuses to pretend an empty table proves restored campaign state.

Capture holds a REPEATABLE READ, READ ONLY exported snapshot while `pg_dump
--format=custom --snapshot` reads it. The manifest contains the conservative
transaction-start recovery point, migration head, dump checksum, schema fingerprint,
exact table counts and tenant-scoped smoke expectations. Counts sampled before or
after an unrelated dump are invalid under concurrent writes. The bundle is both
signed and encrypted; authenticated decryption requires the reviewed signing key.
The source receives no writes. Encrypted output publishes exclusively and atomically;
concurrent captures cannot overwrite or remove another completed artifact. Source
count scans/exported snapshots can consume capacity and hold back vacuum: size the
watchdog against representative data and schedule reviewed exercises away from peak
traffic. Logical-export scans do not replace managed-provider continuous backups.

Successful capture reports **CAPTURED_UNVERIFIED**, never backup acceptance.
Transfer only the encrypted artifact to approved independent storage with TLS and
private access. Record its immutable object/version ID and checksum in the private
inventory, then run [restore verification](database-restore.md). Keep stdout receipts
private: counts and operational identifiers are still sensitive metadata.

## Verification and abort conditions

Accept a backup only after signature/checksum verification, actual isolated restore,
matching head/schema/constraints/audit triggers/counts and an application repository
read. Archive the receipt and actual provider PITR recovery proof separately. Abort
on missing/expired keys, inaccessible storage, unverified artifact provenance,
wrong role, missing source witness, incomplete counts, timeout, failed signature,
WAL gaps, unknown recovery point or exceeded objective. Never suppress stderr/gate
failures by assuming success; the public command withholds unsafe child output.

## Operational restore schedule

The database owner creates a recurring protected recovery exercise every
RESTORE_TEST_FREQUENCY_DAYS and after backup-provider/key/version changes. Read
that interval from Settings; do not duplicate it in a hand-maintained cron literal.
Record last **production-representative successful** exercise, its receipt, owner,
next due date and escalation contact in the operations calendar. Compute next due
as last successful verification plus the configured interval; failed drills do not
reset the clock. Before launch, execute the first exercise rather than scheduling
an unproven future one. CI's synthetic restore runs additionally on PR/main changes
and does not reset the production exercise date. This repository has not scheduled
an external calendar or verified a managed provider; those remain launch evidence.
