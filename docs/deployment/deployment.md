# Delivery contract: Docker host and protected GitHub environments

P22 owns packaging and release operations. Application/domain policies, existing
identity verification and PostgreSQL authority remain unchanged. The owner
approved this strategy on 2026-10-10: manually promote the exact staging-tested
image digest to production after protected-environment reviewer approval.
No workflow in this repository has been dispatched against a real target.

## Release flow

1. CI checks a clean checkout, locked dependencies, workflow syntax, formatting,
   lint, strict types, unit/API/contract regressions, real database/Redis
   integrations, deterministic AI evaluations, secrets and dependencies.
2. A credential-free image job builds once, runs real local delivery probes and
   scans that exact image with checksum-verified Grype. Scanner/tool/database
   failures are gate failures; findings are not ignored. All reported severity
   levels cause rejection. Build arguments contain commit/date metadata only.
3. Only a successful `push` CI run from `main` reaches the separate publishing
   job. It loads the scanned image archive, pushes it without rebuilding, creates
   a keyless GitHub provenance attestation and saves `candidate.json` with the
   image digest, source commit, CI run ID and single Alembic head.
4. Dispatch staging with that successful CI run ID. The protected Docker-host
   runner verifies actual environment protection, run origin/success, image
   provenance and exact source. It checks out that source, requires a reviewed
   migration/rollback compatibility file, migrates, verifies schema, deploys
   API/worker/one Beat, runs safe smoke, critical zero-spend sandbox checks and
   a configured observation window. Only then is a staging receipt attested.
5. Dispatch production with the successful staging run ID. A reviewer approves
   the protected production job. It verifies the signed staging receipt against
   the successful CI candidate and deploys the same digest. It runs safe reads
   and monitoring; it does not run financial sandbox actions against production.

`verify_release.py` rejects failed/cancelled/wrong-workflow/PR/non-main runs,
foreign image repositories, different source/digest/run IDs and missing or
invalid attestations. `deploy.py` uses argument arrays, private inputs, a host
lock, bounded commands and no shell-generated remote scripts. A failed migration
never starts rollout. A failed health/smoke/sandbox/monitor step rejects the
candidate and restores only a reviewed schema-compatible previous image.
A bootstrap failure stops the candidate if no previous image exists.

## Provisioning checklist

Configure GitHub `staging` and `production` environments before dispatch:
required reviewers, prevention of self-review, protection bypass disabled,
main-only deployment branches. The verifier queries these protections rather
than trusting a checkbox variable. Enable branch protection and require the CI
checks before merge. GitHub plan/visibility must support required environment
protection and artifact attestations; unsupported/unavailable features block
deployment rather than falling back to an unprotected workflow.

Use separate restricted self-hosted runner pools with the labels
`marketing-ai-staging` and `marketing-ai-production`. Permit only these trusted
main-branch deployment workflows. Never run PR CI on a deployment host. A runner
with Docker access can control its host; GitHub environment protection does not
isolate a self-hosted runner. Install current runner support for the pinned
Node-based actions, uv 0.11.26, Python 3.14, Docker/Compose and GitHub CLI with
attestation support. Restrict repository membership, runner groups and host
access accordingly.

Provision managed PostgreSQL/Redis and a TLS reverse proxy outside this Compose
contract. No shared database/cache is created, exposed or deleted by deployment.
Supply protected real integration/vault/provider composition. The Docker image
uses the normal application factory; P22 does not install a test vault/provider
in production or make missing features succeed.

Create runner-owned private runtime, smoke, compatibility and sandbox files;
mode 0600 for inputs, mode 0700 for state and the sandbox executable. Secret
manager delivery is preferred. Files may be provisioned on the host; no provider
secret belongs in YAML, build arguments, images, commits or artifacts. The smoke
fixture is a short-lived existing-platform signed identity with `ads.read`.
Do not reuse a platform admin or a metrics credential as the seller smoke token.

Set these environment variables in each GitHub environment (paths/identifiers,
not raw secrets):

| Variable | Meaning |
|---|---|
| `DEPLOY_PROJECT` | Unique Compose project, separate for staging/production |
| `DEPLOY_BIND_PORT` | Assigned loopback port used by the host TLS reverse proxy |
| `DEPLOY_RUNTIME_ENV_FILE` | Private host file containing centralized app/worker configuration |
| `DEPLOY_SMOKE_ENV_FILE` | Private file containing smoke origin, signed fixture token and probe deadline |
| `DEPLOY_STATE_DIR` | Existing runner-owned 0700 directory for lock/last successful receipt |
| `DEPLOY_COMPATIBILITY_FILE` | Private reviewed release compatibility JSON |
| `DEPLOY_SANDBOX_EXECUTABLE` | Private executable critical sandbox harness, used in staging only |

Supply all relevant `BUSINESS_CONSTANTS.md` sections 11–16 and typed `Settings`
values. P22 introduces no numeric production defaults. Choose host probe
cadence/retries/deadlines, rollout watchdog and monitor window/cadence explicitly.
Monitoring cadence must fit the window and avoid exhausting existing API quotas.
Keep the smoke identity valid throughout the observation window. The local dev
health timeout is an isolated demonstration setting.

## Critical sandbox executable

The executable contract is `runner --image <verified-digest> --base-url <staging-origin>`.
It must exit nonzero on any failed critical scenario and run only synthetic
seller data and controlled Meta/LLM integrations or an explicitly zero-spend
provider environment. At minimum exercise tenant denial, exact human approval,
paused publication/idempotency and timeout reconciliation with persisted/external
state assertions. Never return success merely because health succeeds. Standard output must be
exactly one JSON `SandboxReceipt`; diagnostic messages go to private stderr.
The image must equal the verified candidate and `zero_spend` must be `true`.
Its `checks` object must contain every field in
`operations/releases.py::SandboxChecks` with value `"PASS"`: cross-seller denial,
exact approval, paused publication, idempotent replay, unknown-outcome
reconciliation, stock/budget revalidation, revoked-connection denial, kill-switch
denial and invalid-AI-output denial. Missing, failed, extra or malformed fields
reject the release. The runner must assert actual persisted/external outcomes;
printing the receipt alone is not an implementation of these tests.

The repository's P00–P21 real-HTTP tooling/evidence can guide this integration,
but its earlier rejected run is not a successful advertising sandbox receipt.
Real host/provider composition and critical business findings remain release
prerequisites. This host executable is explicitly required rather than a stub
that grants success. Production relies on the verified staging receipt and runs
only read-only smoke/availability checks.

## Smoke and probes

Run `uv run --locked python scripts/smoke_test.py` with protected fixture settings.
It GETs `/health/live`, `/health/ready` and `/api/v1/campaign-proposals`. It validates
200, health/list shapes and canonical request UUIDs. It refuses redirects and
untrusted origins, keeps TLS verification enabled, sends the token only on the
fixed authenticated path and prints no response bodies or credentials.

The image has an API readiness healthcheck. Production Compose explicitly
configures API/worker/Beat probes; workers check their PID and bounded broker PING, Beat checks its PID.
Celery remote control remains disabled; these probes do not enable it. Beat liveness does not prove scheduled task execution;
use P21 task/schedule/backlog observations for that. Only one Beat is allowed.
Containers run as the non-root image user, filesystem read-only, /tmp ephemeral,
capabilities dropped and privilege escalation disabled. Worker stop grace uses
the configured hard task deadline; API grace uses the existing SSE lifetime.

## Local verification

```bash
uv sync --locked --all-groups
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest -q
uv run --locked pytest -q -m database tests/integration
uv run --locked --group security python scripts/security_check.py
docker build --target runtime --build-arg VCS_REF=uncommitted-local-check -t marketing-ai-p22:local .
uv run --locked python scripts/validate_delivery.py --image marketing-ai-p22:local --output /tmp/p22-delivery.json
```

The delivery validator owns a unique disposable PostgreSQL/Redis/API/worker/Beat
stack, applies actual migrations, verifies real authenticated smoke and rejects
an invalid identity. It cleans only its own resources. Its synthetic watchdogs
are not production configuration. Local checks cannot prove hosted approvals,
registry attestations or an unconfigured advertising sandbox.

## Dispatch (after all release prerequisites pass)

```bash
gh workflow run deploy-staging.yml --ref main -f ci_run_id=<successful-main-push-run>
gh workflow run deploy-production.yml --ref main -f staging_run_id=<successful-staging-run>
```

Do not dispatch until compatibility review, protected infrastructure, operational
values, sandbox and critical/high backend findings are resolved. No actual
release is authorized merely by implementing these files.

## Reference contracts

GitHub documents [environment protections](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)
and [artifact attestations](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations).
Verification flags follow the [official CLI contract](https://cli.github.com/manual/gh_attestation_verify).
Image build metadata follows [Docker guidance](https://docs.docker.com/build/ci/github-actions/attestations/);
scanner behavior follows [Grype CLI documentation](https://oss.anchore.com/docs/reference/grype/cli/).
