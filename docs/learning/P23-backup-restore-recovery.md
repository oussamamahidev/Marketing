# P23 — Backups, real restore verification and safe recovery

This chapter explains the implemented recovery tooling and the production proof
still required. Read the [validation record](../architecture/p23-validation.md)
for measured results; P22's unresolved gate is not cleared by a local restore.
The runbooks are [backup](../runbooks/database-backup.md),
[restore](../runbooks/database-restore.md), [Redis loss](../runbooks/redis-loss.md)
and [Meta outage](../runbooks/meta-outage.md).

## 1. What We Built

P23 adds a consistent read-only PostgreSQL export, a signed/encrypted portable
artifact and a verifier that restores it into an entirely separate database.
The verifier reads a restored campaign through the actual application repository,
checks tenant isolation, and verifies the schema, counts and audit protections.
Four runbooks explain provider backups/PITR, retention, incident fencing, Redis
loss, Meta outage and the operational exercise schedule.

This is more evidence than a successful `pg_dump` command: PostgreSQL actually
imports the backup and application code actually reads its persisted state. It
still does not prove managed-provider PITR, representative-size recovery or safe
production cutover. Those need provider/incident evidence and resolved release gates.

## 2. Objectives of This Phase

Understand whether critical authoritative state can survive infrastructure loss,
how much history might be lost, how long verified recovery takes, and how to stop
recovery from accidentally duplicating Meta spend. Use the owner-approved
RPO_MINUTES and RTO_MINUTES rather than the prompt's generic suggested limits.
The current configured targets are 15 minutes and 60 minutes respectively.

Backups must remain recoverable across loss of the original provider/account and
key access path. Recovery must preserve exact approvals, operation identity,
audit evidence and tenant scope. Redis message history cannot establish any of them.

## 3. Files Created

| File | Why it exists |
|---|---|
| `src/marketing_ai/operations/recovery.py` | Typed manifests, consistent capture, safe subprocesses, schema verification and owned sandbox coordination |
| `scripts/create_backup.py` | Explicit operator command that creates an unverified signed/encrypted candidate |
| `scripts/verify_restore.py` | Explicit operator command that restores/verifies a candidate without accepting an existing target |
| `tests/dr/test_restore_procedure.py` | Named-boundary checks and real encrypted PostgreSQL recovery/corruption scenarios |
| `docs/runbooks/database-backup.md` | Backup/PITR/encryption/retention/key/schedule ownership and capture commands |
| `docs/runbooks/database-restore.md` | Isolated verification and full incident sequence with mutation fencing |
| `docs/runbooks/redis-loss.md` | What disappears, what survives, and controlled SQL-derived queue recovery |
| `docs/runbooks/meta-outage.md` | Degradation, unknown outcomes, authorized reconciliation and resumption |
| `docs/architecture/p23-validation.md` | Results, applicability, failures and required follow-up proof |
| This chapter | Theory, actual implementation, commands, debugging and learning exercises |

## 4. Files Modified

`core/config.py` and `.env.example` add the optional positive
RESTORE_COMMAND_TIMEOUT_SECONDS, required when an operator command is invoked.
BUSINESS_CONSTANTS documents that responsibility without choosing a new production
value. The application does not suddenly require an unused recovery capability.
The non-functional requirements explain measurable recovery and the acceptance
boundary. CI includes `tests/dr` in its real integration selection. Learning indexes,
project guide/roadmap and README link the new feature with honest status.

No schema migration, business policy, provider mutation route or Redis authority
is introduced. The earlier workspace changes and unresolved P22/QA findings remain.

## 5. Architecture Explanation

Recovery is a trusted operator capability beside the HTTP/worker composition.
It uses typed configuration and existing infrastructure/repository primitives.
It does not create a second campaign workflow or bypass Domain policies.
A successful read verifies persistence, never publication authorization.

```mermaid
flowchart LR
  S[Authoritative PostgreSQL] --> E[Read-only exported snapshot]
  E --> B[Signed encrypted bundle]
  B --> G[Signature integrity and revision gate]
  G --> D[Owned network-disabled PostgreSQL]
  D --> V[Counts constraints audit and ORM checks]
  V --> R[Tenant repository read in read-only transaction]
  R --> C[Cleanup and scoped receipt]
```

The verifier accepts a backup, keyring, trusted signer, immutable PostgreSQL image
and incident timestamp. It accepts **no restore target URL**. The live DATABASE_URL
is not consulted by verification. Only capture explicitly reads the backup-role
source URL. This separation makes an accidental production overwrite harder.

## 6. Request / Data Flow

Capture connects through a protected PostgreSQL URL, starts REPEATABLE READ READ
ONLY, exports a snapshot, counts tables and records schema/smoke expectations
within that snapshot. `pg_dump --snapshot` imports the same snapshot while the
exporting transaction remains open. After dump completion, the manifest contains
its checksum and conservative transaction-start recovery point. GPG signs and
encrypts a tar containing exactly `manifest.json` and `database.dump`.

Verification authenticates the artifact before trusting the manifest. It rejects
unexpected archive members and changed bytes, checks the Alembic head and objective
budget, and starts a UUID-owned network-disabled PostgreSQL container. PostgreSQL
restores in one transaction. A SELECT-only role verifies the schema/counts and reads
the exact witness through CampaignDraftRepository. A different seller receives no
record. Cleanup removes only owned resources before PASS is emitted.

## 7. Theory You Need to Understand

**RPO** measures lost history, not backup job duration. If an incident happens after
a snapshot, the gap is incident time minus snapshot time. The clock must come from
trusted provider/snapshot evidence; a file modification date or download time is
not a recovery point. WAL replay can recover commits after a base backup; a logical
dump cannot recover those later commits by itself.

**RTO** measures restored service, not just import speed. Provisioning, downloading,
key retrieval, import, schema/application checks, external reconciliation and routing
all consume time. P23's receipt measures isolated verification from the supplied
incident start, including its setup/cleanup. It deliberately excludes any claim
that production mutation readiness has been restored.

**MVCC snapshots** let a read-only export see stable rows while other transactions
continue. Counting live tables separately would produce false mismatches under
concurrent writes. An exported snapshot remains usable only while its owning
transaction stays open; losing that transaction invalidates the export.

**Encryption and signatures** solve different problems. Encryption hides content;
signatures establish provenance from an approved key. Encryption alone does not
prove that the artifact came from the backup owner. Signature trust must use the
reviewed fingerprint, not any key included in an incoming file. Retained keys and
separate custody are essential recovery dependencies.

**Database and external history** do not share one atomic transaction. Meta may
have applied a write after the restored snapshot, while PostgreSQL lost the intent
or consumed approval. A restored APPROVED row is not proof that its effect never
happened. Financial recovery must inventory remote effects and remain fenced until
ambiguity is resolved.

See [PostgreSQL SQL dumps](https://www.postgresql.org/docs/17/backup-dump.html)
and [continuous archiving](https://www.postgresql.org/docs/17/continuous-archiving.html).

## 8. Practical Implementation Explanation

`capture_backup` keeps the exporting connection open until pg_dump finishes. It
creates a private libpq service file so TLS/query parameters survive into the
external tool without putting the URL/password in command arguments. Its result
is CAPTURED_UNVERIFIED. Existing output is rejected. Encryption occurs in private staging, followed by
exclusive atomic publication; a competing capture cannot overwrite or delete an
already completed artifact. Failed encryption leaves no published partial output. Temporary plaintext remains private and is removed on normal exit.

`decrypt_bundle` requires private owned inputs, integrity-protected decryption and
the expected current GPG signature. Expired/revoked/error status records reject
the artifact even when GPG returns zero and includes VALIDSIG. It reads only two regular archive members and writes
fixed filenames, avoiding archive-controlled paths, permissions and symlinks.
The manifest is a strict declared schema and dump bytes must match its checksum.

`verify_restore` creates tmpfs PostgreSQL storage and a private host Unix socket.
It publishes no network port and uses `--network none`; restored database functions
cannot contact actual providers. The initialization socket remains available inside
the container because PostgreSQL's official entrypoint needs it. Readiness waits
for the final PostgreSQL process, rather than the temporary initialization server.

The owner restores schema/data, then grants a separate NOSUPERUSER, NOCREATEDB,
NOCREATEROLE role SELECT access. Verification uses that reader and READ ONLY
transactions. Finally removes the owned container even after failed verification;
a cleanup failure rejects the run. SIGKILL/daemon loss requires the documented
ownership-checked manual cleanup, never blanket resource deletion.

## 9. Important Classes, Functions, Interfaces, and Schemas

| Symbol | Responsibility and boundary |
|---|---|
| `BackupManifest` | Versioned artifact format, aware recovery point, schema/dump hashes, counts and smoke witness; extra fields are rejected |
| `SmokeRecord` | Seller/draft identity plus exact budget/version/status/digest expectations inside encryption |
| `Commands` | Explicit deadline, bounded subprocess, sanitized child environment, safe UUID lifecycle logs and finite metrics |
| `check_objectives` | Inclusive configured RPO/RTO boundaries; rejects future recovery points and exceeded objectives |
| `schema_hash` | Stable database catalog fingerprint of columns/defaults, constraints, indexes, functions and trigger enablement |
| `canonical_constraint` | Narrow normalization of PostgreSQL's equivalent VARCHAR-array to TEXT-element cast after dump/reload; preserves literals/operators/bounds |
| `require_schema_head` | Exactly one current Alembic head matching the artifact; no automatic repair migration |
| `verify_database` | Revision/count/schema/ORM checks followed by real application smoke |
| `application_smoke` | Tenant-scoped repository lookup in read-only transaction and exact witness comparison |
| `verify_restore` | Owns isolated lifecycle; never accepts a live target or calls Meta |

These interfaces accept explicit typed values; they do not import live settings or
connect to dependencies at module import. Unknown driver/GPG diagnostics remain
private rather than becoming public exception messages.

## 10. Database Changes

There is no new migration. P23 restores the existing schema at its recorded Alembic
head. SQLAlchemy metadata is compared read-only without applying DDL. Exact counts
include approvals, executions, idempotency, Meta connection references, performance/
commerce snapshots, recommendations, assistant state, audit, notifications and
write controls. Audit immutability is a schema property, not merely a nonempty table.

Logical dumps omit cluster roles/parameter/network/key configuration; the runbook
requires that inventory separately. The verifier creates its own sandbox roles,
so it proves restored data/schema rather than production role provisioning.

## 11. API Changes

None. Operator commands are separate from the seller HTTP API. No public upload,
backup download, schema inspection or restore endpoint is introduced. A restore
receipt is operational evidence, not seller-facing JSON and not permission to write.
Normal HTTP error contracts and request authorization remain unchanged.

## 12. Security Considerations

Backups contain token ciphertext, tenant identifiers, instruction/message history
and business data. Encrypted bytes and plaintext restores both need controlled
storage/access. Use mode 0600 files, mode 0700 private keyring/config directories,
encrypted temporary storage/swap, verified PostgreSQL TLS and reviewed immutable
container images. Keep production secrets out of the Docker recovery context.

GPG receives keyring/fingerprint metadata, not passphrases in CLI arguments.
The supplied signer identifies the exact signing-capable primary key or subkey.
GPG normally may select another signing subkey even when given a primary
fingerprint. A real adversarial test reproduced capture success followed by
verification failure for that same reviewed fingerprint. Capture now uses GPG's
exact-key selector internally; verification still requires the actual pinned signer.
This also supports an offline primary with a separately reviewed online signing
subkey without broadening which signatures are accepted. [GnuPG documents the
exact selector](https://www.gnupg.org/documentation/manuals/gnupg/Specify-a-User-ID.html).
Protected keys must be available through the authorized agent/custody mechanism;
expired/unavailable keys fail. CI keys are disposable synthetic keys, not deployment
examples. Runtime/service credentials are not forwarded to GPG/Docker helpers.

The verifier rejects remote Docker endpoints before decryption, avoiding plaintext
backup transfer to another daemon. The restored database has no network access,
public port or live mount. A PostgreSQL
backup can include executable functions; only approved authenticated backups belong
in the dedicated recovery host. Container isolation does not eliminate trust in
the Docker daemon or database image. A receipt excludes raw rows/IDs, URLs, keys,
commands and stderr; counts still belong in private evidence storage.

## 13. Error Handling

Commands return nonzero on failure and finite safe codes such as PRIVATE_INPUT_REQUIRED,
BACKUP_AUTHENTICATION_FAILED, BACKUP_CHECKSUM_MISMATCH, SCHEMA_REVISION_MISMATCH,
TABLE_COUNT_MISMATCH, SCHEMA_INTEGRITY_FAILED, APPLICATION_SMOKE_FAILED,
DEPENDENCY_TIMEOUT, RPO_EXCEEDED or RTO_EXCEEDED. Unclassified errors use a generic
safe failure code. Raw Pydantic/driver/subprocess exception messages never print.

The complete Linux restore phase has a signal watchdog, including synchronous
schema/Python work; cleanup runs separately under its explicit command watchdog.
SIGTERM/SIGINT use normal cleanup. SIGKILL/daemon failure require manual recovery.
Each external operation logs request_id/correlation_id, bounded stage/outcome and
elapsed seconds. Counter/histogram labels contain only operation/outcome. UUIDs,
tenant IDs, file paths and credentials never become metric labels. A prior successful
stage does not override a later failed import/check/cleanup.

## 14. Testing Strategy

Default cases test named objectives below/at/above their boundary, missing watchdog,
private input rules, future/expired timestamps, immutable image requirements and
bounded command failure. The real database selection uses the existing disposable
PostgreSQL fixture, creates all migrations and nonempty campaign/audit state, and
signs/encrypts an actual exported custom dump with disposable GPG keys. The CLI
fixture uses the matching pg_dump binary in its own PostgreSQL container, avoiding
a dependency on whatever older client is preinstalled on a hosted runner.

The positive drill restores independently and uses the real tenant repository.
Negative cases corrupt ciphertext, change signer/counts/constraints/trigger state
or smoke expectations and require failure. A real GPG key-expiry test uses a
synthetic verification clock and proves expiration fails closed. Real CLI capture/restore and repeated
verification also pass. Concurrent capture keeps exactly one completed artifact;
a source commit during dump is excluded by the shared snapshot. Malformed signed
archives/checksums, partial imports and cancellation fail with owned cleanup. Read-only transaction checks prove
writes are rejected. No pytest success is relabeled production PITR acceptance;
production-size/key/provider/reconciliation evidence remains separately required.

The P23 testing pass adds strict malformed-manifest cases (invalid/missing IDs,
zero budget/version, invalid counts, naive timestamps and extra fields), actual
unsigned-ciphertext/signed-plaintext rejection, public-only keyring and revoked-key
failures, signed symlink/duplicate tar rejection, and function/index/default damage.
Real SIGTERM and deadline signals after sandbox creation exercise cleanup. A
simulated Docker cleanup failure cannot return PASS; its retained container label
identifies the owning request and the test performs ownership-specific teardown.
The boundary fault injection controls dependency failure timing, while real GPG,
PostgreSQL, schema comparisons and repository reads prove the security rules.

## 15. Commands Used

Run from the repository; `uv run --locked` ensures installed project dependencies
rather than system pytest/mypy missing FastAPI/Pydantic. GPG and Docker must be
installed for real drills; a compatible PostgreSQL client is required for source
capture outside the Docker test seam.

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest -q
uv run --locked pytest -q -m database
uv run --locked pytest -q -m container
uv run --locked pytest -q -m database tests/dr/test_restore_procedure.py
uv run --locked python scripts/create_backup.py --help
uv run --locked python scripts/verify_restore.py --help
```

The real DR selection is included in CI's integration command. A missing Docker/GPG
is a failure; the suite does not silently skip restore verification.

The completed P23 testing pass adds 24 adversarial cases, for 61 focused cases:
29 pure/default and 32 real PostgreSQL/GPG. Full selections pass with 992 default,
120 database and 13 Docker/Redis cases. These are 1125 distinct tests, not the
focused cases added again. Ruff, formatting and strict mypy pass. The scoped source
secret scan has zero unreviewed matches; the unchanged full workspace security gate
remains FAIL. Read [the current validation record](../architecture/p23-validation.md)
for private evidence paths and production acceptance blockers.

## 16. How to Test It Manually

Start with the explicit source capture and isolated verification commands in the
[backup runbook](../runbooks/database-backup.md#exact-logical-capture-commands)
and [restore runbook](../runbooks/database-restore.md#exact-isolated-verification).
Use reviewed private metadata and a disposable authorized source first. Inspect
CAPTURED_UNVERIFIED, then the final scoped PASS receipt after actual restore/cleanup.

Change the expected signer, use an older-than-RPO recovery point, corrupt a copy
of the encrypted artifact, or point at a public-readable input: each must fail.
Do not change a live database to simulate damage. Use the isolated test fixture for
schema/trigger/counter corruption. Confirm the verifier offers no target URL and
never touches your local Compose volume or provider account.

For production, perform provider PITR/key recovery into a new isolated cluster,
record actual recovered timeline/point, validate the appropriate release and then
rehearse external reconciliation and controlled cutover with writes fenced. The
incident clock starts before provisioning/download; a local CLI PASS alone is
insufficient. Retain signed private receipts and update the real exercise calendar.

## 17. Design Decisions

Use the existing operations package, Settings, PostgreSQL tools and repository
rather than introduce a new backup service or cryptography package. GPG provides
a maintained operator-facing signing/encryption boundary. Provider selection remains
an owner/infrastructure decision; provider-specific PITR commands cannot be fabricated.

Prefer one atomic restore transaction and exact snapshot evidence to best-effort
imports or guesses about expected counts. Fail on a mismatched revision rather than
automatically upgrading it. Require a nonempty smoke witness so a newly created empty
database cannot masquerade as recovered application state. Preserve original keys/
remote evidence separately because database bytes alone do not recover external truth.

## 18. What I Should Learn From This Phase

Explain the difference between a captured artifact, a verified restore and recovered
production service. Trace how one exported snapshot binds dump/counts/witnesses while
concurrent writes continue. Explain why encryption without signing and signing without
retained keys are incomplete. Demonstrate a tenant-scoped read with a SELECT-only role.

Practice measuring history loss and total incident duration from trustworthy evidence.
Explain why restoring an old approval cannot authorize a repeated Meta write and why
losing Redis cannot erase SQL spending controls. Identify which claims need real
provider/production-scale proof beyond the local test fixture.

## 19. Interview Questions From This Phase

| Question | Answer direction |
|---|---|
| Is a successful backup job enough? | No; decrypt/restore and verify critical application state, schema, keys and objectives |
| Why exported snapshots? | Counts and pg_dump must observe the same MVCC state under concurrent writes |
| What is required for PITR? | Compatible base backup plus continuous retained WAL and verified recovery timeline |
| Why not restore over production? | Preserve evidence and avoid irreversible overwrite; verify a new isolated target |
| What survives Redis loss? | Durable SQL intents/approvals/cost/audit; queue/counter/lease contents are ephemeral |
| Can old approvals be replayed after PITR? | No; remote effects may survive lost local history, requiring reconciliation and current authority |
| Why a separate read role? | Verification should read state without accidentally mutating recovered business facts |
| Why can schema hashes differ after dump/reload? | PostgreSQL may deparse equivalent casts differently; normalize only proven equivalents and retain integrity checks |
| Does a two-second fixture restore prove RTO? | No; full production-size service recovery includes provisioning, keys, reconciliation and cutover |

## 20. Common Mistakes

Treating Redis persistence or a replica as an independent authoritative backup;
counting current rows instead of snapshot rows; using dump completion/download time
as the recovery point; keeping backups and keys in the same failed account; dropping
constraints to obtain green checks; logging raw tokens/driver stderr; restoring with
workers running; interpreting restored APPROVED as unused; calling pg_restore success
production acceptance; and resetting the exercise schedule after a failed drill.

The official PostgreSQL image also runs a temporary initialization server. A
successful early pg_isready is insufficient if the database is not fully initialized.
P23 waits for the final server and preserves the entrypoint's internal socket.

## 21. Debugging Guide

| Symptom | Controlled investigation |
|---|---|
| PRIVATE_INPUT_REQUIRED | Verify actual ownership, file 0600/keyring 0700 and absence of symlink inputs |
| Dependency timeout/failure | Check tool availability, reviewed Docker context/image cache and authorized GPG agent; inspect protected diagnostics without printing secrets |
| Signature/authentication failure | Confirm exact reviewed signing fingerprint, validity and authorized key access; do not accept an arbitrary incoming key |
| Revision mismatch | Use the release corresponding to the snapshot and rehearse approved upgrades separately |
| Count/schema mismatch | Check snapshot provenance, archive completeness and constraint/trigger state in a disposable clone |
| ORM schema mismatch | Inspect metadata diff privately; do not apply create_all to hide restore defects |
| Witness missing/wrong | Verify tenant/draft belonged to the signed snapshot; stale or incorrect expectations must fail |
| RPO/RTO exceeded | Recheck trusted incident/recovery timestamps, provider freshness and measured capacity; do not relax approved constants for a pass |
| Cleanup failure | Keep incident fenced and remove only request-owned recovery resources after ownership verification |

Unexpected raw diagnostics belong in protected operator investigation, not public
stdout. Correlation IDs join finite stage events without exposing resource payloads.

## 22. Connection to Previous Phases

P00 defined authoritative recovery objectives; P03 provided migrations/sessions;
P04 tenant scope; P07 encrypted references and key custody; P09 campaign persistence;
P11 exact approval; P12 durable execution; P13 ambiguity reconciliation; P15 ephemeral
workers and durable snapshots; P16 commerce truth; P18 assistant history/cost; P19
append-only audit/write control; P20 fail-closed coordination/security; P21 safe
telemetry; and P22 protected deployment/compatibility gates. Recovery must preserve
all those boundaries rather than merely restore a table list.

P22's existing security, hosted acceptance and critical backend findings are still
open. P23 does not repair unrelated business defects or approve a later release.

## 23. Preparation for the Next Phase

Before accepting the next implementation gate, resolve P22/real backend/security
blockers and obtain provider/key/full-service DR01 evidence. Name real owners, choose
an approved provider, configure actual backup retention/freshness, provide operational
watchdogs and schedule the production-representative exercise. No external deployment,
live restore, calendar update or financial Meta write was performed by this change.

## 24. Final Phase Summary

P23 provides explicit operator recovery procedures and actual signed/encrypted
PostgreSQL restore verification using current schema and tenant application reads.
A candidate becomes locally verified only after every check and owned cleanup
succeeds. Production recovery and the overall phase gate require separate managed
PITR, retained-key, reconciliation, scale and prerequisite acceptance evidence.
