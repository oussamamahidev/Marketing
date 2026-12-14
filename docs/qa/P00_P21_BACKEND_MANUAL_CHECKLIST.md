# P00–P21 real backend manual checklist

Historical checkpoint: the commands and provider simulators below describe the original P00–P21 audit. Its `scripts/backend_validation/` harness is absent from this checkout, so those replay commands are currently BLOCKED. Use the current [verification report](../verification/PRODUCTION_READINESS_REPORT.md) for executed checks and remaining work.

The recorded run is **REJECTED**. This checklist exercises the running API, database and workers; it does not run pytest. Read [the report](P00_P21_BACKEND_VALIDATION_REPORT.md) for observed failures and [the matrix](P00_P21_TRACEABILITY_MATRIX.md) for unverified requirements. Synthetic providers prove local behavior only.

## One-command replay

From the actual repository:

```bash
cd /home/oussama/Documents/marketing_ai
uv sync --locked
RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)"
uv run --locked python scripts/backend_validation/run_all.py --run-id "$RUN_ID" --keep-stack
```

Allow several minutes: the runner preserves the configured 20/day and five/minute AI limits and exercises real 30/60-second provider timeouts. A nonzero final exit means rejected/incomplete validation; inspect `summary.json` and phase outputs rather than assuming a setup failure. Use a new run ID each time. Omit `--keep-stack` for automatic cleanup of that run only.

Requirements: Docker daemon/Compose access, uv, available image/package cache or network access. The existing Dockerfile must build. The harness uses a safe local test vault and actual services composed through existing lifespan ports. It mounts no production credentials. Setup seeds connection/account reference fixtures only; generation, approval and execution happen through HTTP.

## Start a fresh stack for manual inspection

For interactive use without exhausting the AI quota through the full runner:

```bash
cd /home/oussama/Documents/marketing_ai
RUN_ID="manual-$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE="$PWD/artifacts/backend-validation/$RUN_ID"
uv run --locked python scripts/backend_validation/setup.py "$PWD" "$EVIDENCE"
QA_COMPOSE="$(uv run --locked python -c 'import json,sys; print(json.load(open(sys.argv[1]))["private_compose"])' "$EVIDENCE/runtime.json")"
docker compose -f "$QA_COMPOSE" up -d --build postgres redis simulator app worker beat
docker compose -f "$QA_COMPOSE" exec -T app alembic upgrade head
docker compose -f "$QA_COMPOSE" exec -T app alembic current
docker compose -f "$QA_COMPOSE" exec -T app python /qa/seed.py
uv run --locked python scripts/backend_validation/run.py --evidence "$EVIDENCE" --phase baseline
```

The baseline deliberately uses the normal app factory. It currently exposes missing AI/OAuth dependency composition. For subsequent checks, configure the existing composition ports through the QA factory:

```bash
uv run --locked python - "$QA_COMPOSE" <<'PY'
import sys, yaml
from pathlib import Path
p = Path(sys.argv[1])
c = yaml.safe_load(p.read_text())
c['services']['app']['command'] = [
    'uvicorn', 'composition:create_app', '--factory',
    '--host', '0.0.0.0', '--port', '8000',
]
p.write_text(yaml.safe_dump(c, sort_keys=False))
PY
docker compose -f "$QA_COMPOSE" up -d --force-recreate app
BASE_URL="$(uv run --locked python -c 'import json,sys; r=json.load(open(sys.argv[1])); print("http://127.0.0.1:"+str(r["ports"]["app"]))' "$EVIDENCE/runtime.json")"
TOKEN_A="$(uv run --locked python scripts/backend_validation/identity_token.py --evidence "$EVIDENCE" --seller 0)"
TOKEN_B="$(uv run --locked python scripts/backend_validation/identity_token.py --evidence "$EVIDENCE" --seller 1)"
curl -i "$BASE_URL/health/live"
curl -i "$BASE_URL/health/ready"
curl -sS "$BASE_URL/openapi.json" | python3 -m json.tool
curl -i -H "Authorization: Bearer $TOKEN_A" "$BASE_URL/meta/connections/ad-accounts"
curl -i -H "Authorization: Bearer $TOKEN_A" "$BASE_URL/api/v1/campaign-proposals"
```

Expected: migration head `0011_audit_notifications`, readiness/liveness 200, scoped accounts and proposals 200. Keep JWTs and `QA_COMPOSE` contents private; do not paste them into evidence or source control. Tokens expire after one hour; refresh with `identity_token.py`.

## Importable manual collection

The historical `scripts/backend_validation/manual.postman_collection.json` is absent; importing it is BLOCKED. When the reviewed harness is restored, import its collection. Set `base_url` to the current run's random loopback API port, `token_a`/`token_b` to the generated identities. The generation and approval requests capture `draft_id` and `approval_id` automatically. All fixture product/creative IDs are deterministic and match `seed.py`/`simulator.py`.

Run requests in collection order. Generation uses a real network LLM client and graph; the simulator supplies raw structured output. The collection uses recorded idempotency keys, so replay is intentional. Do not treat 200 EXECUTING as completed publication. Currently publication produces 500 while the provider creates a paused object; inspect both SQL and provider evidence. The callback/account-linking journey cannot be completed through current HTTP endpoints.

## Execute the scenario groups in order

```bash
for PHASE in workflow extended recovery outages performance additional quota final-checks capture; do
  uv run --locked python scripts/backend_validation/run.py --evidence "$EVIDENCE" --phase "$PHASE"
done
uv run --locked python scripts/backend_validation/migrations_check.py "$EVIDENCE"
uv run --locked python scripts/backend_validation/alert_check.py "$PWD" "$EVIDENCE"
```

These phases depend on prior dynamic IDs; use the full orchestrator for reliable ordering and command logging. They record failed HTTP assertions without hiding them behind a successful process exit. Inspect `results.json`, SQL JSON files and provider ledgers. Optional promtool syntax/evaluation uses the generated `monitoring/` fixture with `prom/prometheus:v3.15.0`; thresholds are synthetic and have no production approval.

| Scope | Manual check / evidence | Required result; current limitation |
|---|---|---|
| P00 | Binding context/constants, ADRs, glossary, state machine, profitability docs and matrix | Resolved business constants and coherent contracts. Some operational ownership decisions remain pending. Meta App Review is external. |
| P01 | Image build; `exec app id`; runtime versions; Ruff/format/mypy | Non-root startup and locked tools. Type checking existing tests is not executing them. |
| P02 | Health, invalid identity/body/correlation IDs, synthetic safe error, invalid config | Canonical safe envelopes and correlation. PG-dependent read currently returns wrong 500 classification. |
| P03 | Fresh head, constraints/indexes, outage durability, disposable migration fault/recovery | Actual PostgreSQL and transactional rollback. Do not inject bad migrations into your own database. |
| P04 | Signed expired/tampered/issuer/audience/algorithm identities; roles; Seller B requests | 401 invalid identity, 403 permission denial, foreign resources 404. All combinations are not certified. |
| P05 | `extended` policy fixtures; `additional` budget boundaries | Named stock/margin/rate/budget boundaries. Final stock dispatch check fails at 19 versus minimum 20. |
| P06 | Commerce adapter ledger; missing/malformed/timeout and media references | Only GET commerce calls, seller/service identity propagation, typed errors. No downloader exists. |
| P07 | OAuth start, scoped accounts, owner/foreign disconnect | Start/read/disconnect work; callback/linking missing. Supporting fixtures do not prove encryption or real exchange. |
| P08 | Actual MCP account/insight reads; 401/403/429/503/malformed | Scoped allowlisted transport and typed read errors; no real Meta compatibility claim. |
| P09 | Real create/get/list; same-key replay/conflict; five simultaneous creations; cursor | One logical draft for concurrent duplicate creation. Material editing API absent. |
| P10 | Actual graph, invalid/missing/wrong-enum/copy/model override/timeout; quota and costs | Safe structured validation and quotas. Concurrent and failed-attempt cost accounting fail. Real-model 98% evaluation blocked. |
| P11 | Generate → approval → APPROVE → restart → repeated decision; foreign/viewer denial | Persisted exact SQL boundary passes. Native graph checkpoint absent; material-edit stale approval unverified. |
| P12 | Publish and replay/concurrent key; zero-stock/connection change; partial/invalid provider result | Completion fails despite one external object. Stock 19 dispatch creates an object incorrectly. |
| P13 | Timeout after create; two independent recovery processes | 202 uncertain state and lookup before retry. Both processes fail consumed approval reconstruction; scheduling missing. |
| P14 | Campaign detail/list and foreign/pause/resume requests | Unpublished action rejection passes; successful live actions blocked. |
| P15 | Real Celery task submissions/logs; Beat schedule; worker and Redis restart | Worker consumption/trace propagation passes. Populated sync/redelivery assertions blocked. |
| P16 | `/api/v1/analytics/campaigns`, `/{campaign_id}` and date bounds | Missing data handled. Known commerce arithmetic needs populated snapshots and is blocked. |
| P17 | Young/foreign diagnosis | Insufficient data and ownership denials pass; mature evidence diagnosis blocked. |
| P18 | Real assistant stream/disconnect/replay/restart; foreign thread/raw tool denial | Durable message streaming sampled. All intents/retention/context budgets not proven. |
| P19 | Switch off → publish → provider ledger; immutable audit SQL; notification feed | Zero switch-blocked provider writes, immutable audit. Safe rejection response fails D01; populated notification isolation not proved. |
| P20 | CORS/body/SSRF metadata; 120/121 authenticated, 5/6 AI requests; security audit | Unchanged product gate passes; full workspace scanner flags QA artifacts. No container scanner proof. |
| P21 | OTLP traces, local Sentry envelope, metrics, promtool and collector outage | Local export/scrub/outage passes. Failure metric misses event; production alert policy/hosted delivery blocked. |

## Inspect real state after publication

```bash
docker compose -f "$QA_COMPOSE" exec -T postgres psql -U marketing_ai -d marketing_ai -c \
  'SELECT execution_id,draft_id,status,external_campaign_id,failure_code FROM campaign_executions;'
docker compose -f "$QA_COMPOSE" exec -T postgres psql -U marketing_ai -d marketing_ai -c \
  'SELECT approval_id,draft_id,status,proposal_version,payload_hash,decided_by FROM approvals;'
docker compose -f "$QA_COMPOSE" exec -T postgres psql -U marketing_ai -d marketing_ai -c \
  'SELECT count(*) FROM campaign_performance_snapshots; SELECT count(*) FROM campaign_commerce_snapshots;'
docker compose -f "$QA_COMPOSE" logs --no-color app worker beat
```

Actual current failure: execution EXECUTING or RECONCILIATION_REQUIRED with external IDs absent; provider state contains paused objects. Never insert PUBLISHED rows or invent approvals to get later scenarios running. Read provider `/evidence` only on this run's simulator; the harness sanitizes captured output. Do not inspect ordinary token-vault fields by dumping protected data.

For outages, use only the isolated `QA_COMPOSE`. PostgreSQL stop should leave liveness 200 and readiness 503; dependent API currently gives 500 (defect). Redis stop denies authenticated requests with 503 while SQL state remains; restore and verify real recovery. The `outages` phase performs these checks and restarts dependencies.

## Existing quality/security tools

```bash
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked --group security python scripts/security_check.py
```

The full-workspace secret scan may flag generated evidence hashes and explicitly synthetic harness keys. Preserve/review findings; do not automatically baseline them or weaken the scanner. Advisory checks and product-source-only results are separately recorded. These commands do not replace real HTTP acceptance.

## Cleanup only your isolated run

```bash
docker compose -f "$QA_COMPOSE" down -v --remove-orphans
unset TOKEN_A TOKEN_B
```

This removes the unique QA project and its own volume. Retain sanitized evidence. Never run `down -v` against the user's ordinary development Compose project as part of this review. Keep private operational configuration out of shared artifacts; the report generator emits `compose.sanitized.yml`.
