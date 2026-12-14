# Learning: Docker startup and real integration readiness

Read this after the P01, P03, P15 and P22 chapters. Practical commands are in [docker-development.md](../docker-development.md); the full owner checklist is [manual-integrations.md](../manual-integrations.md).

## Why a healthy container is only one part of readiness

A container can execute Python correctly while business capabilities remain unavailable. The normal FastAPI composition root constructs database sessions, identity verification, Redis admission and telemetry. AI generation also needs a provider and authoritative commerce loader. Meta connection/publication additionally needs a protected vault and gateway. Those are currently application-state composition ports. Docker provides process/network/configuration boundaries; it does not invent account authorization or implement absent adapters.

The local checker covers actual requests and a broker-consumed task. Real Meta/LLM/commerce integration acceptance requires their own evidence after credentials and wiring exist. This distinction explains why `/health/ready` can pass while a provider-dependent endpoint returns the canonical dependency-unavailable error.

## The startup dependency graph

```mermaid
flowchart LR
    Launcher[dev-up.sh] --> Bootstrap[Docker configuration helper]
    Bootstrap --> Config[Protected local configuration]
    Config --> PG[PostgreSQL healthy]
    Config --> Redis[Redis healthy]
    PG --> Migration[Alembic completes successfully]
    Migration --> App[FastAPI]
    Migration --> Worker[Celery worker]
    Migration --> Beat[Celery Beat]
    Redis --> App
    Redis --> Worker
    Redis --> Beat
```

Compose container order alone does not prove readiness. `service_healthy` waits for dependency probes; `service_completed_successfully` requires migration exit code 0. Migration failure prevents initial app/worker/Beat startup. An already running stack is not an automatic schema rollback mechanism: plan migrations and rollout order deliberately for production. Application startup still does not run DDL itself.

## Configuration has three responsibilities

**Business policy:** `BUSINESS_CONSTANTS.md` and the approved `.env.example` values govern MAD budgets, eligibility, approval, timeouts, AI cost and recovery objectives. The local helper does not weaken these policies.

**Local operations:** `scripts/docker/local-defaults.env` selects explicit demonstration pool sizes, worker concurrency, health deadlines, request size, local identity origins and port/project defaults. The helper fills missing/empty values and preserves existing nonempty inputs. Production refuses to rely on this helper: it rejects staging/production input.

**Protected deployment state:** `.env` and generated `.docker-local/` files retain local credentials. Cryptographic random secrets are generated once, not on every boot. Losing them while retaining a database volume creates a credential mismatch; deleting the database is not a recovery strategy. The helper parses dotenv rather than sourcing it as shell code, validates before writing and commits protected files atomically. It holds a filesystem lock while generating state.

Docker's raw service env-file parsing is intentional: a password containing `$` must stay a password, not be expanded as a variable. Redis URL construction must preserve the password even though the username is empty; explicitly URL-encode it. PostgreSQL URLs likewise encode passwords. This was exercised with special-character fixture inputs.

## Networks, ports and least privilege

`postgres` and `redis` are service-discovery names, not host commands. Sibling services connect through the internal data network. Only the API's loopback port is published by the default stack. A separate outbound network gives API/worker access to explicitly configured real integrations without publishing the database/broker.

The backend package remains root-owned in the image; runtime processes run as `app`, read-only, without capabilities or privilege escalation. Temporary files use `/tmp`. Beat writes its scheduler state to one named writable volume with the correct owner. The tools image contains development/test dependencies separately. Its dedicated `Dockerfile.dev.dockerignore` admits source test/documentation inputs; the production context keeps the narrower `.dockerignore` allowlist. The bootstrap Compose file works before protected runtime files exist and uses the supported Compose builder even when the host has no buildx plugin. No Docker socket is exposed to containers, and no secret file is copied into the runtime image.

The optional frontend gets only its public API origin. A browser resolves `127.0.0.1` on your workstation; it cannot resolve Compose's `app` hostname. CORS permits explicitly configured browser origins but does not authenticate users. The host platform's session bridge remains necessary.

## What the worker smoke receipt proves

The checker publishes a JSON diagnostic message through the actual Redis broker. The local worker imports its diagnostic module, receives the task in its normal prefork pool and records a nonce-keyed ephemeral receipt. The checker waits for that receipt and removes it. It does not call a task function directly, run eager mode, rely on a process PID, enable remote control or set a result backend.

Registration must bind to the actual worker application. Importing a lazy `app` accessor can create another Celery instance and attach a task to the wrong registry; the module uses Celery's current application during the worker's include phase. This operational diagnostic is mounted only in the isolated local stack and is absent from production runtime images.

Core Beat schedules remain the repository's configured performance synchronization and assistant retention schedules. Their registration is checked, but the configured hourly cadence is not shortened just to make a smoke check finish. A local diagnostic does not establish a complete populated campaign sync or reconciliation journey.

## Persistence and disposable tests

PostgreSQL's named volume survives a normal stop/restart and a `down` without volume removal. Beat state also survives. Redis intentionally remains ephemeral; PostgreSQL/reconciliation owns business truth. A persistent local volume is not a tested backup or PITR system.

Database integration tests use a separate test-postgres service on tmpfs, never the application database. An explicit test-admin URL is accepted only for that isolated service and admin identity. Each fixture creates a unique private database owned by a restricted role. A separate guarded `test-redis` service supports the Redis-dependent database check; flushing that service cannot touch application Redis. Test cleanup drops only fixture databases; normal stack shutdown activates every optional profile for container cleanup and never deletes data volumes.

The unit/default suite, strict type checker and formatter are executed from the locked tools image. Existing host-Docker controller tests, including the real restore sandbox checks under `tests/dr`, run separately on the host/CI runner. They were executed on the current host. The supplied master prompt forbids Docker socket mounts and privileged containers; the tools image receives neither. `dev-test.sh --database` states its explicit `tests/dr` exclusion. A passed default test suite does not imply a different suite passed; the validation receipt records each selection independently.

## From infrastructure to real business workflows

A complete advertising journey requires valid seller identity, real authorized product/creative/stock facts, schema-valid LLM output, deterministic policy, approval of the exact canonical payload, final stock/budget/account revalidation, a protected token reference, kill-switch-aware Meta mutation, durable idempotency and reconciliation of unknown outcomes. Evidence for one stage does not substitute for the next.

A USD Meta account is incompatible with the current MAD-only platform policy. FX is out of scope; Docker configuration must preserve the mismatch rejection. LLM billing also needs explicit versioned cost accounting in MAD centimes so the daily AI ceiling is meaningful. No arbitrary exchange rate belongs in a transport implementation.

Current live composition gaps and the earlier publication/reconciliation/AI-cost defects are documented, not hidden by the Docker launcher. Use [the integration checklist](../manual-integrations.md) to finish the real adapters and [the existing validation report](../qa/P00_P21_BACKEND_VALIDATION_REPORT.md) to rerun the affected acceptance journeys before production.
