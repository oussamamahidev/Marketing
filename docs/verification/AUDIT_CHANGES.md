# Audit changes and manual reproduction

This working tree contains substantial pre-existing modified/untracked work. No reset, commit, migration, deployment, real advertising write or billed LLM request was performed by this audit continuation. Preserve unrelated changes.

## Product fixes accumulated in the audit

| Files | Change / consequence | Proof |
|---|---|---|
| `frontend/src/features/auth/Gate.tsx`, `route-access.ts`, `frontend/src/app/App.tsx` | Distinct context for protected routes without mounting children before identity | Route screenshots, fixture-host request matrix, 43 browser checks |
| `frontend/tests/acceptance.spec.ts` | Route-specific content, network calls, reload/back/forward and protected-request absence | Browser log |
| `frontend/docs/backend-contract.snapshot.json` | Reviewed backend source fingerprint after publication handler repair | Contract check passes; no invented endpoint |
| `src/marketing_ai/domain/advertising/entities.py` | Preserve actor/time when consuming approval | Unit and real SQL replay |
| `src/marketing_ai/domain/advertising/policies.py`, `application/proposals/request_approval.py` | Named minimum stock policy at publication/approval boundary | Below/at/above policy tests; no business constant changes |
| `src/marketing_ai/api/v1/campaign_proposals.py` | Exactly one bounded publication outcome metric per handled request including failures | Phase failure regressions |
| `tests/unit/campaigns/test_publication_audit_regressions.py`, `tests/unit/approvals/test_payload_hash.py`, `tests/unit/domain/test_policies.py`, `tests/integration/campaigns/test_publish_idempotency.py` | Regressions for consumption, stock, metrics and committed replay | 47 focused tests; real PostgreSQL selection |

## Local tooling and documentation

| Files | Change / limitation |
|---|---|
| `scripts/docker/worker_probe.py` | Fixed late task registration using shared_task; remains local-only and nonce-scoped |
| `tests/integration/workers/test_local_probe_registration.py` | Reproduces missing task on already-finalized worker; passes after fix |
| `scripts/verification/local_stack.py` | Reproducible disposable curl/SQL/Redis/worker/outage/restart verification; finite sanitized failure categories |
| `scripts/docker/bootstrap.py`, `scripts/docker/local-defaults.env`, `scripts/dev-up.sh`, `scripts/dev-compose.sh` | Restored private local configuration/startup helpers; preserve nonempty owner values |
| `src/marketing_ai/operations/recovery_cli.py`, `scripts/create_backup.py`, `scripts/verify_restore.py` | Restored safe recovery CLI; corrected typed result/error and migration-path handling |
| `scripts/security_check.py` | Restored failing-closed scan/audit; grouped output, no blanket artifact exclusion or baseline waiver |
| `scripts/deploy.py` | Receipt component only; deployment deliberately blocked until trusted verifier is implemented |
| `tests/test_p00_documentation.py` | Recognizes grouped configuration declarations while retaining unknown-name checks |
| `docs/manual-live-setup.md`, `docs/manual-backend-curl.md`, `docs/api/conventions.md`, `docs/qa/P00_P21_BACKEND_MANUAL_CHECKLIST.md` | Corrected links, permission descriptions and examples; missing historic replay tools explicitly blocked |
| `docs/verification/*.md` and evidence | Nine requested reports, current handoff, all-operation matrix, exact command ledger and receipts |
| `docs/architecture/production-readiness.md`, frontend readiness/gaps/manual/design/PFE docs | Point to current evidence and retain historical dated observations |

## Safe manual verification

From repository root:

```bash
./scripts/dev-up.sh
./scripts/dev-compose.sh ps
./scripts/dev-compose.sh exec -T app alembic current
./scripts/dev-compose.sh exec -T app python -m marketing_ai.operations.integration_status
curl -i http://127.0.0.1:8000/health/live
curl -i http://127.0.0.1:8000/health/ready
curl -i http://127.0.0.1:8000/api/v1/campaigns
```

Expect migration head and health; the last unauthenticated request should be 401. Integration inventory lists missing names without printing values. Normal authenticated manual journeys require a real platform-issued identity. Never paste a synthetic test bearer into the ordinary app to claim live login works.

From `frontend/`, build and preview, then open connections, campaigns and analytics directly, click sidebar links, reload and use back/forward. Missing host must show different contextual prerequisites. With a genuine authorized host, those routes must load their own account/campaign/report data. Browser fixture proof is reproduced separately with `npm run test:e2e`.

For the fully isolated infrastructure/curl exercise, run `uv run --locked python scripts/verification/local_stack.py`. It creates its own configuration, synthetic identity, thread and ephemeral queue receipts, simulates only missing provider/resource cases, stops only its own PostgreSQL/Redis, then removes its own volumes. Do not substitute the user's existing Compose project into that script. Successful provider generation, approval, publication, populated analytics and diagnosis remain dependent on the contracts and owners in [production gaps](PRODUCTION_GAPS.md).

Assistant manual checks: create a thread with genuine identity, send only a supported intent against an actual authorized campaign, inspect `done` and durable operation status. HTTP 200 alone is not successful business completion. For errors/replay/foreign-resource cases use the isolated suite. Do not toggle live admin control or use real ad writes for demonstration.
