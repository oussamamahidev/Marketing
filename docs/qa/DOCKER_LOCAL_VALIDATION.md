# Docker local validation — 2026-10-11

**Local infrastructure: PASS. Full live application/production readiness: NOT ACCEPTED.** The new local stack bootstraps configuration and runs the existing backend processes with one command. Real identity, commerce, Meta and LLM integrations still require the accounts, contracts and missing application composition described in [manual-integrations.md](../manual-integrations.md). The earlier [P00–P21 backend validation verdict](P00_P21_BACKEND_VALIDATION_REPORT.md) remains rejected; this infrastructure work does not close its publication, reconciliation, stock, AI cost or failure telemetry defects.

## Executed environment and scope

Checkout: `/home/oussama/Documents/marketing_ai`. Docker server 29.1.3; Docker Compose 2.40.3. Docker buildx is absent. The verified startup uses the Compose builder and succeeds despite its nonfatal Bake warning. Python and all services for the normal local workflow run in Docker. Existing locked host tools were used only for the explicitly separate Docker-controller test suites.

Core startup: `./scripts/dev-up.sh`. Commands and configuration responsibilities are documented in [docker-development.md](../docker-development.md); the additional learning chapter is [DOCKER-local-stack-and-live-setup.md](../learning/DOCKER-local-stack-and-live-setup.md).

No live Meta mutation, paid LLM call, fake campaign, production credential injection, production deployment or data-volume deletion was performed. Original source changes already present in the checkout were preserved.

## Service receipt

| Service | Container status | Health status | Tests | Blockers |
|---|---|---|---|---|
| PostgreSQL | Running | Healthy | Real migrations, schema check, authenticated repository reads, persistent-row restart check | Production roles/TLS/capacity and real backup storage remain deployment work |
| Redis | Running | Healthy | Authenticated admission, real queued task and ephemeral receipt | Broker/counters are intentionally ephemeral; no durable result backend |
| FastAPI `app` | Running | Healthy | Live/ready/OpenAPI, request IDs, missing-token rejection, three authenticated tenant-scoped list reads | Real provider/vault/gateway/context composition is absent |
| Celery `worker` | Running | Healthy | Four core task registrations; actual Redis → prefork worker → receipt | Real campaign sync requires authorized Meta resolver/service; reconciliation scheduling remains an earlier QA finding |
| Celery `beat` | Running | Healthy | Two registered configured schedules and writable persistent scheduler state | Hourly populated synchronization was not simulated or shortened for smoke checks |
| `migrate` | Exited 0 | Completed successfully | `0011_audit_notifications (head)`; `alembic check` reports no new operations | None for the local schema |
| Optional frontend | Built; healthy startup verified | HTTP probe passed | Locked npm install/build-image startup, no API secrets passed | Browser login/session bridge and exact CORS origins still required |
| Test PostgreSQL/Redis | Stopped after checks | Healthy while tests ran | Isolated service addresses; fixture-owned disposable DBs; restricted DB owner | Test services are not app data services |
| Monitoring | Disabled | Not assessed | Existing templates retained | Owner-approved alert values and real destinations are missing |

## Executed quality and automated checks

| Selection | Result | Scope |
|---|---|---|
| Ruff check | PASS | Locked tools image |
| Ruff format check | PASS; 404 files | Locked tools image |
| Strict mypy | PASS; 286 source files | Locked tools image |
| Default pytest | 1,001 passed; 133 deselected | Locked tools image; includes nine bootstrap cases |
| Database checks in Docker | 88 passed; 985 deselected | `dev-test.sh --database`; explicit `tests/dr` exclusion; no Docker socket |
| Real backup/restore | 32 passed; 29 deselected | Host Docker runner: `pytest -q -m database tests/dr`; disposable sources/sandboxes and synthetic GnuPG keys |
| Container checks | 12 passed initially; one context-exclusion failure then corrected and passed individually | Host Docker runner; production context excludes tests/secrets again |
| Final documentation/bootstrap check | 62 passed | Focused tools-container run after final documentation and test annotations |
| Locked Python dependency audit | 116 audited; 0 affected; 0 skipped | All dependency groups exported with hashes and audited separately in the tools image |
| Secret gate | FAIL; 24 candidates, 4 new | Four pre-existing validation-script candidates remain; no baseline automatically changed |

The default test selection deliberately excludes database and container markers. All those selections were executed separately; they are not inferred from a default-suite pass. The real restore tests verify synthetic encrypted/signed evidence in isolated sandboxes, not the production storage/PITR arrangement or the owner's actual encryption keys. No production image vulnerability scan was performed by this local task; the existing production pipeline remains responsible for its image gate.

The secret gate originally reported seven new candidates in the tools source tree: four in pre-existing `scripts/backend_validation` files and three in new configuration-rejection test literals. The latter contain only setting names plus `false`, `invalid` or an out-of-range port, and were narrowly annotated as reviewed synthetic false positives. The final rerun reported 24 candidates and four new findings, all in those pre-existing validation scripts; they require review. The gate stops before its dependency step when new candidates exist; the independent dependency audit above is separate evidence, not a security-gate pass. The workspace also contains pre-existing generated QA artifacts not copied into images; no full-workspace clean-secret verdict is asserted.

## Actual running-stack checks

`./scripts/dev-check.sh` passed:

- `/health/live`, `/health/ready`, OpenAPI and request identifiers.
- Missing bearer token rejection; locally signed reads of Meta connections, proposals and campaigns.
- Actual core task registration and the two configured Beat schedules.
- A nonce-keyed diagnostic message consumed by the normal Redis-backed Celery prefork worker, with its short-lived receipt read and removed.

The local diagnostic is read-only mounted into the local worker and absent from the production runtime image. It does not create database rows, enable eager mode, configure a result backend, enable remote control or call Meta/LLM. Empty authenticated lists demonstrate valid scoped reads; they do not prove populated publication or analytics.

Runtime inspection confirmed a non-root API UID, root-owned installed package, no runtime `.env` or tests, and absence of pytest/Ruff/mypy in the serving image. Core containers use read-only filesystems, dropped capabilities and no privilege escalation. PostgreSQL/Redis publish no host ports. API publication is loopback only. Protected files are excluded from both build contexts; tests/docs are admitted only by the separate development allowlist.

## Persistence and credential preservation

A temporary, uniquely scoped SQL witness was inserted into the new local database, read after container removal/recreation and then removed. It survived. Normal `dev-compose.sh down` was verified to remove optional frontend/test containers too, without deleting volumes. The original `marketing_ai_postgres_data`, `marketing_ai_postgres_dev_data` and `internship_postgres_data` volumes remain intact. The new stack uses its own `marketing_ai_docker_postgres_data` and `marketing_ai_docker_beat_state`; earlier databases are not automatically imported.

Private checksum comparisons confirmed protected configuration and generated credentials stayed identical across restart. Hashes and credential values were not printed. Bootstrap tests separately cover absent `.env`, complete configuration, file permissions, repeatability, preservation of existing business values and special-character credentials, duplicate/invalid configuration and symbolic-link refusal.

## Failures found and resolved during implementation

- Empty optional commerce values caused validation errors: inactive fields are omitted and manual template entries are commented.
- A password-only Redis URL constructed through SQLAlchemy lost its password: explicit encoding now preserves literal special characters.
- The local worker diagnostic initially bound to a different lazy Celery instance: registration uses the active worker application.
- The tools image lacked required Git/CLI/documentation inputs: the dedicated development image supplies them; optional generated QA evidence links are plain paths rather than required committed files.
- PostgreSQL tmpfs root permissions blocked non-root initialization: test data uses an owned child directory.
- Vite needed writable temporary configuration/cache directories: only those paths are writable tmpfs.
- The broad development allowlist initially entered the production context: `Dockerfile.dev.dockerignore` now isolates it; the original narrow production ignore file is restored.
- The legacy direct builder ignored the Dockerfile-specific allowlist on this host: the config-free bootstrap Compose build uses the supported builder.
- Real restore fixtures require Docker host orchestration: they run on the host/CI runner; they are explicitly excluded from the container database selection instead of exposing a socket or adding privilege.
- Optional-profile containers initially outlived a default shutdown: the safe stop wrapper activates all profiles for cleanup while preserving volumes.

## Remaining acceptance work

Provide real identity/session integration, commerce responses and authorized media hosts. Implement and compose the actual LLM transport with versioned MAD-centime billing, the protected Meta vault/resolver/gateway and OAuth handoff. The USD Meta account remains incompatible with approved MAD-only publication. Repair and revalidate the previously observed business lifecycle defects before real ad spend. Review the outstanding security candidates and complete production image/security, monitoring, backup/PITR and staged deployment checks. Full instructions and the verified model recommendation are in [manual-integrations.md](../manual-integrations.md).
