Implementation: FAIL
Unit Tests: PASS
Integration Tests: FAIL
Security: FAIL
Architecture: PASS
Regression: PASS
Overall: FAIL

# P22 delivery testing and validation

Review date: 2026-10-10. Target selected by the owner: Docker host, GitHub
protected environments and manual promotion of a staging-tested image digest
after reviewer approval. These approved choices are implemented. Overall FAIL
means the complete P22 release gate cannot be approved, not that local passing
checks were discarded. Do not claim P23 readiness from this checkpoint.

## Implemented behavior

- Locked quality, unit/API/contract, integration, AI regression, dependency and
  secret checks precede image build/publication. Workflow syntax is checked.
- PR image checks have read permissions only. A separate successful main-only job
  publishes the already built/scanned image and signs its provenance.
- Deployment verifies the actual protected environment, trusted main run,
  repository/source/digest identity and image provenance. Production additionally
  requires the matching signed successful staging receipt.
- Private host inputs, a host lock and serialized environment workflows guard
  candidate-specific schema/rollback review. Migration/head failure never reaches
  rollout; later acceptance failures reject promotion and restore only a reviewed
  compatible image. No automatic database downgrade is performed.
- Staging requires health, safe authenticated GET smoke, a typed zero-spend receipt
  for all critical scenarios and bounded observation. Production reuses staged
  business acceptance and performs its own safe smoke/observation.
- The pinned image runs non-root with metadata and a readiness probe. Production
  Compose is read-only, drops capabilities and supplies distinct API/worker/Beat
  probes. Celery remote control remains disabled.

## Measured local evidence

Final exact-image evidence is in delivery-final.json (`../../artifacts/p22/delivery-final.json`).
It uses actual packaged API/worker/Beat, disposable PostgreSQL/Redis and real
migrations, verifies signed read-only identity admission and invalid-identity
rejection, checks probes/non-root metadata and removes only its own stack.
A controlled telemetry fixture is not a live business-provider integration.

The final source-tool, regression and suite counts are recorded in the adjacent
P22 artifacts and in the measured-check table below. Hosted approval/provenance,
real staging sandbox and production rollback acceptance have not been executed.

The complete final locked dependency audit checked 116 packages: zero known
advisories and zero skipped checks. Mako was upgraded from 1.4.1 to 1.4.3 after
Grype identified GHSA-5639-2j2p-m4mx; the [upstream changelog](https://docs.makotemplates.org/en/latest/changelog.html)
documents the repaired traversal handling. Dependency audit evidence:
dependency-audit.json (`../../artifacts/p22/dependency-audit.json`).

The final pinned Python 3.14.8 slim-trixie application image scan found 161
matches: 55 high, 50 medium, 10 low and 46 negligible. No critical finding remains
in that image, but the strict scan returns nonzero. These are vulnerability
matches, not necessarily 161 unique CVEs. Evidence:
container-scan-final.json (`../../artifacts/p22/container-scan-final.json`).
The earlier old-base scan and intermediate results remain preserved; no advisory
suppression, unsupported Python upgrade or weakened threshold was introduced.

The unsafe-origin negative test contains a public synthetic Basic Auth literal.
Its single exact fingerprint was individually reviewed as non-secret and added
to the existing baseline. No whole-file exemption or automatic acceptance was
added. Other workspace scan findings remain unaccepted; candidate detection is
not proof that each candidate is a real secret. Full gate evidence:
security-check.txt (`../../artifacts/p22/security-check.txt`).

## Measured-check results

| Check | Result | Evidence |
|---|---|---|
| Ruff / formatting | PASS; 387 Python files formatted | `artifacts/p22/ruff.txt`, `format.txt` |
| Strict mypy | PASS; 283 source/test files | `artifacts/p22/mypy.txt` |
| Final default regression | PASS; 963 passed, 101 explicitly deselected | `artifacts/p22/regression-final.txt` |
| Focused P22 release/HTTP/configuration cases | PASS; 41 passed, included in the default total | `artifacts/p22/release-gates.txt` |
| Real PostgreSQL selection | PASS; 88 passed | `artifacts/p22/database-final.txt` |
| Real Docker/Redis selection | PASS; 13 passed | `artifacts/p22/container-final.txt` |
| Exact final image migration/API/worker/Beat/smoke | PASS, including invalid identity and owned cleanup | `artifacts/p22/delivery-final.json` |
| Actionlint | PASS on all workflows | `artifacts/p22/workflows.exit.txt` |
| Complete locked Python dependency audit | PASS; 116 packages, zero advisories/skips | `artifacts/p22/dependency-audit.json` |
| Exact image vulnerability scan | FAIL; 161 matches, scanner exit 2 | `artifacts/p22/container-scan-final.json` |
| Full workspace secret/dependency gate | FAIL; last recorded scan 6305 candidates, 6287 unreviewed | `artifacts/p22/security-check.txt` |
| Hosted staging, signed promotion and target recovery | BLOCKED; not executed | Required target/acceptance inputs below |

There are 1064 distinct passing cases across the default/database/container
selections. The 41 focused cases overlap that total; they are not additional
cases. Real image probes are separate operational assertions. Actual revision
files also passed read-only preflight with a synthetic existing-head review and
an exact-hash fresh-bootstrap review of all 11 revisions; that is not a real
compatibility approval. Local image labels explicitly identify uncommitted
validation, not a fabricated verified CI release.

## Failures and required proof

Problem: Complete staging and production acceptance cannot be demonstrated.
File: `.github/workflows/deploy-staging.yml`, `.github/workflows/deploy-production.yml`,
`docs/deployment/deployment.md`, `BUSINESS_CONSTANTS.md` section 16.
Root cause: Protected GitHub environments/runners, registry attestations, host
TLS, protected runtime/smoke/compatibility files, approved operational values and
a real zero-spend critical sandbox executor have not been provisioned or supplied.
No hosted release was authorized or dispatched during this implementation.
Required fix: Provision the documented target and explicit centralized settings;
resolve critical business defects; run reviewed main CI, protected staging and
same-digest production promotion with compatible recovery evidence.
Test that proves the fix: Successful signed staging receipt for every required
critical scenario; verified production same-digest promotion; failed migration
and smoke rejection plus verified compatible rollback on the target.

Problem: Required container security gate fails.
File: `Dockerfile`, `artifacts/p22/container-scan-final.json`.
Root cause: The current pinned Python/Debian image still contains scanner-reported
OS/Python vulnerabilities, including high findings without fixes in that release.
Required fix: Adopt a supported patched image/package set when available and
review applicability with security ownership. Do not silently ignore advisories,
change the Python compatibility contract or lower the gate to obtain a pass.
Test that proves the fix: Scan the exact rebuilt and functionally retested
candidate successfully using the required scanner, before registry publication.

Problem: The full workspace secret scan rejects unreviewed candidates.
File: `scripts/security_check.py`, `.secrets.baseline`, QA sources/evidence under
`scripts/backend_validation/` and `artifacts/`.
Root cause: Generated provider/image/source hashes and synthetic QA credentials
introduce new fingerprints outside the existing reviewed baseline. The scan
stops before its integrated dependency step; the independent complete dependency
audit above passed. New candidates have not been automatically accepted.
Required fix: Review candidates individually, redact any actual sensitive evidence
and make deliberate retention/baseline decisions under the existing policy.
Test that proves the fix: The unchanged full security gate reports no unreviewed
candidate and completes the locked dependency audit with no advisory or skip.

Problem: Earlier critical backend acceptance findings remain unresolved.
File: [P00–P21 validation report](../qa/P00_P21_BACKEND_VALIDATION_REPORT.md)
and the business source files identified there.
Root cause: Real backend validation observed approval-consumption persistence
failure, AI cost admission/charging defects, pre-write stock eligibility failure,
incorrect database-outage mapping and missing failure telemetry. Delivery tooling
does not repair those business behaviors.
Required fix: Repair each demonstrated defect in its own bounded change and
repeat real persisted/external-state scenarios before accepting the sandbox.
Test that proves the fix: Successful zero-spend real-HTTP approval/publication,
replay/reconciliation, stock and concurrent-cost tests, plus expected dependency
failure responses and telemetry. Earlier rejected evidence cannot sign a receipt.

## Testing applicability and architecture review

Pure coordinator/compatibility cases use protocol doubles to observe ordering;
real PostgreSQL migrations/repositories and Redis/container behavior have separate
integration selections. HTTP smoke cases use an actual local server and reject
redirects, authentication/permission/rate/upstream failures, malformed responses
and unsafe origins. Configuration tests reject zero watchdogs and missing smoke
inputs; synthetic positive values are test inputs, not approved production defaults.

P22 adds no seller mutation API, domain budget/page/instruction rule or SQL table.
Those existing boundaries remain covered by the regression suites and required
sandbox. Cross-seller/admin behavior is unchanged and is not inferred from a
successful health probe. Staging requires explicit tenant/control scenarios.
Deployment concurrency is guarded by actual host flock and noncanceling per-
environment workflow serialization; multi-host coordination and hosted concurrent
release attempts remain operational acceptance items, not locally proven claims.

Operational CLIs record safe UUID-correlated outcomes and duration; Docker command
events have bounded operation names and withhold child output. Existing P21
application telemetry remains in place. CLI measurements do not claim a deployed
Prometheus release dashboard or resolution of the earlier failure-metric defect.
No production credentials, additional product feature, destructive migration,
manual live Meta write or provider secret in workflow YAML was introduced.

## Defects found and corrected during P22

The documentation reference checker initially conflated per-release image/path
inputs with business constants. P22 now validates those inputs through
`HostInputs`; the checker independently verifies the binding release-metadata
table against that schema while retaining all numeric-constant checks. Malformed
images, targets, project identifiers and ports are rejected before migration.
CI token variables are removed from deployment subprocess environments.

Bootstrap failure now reports that the candidate was stopped rather than
claiming an image rollback. Receipt publication happens before replacing the
last accepted host-state record; a real filesystem failure test proves that a
failed receipt write preserves the previous record.

The initial regression run exposed globally shared assistant-retention task
registration and a missing P21 validation-document link. The smallest task fix
uses `shared=False`; the restored P21 report records its own acceptance blockers.

The first worker health probe incorrectly depended on disabled Celery remote
control. It now checks the expected worker PID and bounded actual Redis PING.
Beat checks its PID. Task consumption/scheduling remains a monitoring obligation.

The disposable test initially included a health-disabled telemetry simulator in
Compose's health wait and passed JSON-encoded environment collections as Python
constructor values. Both fixture defects were corrected; production service
health and actual authenticated smoke were then verified successfully.

Documentation: [detailed learning chapter](../learning/P22-production-delivery.md),
[deployment](../deployment/deployment.md), [migrations](../deployment/migrations.md)
and [rollback](../deployment/rollback.md). No hosted acceptance is claimed.
