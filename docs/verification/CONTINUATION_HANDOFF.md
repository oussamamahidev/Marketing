# Continuation handoff — Maroc Affiliate AI Marketing Assistant

**Created:** 2026-10-20 (Africa/Casablanca)  
**Repository:** `/home/oussama/Documents/marketing_ai`  
**Current release decision:** **PRODUCTION: NO-GO**

## New continuation checkpoint — 2026-10-20

The [current full audit report](PRODUCTION_READINESS_REPORT.md) supersedes the earlier pending-test statements below. Ruff/format/mypy and 1,045 default tests now pass; fresh database/DR selection has 121 passing tests and container selection has 13. The local probe's confirmed defect was late registration on a second lazy-created Celery app, not stdin/module availability. It is repaired with `shared_task`, covered by a before/after regression, and the complete disposable Docker startup/curl/SSE/queue/outage/restart journey now passes. All nine requested reports exist. Frontend pinned clean install, dependency audit, format/contracts/lint/types and existing static-image proxy/SSE smoke pass. The previous 189-unit/43-browser evidence remains valid for unchanged frontend product code.

Remaining release blockers: shared AI admission/failed-attempt accounting, canonical independent review/action safety/scheduled reconciliation, real platform/provider integrations, source-secret review (latest scan timed out), backend image scan (161 reported matches), trusted immutable staging/release verification. See [gaps and contract proposals](PRODUCTION_GAPS.md) and [changes/manual checks](AUDIT_CHANGES.md). The paragraphs below retain the earlier handoff context and must not be treated as the latest test verdict.

This file is a factual handoff for the next development model. Read it before changing code. It distinguishes verified facts from test fixtures, historical findings, and work that has not yet been retested.

## 1. Mission and safety rules

The active request is the full-stack audit/repair prompt at:

`/home/oussama/.codex/attachments/090cec68-9520-46dd-84a7-8839ee35e7d8/Pasted text.txt`

The user wants the application completed, but **has not authorized** any of the following:

- deployment to staging or production;
- real Meta paid-ad writes or enabling live Meta writes;
- billed LLM calls;
- a live global Meta write-control change;
- destructive operations on the user's existing Docker stack or data;
- invented login endpoints, seller tokens, production records, API fields, or business thresholds.

Allowed: isolated fixtures, disposable PostgreSQL/Redis/Docker resources, synthetic test identities, mocked provider adapters inside tests, and local code/documentation changes. Keep external-provider features visibly blocked when their real configuration or contracts are absent.

Never expose `.env`, bearer tokens, credentials, full Docker configuration, or secrets in logs, documents, screenshots, or chat. Do not reset the dirty working tree or remove unrelated files.

## 2. Read these sources first

1. `PROJECT_CONTEXT.md` and `BUSINESS_CONSTANTS.md` at repository root.
2. The master prompt named above.
3. `/home/oussama/Downloads/Maroc_Affiliate_Prompt_System_v2.md`.
4. `/home/oussama/Pictures/Questions/Maroc_Affiliate_Frontend_5_Complete_Prompts.md`.
5. `frontend/docs/backend-contract-map.md` — current 31-operation browser/API contract.
6. `docs/qa/P00_P21_BACKEND_VALIDATION_REPORT.md` — important historical evidence. It predates some repairs below, so do not repeat its D01/D04/D05/D06 status as current without a fresh test.
7. `docs/architecture/production-readiness.md`, `docs/manual-integrations.md`, `docs/manual-live-setup.md`, `docs/qa/DOCKER_LOCAL_VALIDATION.md`.
8. `.github/workflows/ci.yml`, `.github/workflows/frontend-ci.yml`, deployment workflows, Compose files, Dockerfiles, lockfiles, and `.env.example`.

The repository is already heavily modified and contains many untracked files. Treat all existing changes as user work unless this handoff explicitly identifies the change.

## 3. Confirmed root cause of “all pages are the same”

**Root cause confirmed with browser evidence:** the React route mappings were already distinct. In a standalone frontend without `window.marocAffiliateHost`, every protected route rendered the same shared `IdentityGate`/`SessionState` blocked view before its feature component mounted. This was an intentional guard outcome, but it appeared as a broken router to the user.

Repairs made:

- `frontend/src/features/auth/route-access.ts` added per-route blocked-state guidance.
- `frontend/src/features/auth/Gate.tsx` requires route context.
- `frontend/src/app/App.tsx` passes distinct route metadata to every protected route.
- `frontend/tests/acceptance.spec.ts` adds regression coverage for unauthenticated distinct routes and synthetic-host functional routes.

Evidence:

- Before: `docs/verification/evidence/frontend/routes-before.json`, `before-*.png`.
- After: `docs/verification/evidence/frontend/routes-after-blocked.json`, `after-*.png`.
- Synthetic-host functional trace: `docs/verification/evidence/frontend/routes-functional.json`.
- Browser suite: `docs/verification/evidence/current/frontend-browser.log` — **43 passed**.

This does **not** prove platform login or live browser-to-backend integration. The trusted `HostIdentityAdapter` is still absent in the standalone environment.

## 4. Repairs already made during this audit

### Financial publication and policy repairs

1. `src/marketing_ai/domain/advertising/entities.py`: preserve `ApprovalRequest.decided_by` and `decided_at` when `_consume()` reconstructs the frozen dataclass.
2. `src/marketing_ai/domain/advertising/policies.py`: `validate_stock_before_publish(stock_units, config)` now enforces `MIN_STOCK_UNITS_TO_ADVERTISE`, including the named 20-unit threshold.
3. `src/marketing_ai/application/proposals/request_approval.py`: passes typed config to the stock policy.
4. `src/marketing_ai/api/v1/campaign_proposals.py`: publication outcome metric is finalized exactly once through a `try/finally`, including failures in prepare/claim/dispatch/commit/output stages.
5. Regression coverage:
   - `tests/unit/campaigns/test_publication_audit_regressions.py`
   - updated approval/domain policy tests;
   - `tests/integration/campaigns/test_publish_idempotency.py` has an actual SQL restart/replay test.

Fresh focused evidence: `financial-regressions.log` reports **47 passed**. `durable-publication.log` reports **3 passed** with disposable PostgreSQL.

These repairs address the historical D01, D04 and D06 mechanisms, but the full historic end-to-end acceptance run has **not** been rerun. Do not declare those historical defects closed until it is rerun.

### Database and recovery repairs

- `src/marketing_ai/api/error_handlers.py` maps SQLAlchemy `OperationalError` and pool timeouts to canonical 503 dependency-unavailable errors.
- `src/marketing_ai/operations/recovery_cli.py`, `scripts/create_backup.py`, and `scripts/verify_restore.py` provide typed safe wrappers around the existing recovery library. The wrapper must be checked with mypy after the most recent edit.
- Database and DR selection ran against disposable PostgreSQL: `postgres.log` reports **120 passed, 179 deselected**.

### Docker local setup repairs

New/recovered local stack tooling:

- `scripts/docker/bootstrap.py`: creates private local configuration from `.env.example`, preserves nonempty owner values, validates typed settings, generates only missing local secrets, and writes `.docker-local/*` mode-restricted files.
- `scripts/docker/local-defaults.env`: local demonstration operating inputs only; it must not become a production policy source.
- `Dockerfile.dev`, `docker-compose.bootstrap.yml`, `docker-compose.local.yml`, `docker-compose.integrations.local.yml`.
- `scripts/dev-up.sh`, `scripts/dev-compose.sh`.
- `scripts/docker/worker_probe.py`: isolated non-business Redis/Celery probe.

`tests/unit/test_docker_bootstrap.py` was included in the earlier default suite. Inspect it before changing bootstrap behavior. It tests private permissions, idempotent rerun, preservation of owner values, and unsafe files/invalid configuration.

### Security and deployment utilities

- `scripts/security_check.py` is a fail-closed secret/dependency gate. Dependency audit passed, but the whole scan currently fails because it scans historical `artifacts/` files and sees thousands of high-entropy candidate values. It must not be made green by silently ignoring files or blindly rewriting `.secrets.baseline`.
- `scripts/deploy.py` only restores a small atomic release-receipt component. Its `main()` intentionally exits `TRUSTED_RELEASE_VERIFIER_REQUIRED`; it is **not** a deploy implementation.

## 5. Exact observed test state

Evidence is under `docs/verification/evidence/current/`. Command metadata is `commands.jsonl`.

| Check | Result | Evidence / scope |
|---|---|---|
| Focused financial regressions | PASS — 47 passed | `financial-regressions.log` |
| Disposable PostgreSQL and DR integration selection | PASS — 120 passed | `postgres.log` |
| Disposable Redis/container selection | PASS — 13 passed | `container-redis.log` |
| SQL publication restart/replay | PASS — 3 passed | `durable-publication.log` |
| Frontend contracts, lint, types, unit tests, production/harness builds | PASS | `frontend-validation.log`; Vitest 189 tests |
| Frontend Playwright built artifacts | PASS — 43 passed | `frontend-browser.log` |
| Python Ruff / format | PASS at last run | `quality.log` |
| Python mypy | FAIL at last run, 2 errors in `recovery_cli.py` | `quality.log`; a repair was written afterward but not rerun |
| Full Python suite after tools were first restored | FAIL — 2 failures | `default-after-tools.log`; one was missing `scripts/deploy.py`, one historical broken documentation link; both were subsequently addressed but suite not rerun |
| Python dependency audit | PASS | `security.log` |
| Secret gate | FAIL | `security.log`; 6,372 candidates, overwhelmingly `artifacts/` historical evidence |
| Fresh isolated five-service Docker stack | PARTIAL / FAIL | `isolated-stack.log`, `isolated-stack.json`: stack built, migrated and became healthy; failure occurred when running the custom worker probe through `docker compose exec app python -` |
| Frontend npm audit | NOT RUN | escalation was blocked by account usage review; no result exists |
| Container vulnerability scan | NOT RUN | downloader/scanner was started but no final scan evidence exists |

Do not call `default-after-tools.log` or the first frontend format/contract failures current: the source was repaired after those logs.

## 6. Immediate continuation plan

Perform these in order, saving all new output in `docs/verification/evidence/current/` and updating `commands.jsonl`.

1. **Finish the local quality baseline.**

   ```bash
   .venv/bin/ruff check .
   .venv/bin/ruff format --check .
   .venv/bin/mypy src tests
   .venv/bin/python -m pytest -q
   ```

   Use `uv run --locked ...` only after confirming it uses the same locked environment. Diagnose failures; do not weaken tests.

2. **Repair the isolated Docker probe.**

   The stack starts correctly, but `scripts/verification/local_stack.py` failed at the embedded `python -` call in the `app` container. The likely issue is that the local image does not include the probe module or the stdin invocation/import path differs. Read the captured service logs using only the generated temporary audit project if it still exists; otherwise reproduce in a new disposable copy. A robust option is to submit the probe from a mounted/available file or use a tiny command that imports only installed package modules. Do not mount source or alter the user’s running stack just to make the test pass.

   When fixed, prove: fresh `app/postgres/redis/worker/beat`, migration at head, repeat bootstrap preserves `.env`, authenticated API reading, durable thread/SSE replay, worker receipt, PostgreSQL and Redis outage classification, restart durability. Keep synthetic identity explicitly labelled. Delete only the Compose project you created.

3. **Run frontend clean/install and security checks.**

   Use Node 22.22.1 and npm 10.9.4 as pinned in `frontend/package.json`. The globally installed npm was 9.2.0; use the pinned npm without changing `package-lock.json`. Run clean install in a disposable copy or safe cache, then `npm audit --json`, artifact creation/check, static image build and `frontend/scripts/static-smoke.mjs`. It is a synthetic proxy fixture, not a real business integration.

4. **Handle the security scan honestly.**

   First verify that generated local state and actual `.env` are ignored. Then decide each historical artifact candidate: remove only genuinely unsafe secret-bearing evidence, redact/recreate it with safe synthetic data if required, or create narrow reviewed fingerprint entries for specific known fixtures. Do not exclude the entire `artifacts/` directory and do not mass-accept fingerprints. The current scanner output was too verbose; it has been changed to emit counts/files rather than candidate hash values while retaining failure semantics. Rerun it and add regression coverage for this behavior if changed again.

5. **Re-run the historical full backend acceptance harness, not just unit tests.**

   Locate `scripts/backend_validation/run_all.py` if present. Some historical docs reference it but current paths may be absent. If absent, document that absence and assemble an equivalent isolated harness. It must validate the D01/D04/D05/D06 fixes with actual disposable PostgreSQL/Redis and typed Meta simulator, including successful publish, failure/unknown outcome/reconciliation, final stock recheck, and exact-once metric increase.

6. **Address known P0/P1 product gaps before production work.**

   - D02/D03: AI cost admission is not shared/atomic across proposal generation, diagnosis, and assistant. Implement a durable per-seller reservation/settlement ledger with migrations, per-attempt cost recording, idempotency and concurrency tests. Do not invent a financial policy or use a process-local lock.
   - Pause/resume: no action-specific fresh approval/revalidation/durable action ledger. This can cause spend; make a concrete contract proposal if product/security decisions are required.
   - Reconciliation: helper exists, but no periodic Celery task is registered. Do not schedule unsafe unknown-outcome retries; composition must preserve provider write barrier and reconcile first.
   - Independent approval: current proposal GET/approval response lacks a complete server-sourced immutable review snapshot. Keep `/approvals` blocked in UI until a canonical contract/schema exists.

7. **Write the required canonical verification documents.**

   They were requested by the master prompt but are not all present yet:

   - `ROUTE_AUDIT.md`
   - `API_CONTRACT_MATRIX.md`
   - `BACKEND_TEST_RESULTS.md`
   - `FRONTEND_TEST_RESULTS.md`
   - `REAL_INTEGRATION_RESULTS.md`
   - `SECURITY_AND_OPERATIONS.md`
   - `PRODUCTION_GAPS.md`
   - `PRODUCTION_READINESS_REPORT.md`
   - `RELEASE_AND_ROLLBACK_PLAN.md`

   They must link to evidence, distinguish LIVE / FIXTURE / EMPTY / BLOCKED, and say `NO-GO` until every release blocker is truly closed.

## 7. External prerequisites the user does not have yet

The user confirmed they currently lack real Maroc Affiliate Catalog, Inventory, Orders and Content Hub URLs/service identity; a Meta app/account; a Meta credential resolver/token vault; and an OpenAI key/tariff.

`python -m marketing_ai.operations.integration_status` in the local container previously reported:

- commerce context missing: `CATALOG_SERVICE_BASE_URL`, `INVENTORY_SERVICE_BASE_URL`, `ORDERS_SERVICE_BASE_URL`, `CONTENT_HUB_SERVICE_BASE_URL`, `INTERNAL_SERVICE_IDENTITY`, read timeout/retries, approved media hosts;
- OpenAI missing: `OPENAI_API_KEY`, model, input/output tariffs in centimes per million tokens, tariff version;
- Meta reads missing: `META_MCP_BASE_URL`, `META_CREDENTIAL_RESOLVER_FACTORY`;
- secure Meta vault missing: `META_TOKEN_VAULT_FACTORY`.

No code should pretend these integrations work. OAuth start/list/disconnect is not a complete OAuth callback/account-linking lifecycle. `META_LIVE_WRITES_ENABLED` must stay false. OpenAI must remain disabled until the owner supplies the key, approved model and actual MAD tariff data.

## 8. API and UI facts that must not be invented

- Current API has 31 documented HTTP operations. Use `frontend/docs/backend-contract-map.md` and the OpenAPI snapshot.
- Meta routes are `/meta/connections...`, not `/api/v1/meta/...`.
- Proposal GET is base data only; it does not return persisted full AI approval evidence.
- Publishing has no JSON body and requires a stable idempotency key. `PUBLISHED` is different from external `ACTIVE`; initial external campaign is normally paused.
- Campaign ID currently aliases the draft ID. There is no execution GET endpoint.
- Analytics uses explicit half-open UTC date range semantics, MAD centimes, nullable/estimated/unavailable metrics, and a date cursor for daily data.
- Assistant uses authenticated **POST SSE**, not native EventSource. It has exactly `explain_campaign`, `inspect_metrics`, `list_recommendations`, and `start_proposal`. Assistant text must never approve/publish/pause.
- Admin control requires platform-admin host flag **and** `ads.admin`. Do not toggle it in live smoke testing.
- A standalone browser has no real trusted host identity, so it must show honest contextual blocked screens and make no protected API calls.

## 9. Safe local commands

The normal local stack was designed to run without manually creating PostgreSQL/Redis credentials:

```bash
cd /home/oussama/Documents/marketing_ai
./scripts/dev-up.sh
./scripts/dev-compose.sh ps
./scripts/dev-compose.sh exec -T app python -m marketing_ai.operations.integration_status
curl -i http://127.0.0.1:8000/health/live
curl -i http://127.0.0.1:8000/health/ready
```

`dev-up.sh` creates/updates a private local `.env` and `.docker-local/` state. It is local-only; it does not configure real integration credentials. Do not print either file. The existing user stack may be running under `marketing_ai_docker-*`; do not run `down -v` against it.

## 10. Exact release verdict today

```text
ENGINEERING VERDICT: BLOCKED
FULL LIVE INTEGRATION VERDICT: BLOCKED
PRODUCTION RELEASE VERDICT: NO-GO
```

Reasons: no trusted live host identity, no real commerce/Meta/vault/OpenAI integration, incomplete OAuth lifecycle, unresolved/rerun-required financial acceptance, non-atomic cross-feature AI accounting, incomplete action/reconciliation safety, no canonical independent approval snapshot, secret-gate failure, unfinished isolated Docker smoke test, no verified immutable staging pair/digest or production approval.

## 11. Final response requirements for the next model

Do not finish by saying a green health endpoint or unit suite proves production readiness. The final response must include:

1. PASS / FAIL / BLOCKED / NOT RUN scorecard for routes, browser, DB/Redis/worker, trusted auth/RBAC, HTTP transport, OAuth, proposals, approval, publication/recovery, analytics, assistant/SSE, admin, security/accessibility, and staging/rollback.
2. Defects ordered P0–P3 with symptom, root cause, minimal repair, before/after proof and regression test. Explicitly explain the shared-page root cause above.
3. Exact commands, exit codes, test counts, evidence paths, and prerequisites.
4. Files/migrations changed, safety consequences, and safe manual reproductions.
5. Separate engineering, live-integration and production-release verdicts.

Never mark blocked integrations as PASS merely because their configuration is optional at startup.
