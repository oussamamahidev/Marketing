Implementation: PASS
Unit Tests: PASS
Integration Tests: FAIL
Security: FAIL
Architecture: PASS
Regression: PASS
Overall: FAIL

# P23 — Recovery validation record

Reviewed on 2026-10-10 against the supplied implementation/testing/validation P23
and the owner-approved BUSINESS_CONSTANTS. **The isolated P23 behavior passes;
the overall production/release gate remains FAIL.** Integration FAIL here denotes
missing managed/full-service recovery and unresolved prior real acceptance, not
failed local PostgreSQL tests. No next phase is approved by this record.

## Verified implementation

All requested runbooks, restore entrypoint, real DR tests and NFR integration are
present. The additional capture entrypoint/operations module are necessary to bind
an actual encrypted artifact to one consistent snapshot rather than hand-author
unreliable expected counts. The source transaction is REPEATABLE READ READ ONLY;
pg_dump imports its exported snapshot. TLS parameters are preserved in a private
libpq service file. Signed/encrypted output publishes atomically without overwrite.

The verifier accepts no existing target URL. It rejects remote Docker contexts,
unpinned images, unsafe inputs, bad/expired/revoked signatures and inappropriate
recovery points before sandbox restoration. It creates only a UUID-owned,
network-disabled tmpfs PostgreSQL instance with a private socket, restores in one
transaction and checks revision, columns/defaults, constraints, indexes, functions,
trigger enablement, ORM metadata, exact counts and a nonempty tenant witness.
Application reads use the existing repository with a SELECT-only role and READ ONLY
transaction. Cross-seller lookup returns no record. Normal cancellation/deadlines
clean owned resources; daemon loss/SIGKILL require ownership-checked manual cleanup.

RPO_MINUTES and RTO_MINUTES remain the stricter approved objectives; no new numerical
production default was selected. RESTORE_COMMAND_TIMEOUT_SECONDS is centrally typed,
optional until the capability is invoked and then required. Whole-phase Linux
watchdog and per-command deadlines bound recovery work. Lifecycle/authentication/
database-check counters/histograms use finite stage/outcome labels and canonical
UUID correlation, excluding raw rows, secret values, paths and child diagnostics.

## Measured local evidence

| Check | Result and evidence |
|---|---|
| Full default regressions | PASS: 992 passed, 133 explicitly deselected; output (`../../artifacts/p23-testing/regression-final.txt`) |
| Full real PostgreSQL selection | PASS: 120 passed, 1005 deselected; output (`../../artifacts/p23-testing/database-final.txt`) |
| Full Docker/Redis selection | PASS: 13 passed, 1112 deselected; output (`../../artifacts/p23-testing/container-final.txt`) |
| Focused P23 behavior | PASS: 29 default and 32 real database cases; included in the selections above, not additional executions |
| Ruff lint/format and strict mypy | PASS: 397 formatted files and 285 source/test files checked |
| Actual signed/encrypted restore | PASS: receipt (`../../artifacts/p23-testing/restore-receipt.json`), lifecycle evidence (`../../artifacts/p23-testing/restore-drill.txt`) |
| P23 scoped secret review | PASS: 3 scanner matches, zero unreviewed; scan (`../../artifacts/p23-testing/scoped-secret-scan-final.json`), individual review (`../../artifacts/p23/secret-review.txt`) |
| Unchanged whole-workspace security gate | FAIL: latest run reported 6320 candidates / 6300 unreviewed at scan time; output (`../../artifacts/p23-testing/security-gate-final.txt`) |
| Managed PITR, independent retention/key recovery, production exercise/cutover | NOT PROVEN; no selected/provisioned provider, credentials or production acceptance evidence |

The recorded synthetic source has 16 public tables,
including one campaign draft, two audit events and one write-control singleton.
Measured RPO was 0.142461 seconds; isolated verification elapsed
1.444726 seconds including setup/checks/cleanup.
This small fixture satisfies configured bounds but proves neither representative
production capacity nor full-service RTO. The receipt explicitly limits its scope.
No live provider account, production database, deployment environment or external
calendar was accessed/changed. Docker tests preserve developer Compose resources.

The testing pass has 1125 distinct passing cases across default/database/container
selections. Its 61 focused P23 cases overlap that total; they are not extra tests.
Ruff, format and strict mypy evidence is in `artifacts/p23-testing`. Original P23
implementation evidence remains in `artifacts/p23`; it is not overwritten.

## Adversarial coverage and applicability

Named RPO/RTO limits are checked below, at and above the boundary; future/expired
incident or recovery timestamps, missing watchdog, private-input/symlink rules,
unpinned/remote targets, command/global deadlines and sanitized failures are covered.
Real cases verify capture/restore CLI, repeated verification, competing publication,
a source commit during capture, wrong signer, ciphertext corruption, expired
signing key, changed counts, removed constraints, disabled audit trigger, missing/
wrong smoke witness, read-only behavior, malformed signed archive/checksum, old
migration head, partial import and cancellation cleanup. Expanded testing adds
malformed manifest identifiers/counts/extra fields, unsigned ciphertext, signed
plaintext, unavailable decryption keys, actual key revocation, signed symlink/
duplicate tar members, audit-function/index/column-default corruption, SIGTERM/
global-deadline cleanup and cleanup failure with request-owned manual teardown.
Reviewed primary and signing-subkey captures both restore with the exact pinned
signer; alternative subkeys do not broaden trust. Real restore never depends on
the configured live URL or Redis results.

HTTP 401/403/admin-route tests do not apply to a new endpoint because P23 adds no
endpoint. Operator authority is a private owned configuration/keyring plus database
backup privileges and trusted local Docker access; seller repository reads remain
tenant-scoped. Financial state transitions/budget maxima/page sizes/instruction
limits are not changed by recovery tooling: their existing default/database/API
regressions run, and incident financial replay remains fenced pending reconciliation.
Meta/LLM provider rate/auth failures are not called by the verifier; existing
contract/resilience tests and the outage runbooks retain those responsibilities.
Redis recovery is documented; existing real Redis tests pass, and verifier composition
never accesses Redis. These distinctions do not excuse the missing live DR proof.

Exact counts intentionally scan tables during an operational snapshot; source
capacity/vacuum impact and production-sized recovery must be measured before launch.
No automatic migration repair, database cutover, approval reset, ad activation or
external compensation was added.

## Defects found and corrected in this implementation

PostgreSQL's official initialization tools require their internal default socket;
using only the private recovery socket made initialization fail. The sandbox now
preserves the internal socket and waits for the final server, not its temporary
initialization instance. Real restore passes with no published network port.

PostgreSQL dump/reload deparses VARCHAR-array-to-TEXT casts differently. A narrowly
scoped equivalent-cast normalization preserves every literal/operator/bound; changed
policy literals or removed constraints still fail. Catalog inspection is independent
of owner-only information_schema projections.

A concurrent capture failure could delete an artifact published by another run.
Capture now encrypts privately and publishes exclusively with an atomic hard link;
a real concurrent test proves one valid retained artifact and one conflict.

A real expired-key test proved GPG can return zero plus VALIDSIG while reporting
key expiry. Verification now rejects explicit expired/revoked/invalid credential
status records. The unchanged adversarial test passes after that correction.

Remote Docker could transfer plaintext restored data to another daemon. It is now
rejected before decryption. CLI failure receipts and every lifecycle event share
the same canonical correlation UUID. Two source scan matches were individually
reviewed as static socket/database metadata and a deliberately invalid non-secret
test marker; no file exclusion or bulk baseline acceptance was added.

The [Ubuntu hosted runner inventory](https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md)
lists an older default PostgreSQL client than the fixture's server. The real CLI
test harness uses its own container's matching pg_dump binary, preserving actual
snapshot behavior without installing packages or mocking dump contents. Hosted
workflow execution itself remains unproven; CI now includes the DR selection.

## Defect proven and fixed during the P23 testing prompt

A real capture with a reviewed primary signing fingerprint plus an available signing
subkey produced CAPTURED_UNVERIFIED, but verification against that identical reviewed
fingerprint failed. GPG automatically chose a subkey. The unchanged reproducer failed
before the fix (evidence (`../../artifacts/p23-testing/signing-key-before-fix.txt`)).
The only production-code change in this testing step adds GPG's exact-key selector to
capture's local signing key. Verification retains its exact fingerprint requirement;
it does not accept every subkey associated with a primary. The same regression and
an explicit signing-subkey scenario now pass real capture/decryption/restore. Operators
with offline primaries supply the actual reviewed online signing-subkey fingerprint.
[GnuPG documents this exact-key behavior](https://www.gnupg.org/documentation/manuals/gnupg/Specify-a-User-ID.html).

Fault injection is restricted to owned dependency boundaries and failure timing;
cryptographic validation, restore SQL, source snapshots, schema/count comparisons,
and tenant repository behavior use real GPG/PostgreSQL. One new cleanup test initially
intercepted image inspection as a container start; its test harness was corrected to
capture only actual named sandbox creation. No production behavior or existing test
assertion was weakened to resolve that harness error.

## Failures and required proof

Problem: Production-representative recovery acceptance is unavailable.
File: [backup runbook](../runbooks/database-backup.md),
[restore runbook](../runbooks/database-restore.md), BUSINESS_CONSTANTS sections 9/17.
Root cause: Managed provider/base backup/WAL recovery, independent encrypted retention,
retained key custody, actual recurring exercise registration, representative size,
remote-effect reconciliation and full-service cutover have not been supplied or
exercised. An isolated logical restore cannot substitute for them.
Required fix: Select/provision the reviewed provider and private operational inventory;
configure approved explicit watchdogs/retention/freshness; schedule and perform the
first real exercise, including key recovery and post-restore mutation fencing.
Test that proves the fix: DR01 evidence from a new isolated managed PITR target with
verified timeline/recovery point, intact critical state, recoverable keys, reconciled
external effects, current policy/approval authority and measured full-service RPO/RTO
within the existing configured objectives. Failed drills must not reset next due date.

Problem: The full required security gate remains FAIL.
File: security output (`../../artifacts/p23-testing/security-gate-final.txt`),
.secrets.baseline, existing QA sources/evidence and [P22 validation](p22-validation.md).
Root cause: Historical/evidence workspace fingerprints remain unreviewed; the gate
stops before its integrated dependency audit. P22 also retains its exact-image
vulnerability blocker. Counts change with generated evidence and are not proof that
all candidates are actual secrets. P23 adds no dependency or base-image change.
Required fix: Individually review/redact/retain candidates under the existing policy,
resolve the supported image/package findings and preserve the strict gate. Do not
exclude files or ignore advisories to obtain PASS. Previous independent locked audit
passed; no new dependency advisory result is fabricated here.
Test that proves the fix: Unchanged full scanner gate has no unreviewed candidate,
completes the complete locked dependency audit with no advisory/skip, and exact
functionally retested release image passes the existing vulnerability gate.

Problem: Critical prerequisite and earlier real backend acceptance remain FAIL.
File: [P22 validation](p22-validation.md) and
[P00–P21 real validation](../qa/P00_P21_BACKEND_VALIDATION_REPORT.md).
Root cause: Existing approval-consumption persistence, cost admission/charging,
pre-write stock validation, dependency-outage mapping and failure telemetry defects
remain, along with missing hosted protected-environment acceptance. Recovery tooling
does not authorize unrelated repairs or conceal those financial safety findings.
Required fix: Repair each demonstrated defect in its bounded scope, repeat real
persisted/external-state scenarios and obtain protected staging/promotion/rollback
proof before treating incident recovery as production mutation-ready.
Test that proves the fix: Successful real zero-spend approval/publication/replay/
reconciliation, concurrency/cost/stock and dependency-error/telemetry evidence,
followed by same-digest protected deployment acceptance. A health probe or a restored
APPROVED row cannot sign that acceptance.

Documentation: [detailed learning chapter](../learning/P23-backup-restore-recovery.md),
[Redis loss](../runbooks/redis-loss.md) and [Meta outage](../runbooks/meta-outage.md).
