# P22 — Docker-host delivery, verified promotion, migrations and rollback

## 1. What We Built

P22 turns the backend into a candidate release and adds commands for deploying it
on a Docker host. The owner chose GitHub protected environments and manual
promotion of a staging-tested image digest after reviewer approval. The code now
implements that policy, including provenance checks, exact migration review,
read-only smoke, API/worker/Beat probes and compatible image rollback.

**Implementation is not release acceptance.** Local delivery checks and hosted
promotion prove different things. The [P22 validation report](../architecture/p22-validation.md)
records the measured results and blockers. Known image vulnerabilities, pending
host configuration and unresolved critical business findings prevent an Overall
PASS. No staging or production deployment was performed in this phase.

## 2. Objectives of This Phase

| Objective | Mechanism | Evidence to require |
|---|---|---|
| Reproduce the dependency set | UV lock and pinned build inputs | Locked installation succeeds |
| Reject unsuitable source | Lint, types, regressions, AI and security jobs | Every required job succeeds |
| Identify exact deployed bytes | GHCR image digest and signed provenance | Verified source/run/digest identity |
| Protect production | Manual dispatch, protected environment and staging receipt | Reviewer approval plus matching receipt |
| Keep schema compatible | Expand-only review with exact migration hashes | Old image supports post-migration head |
| Stop bad rollout | Health, smoke, sandbox and bounded observation | Failure rejects promotion and invokes recovery |
| Explain recovery | Migration and rollback runbooks | Operator can distinguish code rollback from data restore |

## 3. Files Created

| File | Responsibility | Caller or verification |
|---|---|---|
| `.github/workflows/ci.yml` | Trusted candidate checks, scan, publication and provenance | GitHub; actionlint |
| `.github/workflows/deploy-staging.yml` | Protected staging orchestration and signed acceptance receipt | Manual GitHub dispatch |
| `.github/workflows/deploy-production.yml` | Promote exactly the staging-tested digest | Manual GitHub dispatch and reviewer |
| `.github/actionlint.yaml` | Approved custom runner labels | Workflow validator |
| `docker-compose.production.yml` | API, worker and one Beat on the target host | `scripts/deploy.py` |
| `scripts/smoke_test.py` | Safe CLI for the packaged read-only smoke contract | Operator; HTTP integration checks |
| `scripts/verify_release.py` | Verify run, protected environment, image and staging provenance | Deployment workflows |
| `scripts/deploy.py` | Private host inputs, lock, Docker calls and success records | Deployment workflows |
| `scripts/validate_delivery.py` | Disposable real-image delivery checks | CI image job and local validation |
| `src/marketing_ai/operations/smoke.py` | Validated origin, token admission and fixed GET checks | CLI and deployment coordinator |
| `src/marketing_ai/operations/healthcheck.py` | Container-local API/worker/Beat probes | Docker healthcheck |
| `src/marketing_ai/operations/releases.py` | Strict release, sandbox and compatibility schemas | Verification/deployment gates |
| `src/marketing_ai/operations/deploy.py` | Ordered migration, rollout, acceptance and rollback | DockerHost adapter; integration tests |
| `tests/integration/deployment/` | Real HTTP rejection cases and release ordering | Pytest |
| `docs/deployment/` | Deployment, migration and rollback procedures | Release reviewer/operator |

These operational modules do not authorize sellers or publish advertisements.
They call existing application routes and migration tooling through narrow
interfaces. PostgreSQL remains the source of truth for business state.

## 4. Files Modified

`Dockerfile` pins the builder and runtime to a current Python 3.14 slim image,
adds source/date OCI labels and an API readiness probe. Runtime contains the
installed package and migrations, runs as `app:app`, and excludes build tools.
The production Compose contract adds a read-only filesystem, temporary writable
paths, dropped capabilities and no privilege escalation.

`core/config.py`, `.env.example` and `BUSINESS_CONSTANTS.md` centralize the new
smoke, probe, verification and monitoring settings. Production timing values have
no invented defaults. The development Compose overlay explicitly selects an
isolated demonstration probe timeout. The base Compose file disables the API
probe for development Celery processes, which do not serve HTTP.

`pyproject.toml` documents delivery entry points without adding dependencies.
`uv.lock` updates the existing transitive Mako dependency to address the advisory
found during image scanning; the [upstream changelog](https://docs.makotemplates.org/en/latest/changelog.html) describes the fix.
README and learning navigation explain the new policy. A small prerequisite fix
sets `shared=False` on the assistant-retention Celery task: constructing another
Celery app must not attach a task bound to a previous app's settings. The full
regression suite exposed that defect; P22 does not rewrite advertising logic.

## 5. Architecture Explanation

```mermaid
flowchart TD
    Source[Main branch source] --> Checks[Locked quality, regression and security checks]
    Checks --> Build[Build once and scan exact image]
    Build --> Registry[Publish digest and attest provenance]
    Registry --> Stage[Reviewer-approved staging environment]
    Stage --> Migration[Reviewed compatible migration]
    Migration --> Services[API, worker and one Beat]
    Services --> Acceptance[Read-only smoke, critical sandbox and monitoring]
    Acceptance --> Receipt[Signed staging receipt]
    Receipt --> Prod[Manual production promotion and reviewer approval]
    Prod --> Verify[Same digest, smoke and observation]
    Verify --> Good[Record accepted release]
    Verify --> Bad[Restore reviewed compatible image]
```

The operations coordinator depends on a `DeploymentHost` protocol. DockerHost
implements commands; smoke owns the safe HTTP contract; release schemas own
identity and review validation. Business HTTP requests continue through the
existing route/application/domain/repository boundaries.

## 6. Request / Data Flow

1. CI checks source, builds once, validates the image locally and scans it.
2. Only a successful trusted main push publishes that same image and provenance.
3. Candidate metadata binds repository digest, source SHA, CI run and schema head.
4. Staging verifies that metadata and the actual protected environment, then
   checks out the verified source version on its restricted host runner.
5. A private compatibility review must match the candidate and current database.
   Migration runs before changing running services. Its resulting head is checked.
6. Healthy API/worker/Beat, safe smoke, the critical sandbox receipt and observation
   must all succeed before staging writes and signs its acceptance receipt.
7. Production verifies the successful staging workflow and signed receipt,
   re-verifies the underlying CI candidate and image, and promotes the same digest.
8. Production repeats its own migration review, health, read-only smoke and
   observation. Financial sandbox actions run in staging only.

## 7. Theory You Need to Understand

A **tag** is a mutable name. A **digest** identifies registry image content. A
successful staging test of one digest says nothing about a different production
digest, even if both have the same tag. P22 carries the digest through every gate.

**Provenance** binds an artifact to its build workflow and source. Keyless GitHub
attestations use the workflow identity; the deployment verifier checks the trusted
repository, workflow, main ref and source commit. Image builder attestations must
come from GitHub-hosted runners. A valid signature does not prove the application
is correct: tests, security scan and sandbox acceptance are separate requirements.

**Protected environments** gate deployment jobs with reviewers. The code checks
required reviewers, prevention of self-review and disabled bypass. Persistent
self-hosted runners still need isolation; environment approval does not remove
code already executed by an untrusted job. Do not run PR jobs on deployment hosts.

**Expand/migrate/contract** means first add a compatible schema, move data and
read/write behavior, and remove obsolete schema only after the old application
rollback window closes. This automated path accepts the reviewed expansion phase.
Application rollback changes containers; database rollback may destroy facts and
is never an automatic P22 response.

**Readiness** means a bounded probe succeeded now. Worker PID plus Redis
connectivity cannot prove a task will finish. Beat PID cannot prove scheduling
progress. P21 queue, task, dependency and business monitoring remains necessary.

## 8. Practical Implementation Explanation

The image is built in a separate job without registry write credentials. PRs can
exercise checks but cannot publish or deploy. A later main-only job loads the
already scanned image archive and pushes it without rebuilding. Scan failures
and scanner errors stop publication; scan JSON is retained for review.

`verify_release.py` rejects successful runs from the wrong event, branch or
workflow. Production requires both a successful staging run and its signed,
matching acceptance receipt. User-entered run IDs do not become shell commands.
No release script accepts an arbitrary mutable tag as a candidate.

`deploy.py` requires runner-owned private configuration files and state directory,
uses argument arrays for subprocesses and holds a nonblocking local deployment
lock. GitHub also serializes each environment and does not cancel an in-progress
rollout. These protect one configured host/environment; they are not a distributed
lock for multiple independent hosts.

Pending migration files are parsed as Python AST without execution, checked
against reviewed SHA-256 bytes and rejected for obvious destructive upgrade
operations. Dynamic SQL/helper calls still need human review. The reviewer must
establish compatibility; the AST check cannot prove it automatically.

## 9. Important Classes, Functions, Interfaces, and Schemas

| Symbol | Meaning |
|---|---|
| `HostInputs` | Typed per-release host variables; separate from centralized runtime limits |
| `Release` | Immutable GHCR digest, source commit, Alembic head and CI run |
| `CompatibilityReview` | Candidate-specific approved schema/rollback window and exact pending-file hashes |
| `SandboxChecks` | Required critical business scenario names, each with literal PASS |
| `SandboxReceipt` | Candidate image plus zero-spend assertion and all required results |
| `validate_release` | Reject wrong repository, review, schema chain, hashes or rollback compatibility |
| `DeploymentHost` | Migration, rollout, sandbox, record and bootstrap-stop interface |
| `deploy_release` | Failure ordering and post-rollout recovery |
| `run_smoke` | Three fixed GET checks with no redirects, valid JSON and canonical request IDs |
| `DockerHost.call` | Bounded subprocess with safe lifecycle/outcome/duration evidence |
| `trusted_run` | Require the expected successful main-branch GitHub workflow |

Sandbox receipts require tenant denial, exact approval, paused publication,
idempotent replay, unknown-outcome reconciliation, stock/budget revalidation,
revoked-connection denial, kill-switch denial and invalid-AI-output denial.
The trusted private executor must assert actual persisted and external state.
Missing fields, FAIL, a different digest or a nonzero exit cannot promote a release.

## 10. Database Changes

P22 adds no application tables or revisions. The current application head is
`0011_audit_notifications`. The release records the head discovered from the
packaged migrations rather than relying on a copied deployment constant.

Fresh bootstrap is explicit and separately reviewed. Existing deployments require
an approved current head and the actual previous image digest. Every pending
revision must belong to a linear chain and match its reviewed bytes. See
[the migration procedure](../deployment/migrations.md) for review format and
partial-failure handling.

## 11. API Changes

No new seller-facing route is introduced. Smoke reuses:

| GET route | Required outcome | Credential |
|---|---|---|
| `/health/live` | HTTP 200 and `status=alive` | None |
| `/health/ready` | HTTP 200 and `status=ready` | None |
| `/api/v1/campaign-proposals` | HTTP 200 and a JSON list | Least-privilege seller bearer identity |

An empty proposal list is a valid read result. It proves authentication and a
seller-scoped database read succeeded, not that approval/publication works. Smoke
must reject 401, 403, 429, server errors, malformed bodies and redirects.

## 12. Security Considerations

- No production credentials are stored in YAML, build arguments or image layers.
  Runtime injection uses private host files; GitHub registry authentication uses
  its short-lived job token with separate read/write permissions by job.
- Actions and external validator/scanner binaries are pinned; binary archives are
  verified against release checksums before execution.
- Shared staging/production integrations retain existing HTTPS, protected
  PostgreSQL and Redis TLS/ACL configuration requirements.
- Smoke allows HTTPS or literal loopback HTTP for local checks. It refuses unsafe
  origins and redirects and disables ambient HTTP proxy configuration. The bearer
  identity goes only to the fixed authenticated read path.
- CLI errors withhold child stderr, responses, credentials and tracebacks. Structured
  command evidence contains finite operation/outcome values, duration and UUIDs.
- The secret scanner rejects new candidates pending individual review; synthetic
  examples and public hashes are not automatically accepted or whole-file exempted.

## 13. Error Handling

| Failure | Result | Recovery |
|---|---|---|
| Missing settings or private input | Reject before rollout | Supply approved central configuration |
| Wrong provenance/run/receipt | Reject before migration | Use a successful trusted candidate |
| Incompatible schema or changed hash | Reject before migration | Obtain a matching compatibility review |
| Migration fails | Do not replace existing services | Inspect current head and use forward repair |
| Rollout/smoke/sandbox/monitor fails | Fail workflow; restore reviewed image | Check recovery smoke and incident evidence |
| Bootstrap acceptance fails | Stop candidate services | Diagnose before another reviewed bootstrap |
| Rollback also fails | Fail with operator recovery required | Inspect actual host/schema state |
| Timed-out Docker command | Failure, with potentially continuing daemon work | Inspect actual resources before rerunning |

No application HTTP error contract is replaced. Operational CLIs return nonzero
and safe machine-readable lifecycle output. They do not manufacture a request
response or report successful promotion after a failed gate.

## 14. Testing Strategy

Local checks combine strict source tools, existing regression suites, real
PostgreSQL tests, existing container tests and a fresh exact-image stack. The
P22 HTTP integration cases use a real local server to test admission/rejection.
Orchestration fault cases prove migration failure cannot reach rollout and later
failures cannot record success.

The disposable image tool starts actual PostgreSQL, Redis, the packaged API,
worker and Beat; migrates a fresh database; verifies a signed authenticated read
and invalid-identity rejection; checks all probes and non-root metadata; and
removes only its own unique stack. Its local synthetic settings and controlled
telemetry fixture are harness inputs, not production policy.

These checks do not substitute for the advertising sandbox or hosted approval,
registry provenance, target TLS and recovery drills. The validation report keeps
all those boundaries explicit and preserves failed scan evidence.

## 15. Commands Used

From the repository root, always run tools in the locked project environment:

```bash
uv sync --locked --all-groups
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest -q
uv run --locked pytest -q -m database tests/integration
uv run --locked pytest -q tests/integration/deployment
uv run --locked pytest -q -m container tests/integration/test_container.py
uv run --locked --group security python scripts/security_check.py
```

Database/container selections start disposable resources. Security scanning
requires network access to advisory data; unavailable scanning fails the gate.
A plain host `pytest` or `mypy` can use the wrong environment.

## 16. How to Test It Manually

Start with the existing local Docker contract, which uses an isolated local
PostgreSQL demonstration configuration. These commands assume all required
application configuration has been supplied, including the explicitly selected
local `MAX_REQUEST_BODY_BYTES`; the blank `.env.example` is not a working
runtime configuration. No production value for that pending limit is invented here:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app up -d --build --wait postgres redis app
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app exec app alembic upgrade head
curl -i http://127.0.0.1:8000/health/live
curl -i http://127.0.0.1:8000/health/ready
```

For manual authenticated requests, follow the [existing identity walkthrough](MANUAL_WALKTHROUGH.md).
A local development JWT is not a staging credential. Use a real staging seller
identity with read permission for hosted smoke. Do not paste tokens into logs.

To inspect an exact local candidate with actual services:

```bash
docker build --build-arg VCS_REF=local-validation -t marketing-ai:p22-local .
uv run --locked python scripts/validate_delivery.py --image marketing-ai:p22-local --output /tmp/p22-delivery-probes.json
```

Read the output JSON: all real-service and authenticated-read stages must pass,
including owned-resource cleanup. Then use the verified scanner described in
[deployment setup](../deployment/deployment.md). An image scan with a nonzero
exit is a failed security gate even if the image starts successfully.

For production promotion, provision the documented restricted host runners,
protected environments, private configuration/review/executor files and approved
operational values first. Push reviewed main source through CI; manually dispatch
staging with its successful CI run ID; approve staging; inspect its sandbox and
signed receipt; manually dispatch production with that successful staging run ID
and obtain the production review. Do not substitute a tag or rebuild at promotion.
See the deployment guide for exact dispatch and host commands.

## 17. Design Decisions

The target is a Docker host because that is the approved platform. Managed or
externally provisioned PostgreSQL/Redis are deployment dependencies, not new
production database containers with development trust authentication.

GitHub protected environments provide approval and separate target identities.
Image promotion uses a digest to preserve the tested artifact. Candidate schemas
and review schemas fail closed rather than accepting extra ambiguous fields.

Rollbacks restore application images while keeping expanded database state.
Destructive migration and data restore need their own reviewed maintenance plans.
Timing and watchdog settings remain centralized and explicitly configured;
synthetic test deadlines do not silently become production defaults.

## 18. What I Should Learn From This Phase

Trace an accepted image from source SHA to CI run, registry digest, signed
provenance, staging receipt and production rollout. Explain which evidence
establishes integrity, behavior, approval and recoverability.

Be able to identify the last operation before each failure boundary. A migration
error must leave existing services running; a later acceptance failure invokes
compatible recovery. Explain why reversing a migration can be more destructive
than restoring an application image.

Distinguish a healthy process, a successful read and a successful business
workflow. Their evidence is useful at different boundaries and cannot be merged
into an unsupported claim that everything works perfectly.

## 19. Interview Questions From This Phase

**Why promote by digest?** The same registry content tested in staging is deployed
in production; mutable names do not establish that equality.

**Why separate image building from publication credentials?** Untrusted PR source
must not receive the registry write identity. Main publication loads the scanned
artifact instead of rebuilding a different candidate.

**What if migration succeeds but smoke fails?** Restore only a reviewed image that
supports the expanded schema. Keep durable state and fail the release job.

**Does AST inspection make migrations safe?** It detects structural problems and
obvious destructive calls. Exact human-reviewed bytes and old-version compatibility
are still essential, especially for dynamic SQL and backfills.

**Why does production skip the critical financial sandbox?** It requires the signed
staging-tested receipt for the same digest and repeats safe read-only checks on
the actual production target. Critical mutation scenarios belong to zero-spend staging.

**What does a worker probe prove?** The expected process is alive and the broker
responds within a bounded deadline. Successful task execution needs separate evidence.

## 20. Common Mistakes

- Using `compose.yaml` when this repository uses `docker-compose.yml`.
- Copying Markdown link syntax into a shell URL, or running tools outside UV.
- Treating development trust authentication or synthetic identities as production setup.
- Approving a mutable tag and rebuilding before production.
- Retrying a failed migration without inspecting the actual head and partial state.
- Claiming health or an empty GET response proves publication or reconciliation.
- Printing raw subprocess stderr that contains credentials or provider payloads.
- Updating the secret baseline automatically to make the gate green.
- Running several Beat processes or using the HTTP probe on a Celery service.
- Claiming hosted deployment acceptance from a local simulated approval.

## 21. Debugging Guide

| Symptom | First evidence | Next action |
|---|---|---|
| Required Compose variable missing | Named variable and central configuration | Supply an approved deployment value |
| Workflow never publishes | Failed check or scanner job | Resolve the failure; do not bypass it |
| Environment verification rejected | Protection configuration and run identity | Configure reviewers, self-review prevention and no bypass |
| Migration rejected before rollout | Review commit/head/hash/rollback window | Obtain the correct reviewed record |
| API unhealthy | Safe readiness response and P21 dependency evidence | Check PostgreSQL/Redis using protected tools |
| Worker unhealthy | PID file and bounded Redis connectivity | Check process startup and broker configuration |
| Beat healthy but work absent | P21 queue/task observations | Check registered schedule and worker routing |
| Sandbox receipt rejected | Required case fields and candidate identity | Inspect private scenario evidence; reject fabricated success |
| Rollback failed | Actual image and database head | Follow the operator recovery runbook |

Use the [rollback runbook](../deployment/rollback.md). Raw configuration output,
Docker inspect environment data and tokens must remain private.

## 22. Connection to Previous Phases

P01 supplies packaging and tool conventions. P02 owns settings and safe logging.
P03 owns Alembic and transactions. P04/P20 protect the authenticated smoke path
and Redis admission. P07/P08 supply real provider composition requirements.
P11–P14 supply critical approval, publication, reconciliation and campaign state
semantics that the sandbox must exercise. P15 supplies worker/Beat behavior.
P21 supplies application telemetry and incident monitoring.

The earlier [backend validation findings](../qa/P00_P21_BACKEND_VALIDATION_REPORT.md) remain authoritative
release blockers until repaired and retested. Delivery tooling cannot compensate
for incorrect approval persistence, uncertain publication or budget admission.

## 23. Preparation for the Next Phase

P23 owns backups, WAL/PITR, restore evidence and the approved RTO/RPO objectives.
P22 does not create a managed backup service or claim disaster recovery success.
Image rollback alone cannot recover lost PostgreSQL data or reverse Meta objects.

Before launching, resolve existing functional/security findings, approve all
operational values, provision real integrations and complete hosted staging,
production promotion and rollback evidence. The migration review must cover the
actual release window, not a sample copied from documentation.

## 24. Final Phase Summary

P22 provides the Docker-host delivery implementation and detailed recovery
contract for the owner's approved promotion policy. Local checks have concrete
evidence; hosted acceptance and security readiness remain separately blocked.
Use the validation report to judge readiness and the deployment/migration/rollback
guides to perform a reviewed release once those blockers are resolved.
