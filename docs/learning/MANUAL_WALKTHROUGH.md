# Real Manual Walkthrough — From Docker to an Observed Campaign

This walkthrough exercises a running application. It separates checks you can do with the supplied development stack from an integrated campaign exercise requiring real commerce, identity/provider composition, and an authorized staging account. See [the project guide](PROJECT_GUIDE.md) for why these boundaries exist.

## 1. Prepare the repository and shell

Run in a Bash terminal from the project checkout:

```bash
cd ~/Documents/marketing_ai
uv sync --locked
test -f docker-compose.yml
test -f docker-compose.dev.yml
dc() {
  docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app "$@"
}
```

The actual filename is `docker-compose.yml`, not `compose.yaml`. Use `uv run --locked python` for project Python commands; global `python`, `pytest`, or `mypy` may be missing or use the wrong environment. The helper is local to this terminal. Repeat its definition in another terminal before using it there.

Do not copy Markdown link syntax into shell commands. The URL is plain `http://127.0.0.1:8000/health/live`.

## 2. Start the local Docker stack

P20 adds a required centralized body-byte ceiling with no invented default. Set
`MAX_REQUEST_BODY_BYTES` in `.env` or export its owner-approved positive value
before startup. The development overlay supplies Redis; missing Redis makes
authenticated routes fail closed. Browser Origin requests are denied until exact
frontend origins are configured. See [P20 manual checks](P20-security-hardening.md#16-how-to-test-it-manually).

```bash
dc up -d --build --wait postgres redis app
dc ps
```

Expect PostgreSQL, Redis, and the app running, with dependency health checks passing. The development overlay supplies a loopback-only password-free PostgreSQL configuration, synthetic identity configuration and centralized MVP values. It does not supply real Catalog/Orders/Meta/LLM services.

This preserves existing volumes. A clean restart does not require deleting them. Do not use `down -v` as a routine troubleshooting step: it deletes persisted development data.

If the app fails:

```bash
dc logs --tail=100 app
```

A configuration exception names invalid fields. A container health failure is not the same as an OAuth/account problem. Host-shell Uvicorn reads host settings; Docker settings do not automatically populate that shell. Use one workflow deliberately.

## 3. Apply and inspect database migrations

```bash
dc exec -T app alembic heads
dc exec -T app alembic upgrade head
dc exec -T app alembic current
dc exec -T postgres psql -U marketing_ai -d marketing_ai -c '\dt'
```

At the current P16 checkpoint, expect head `0008_analytics_snapshots` and the nine tables described in [the guide](PROJECT_GUIDE.md#what-is-stored-and-why). App startup does not apply migrations. A healthy database with missing tables is still an incomplete application setup.

`alembic heads` shows the available schema head; `alembic current` shows what this database has applied. They should agree after upgrade.

## 4. Verify real HTTP behavior

```bash
curl -i http://127.0.0.1:8000/health/live
curl -i http://127.0.0.1:8000/health/ready
curl -fsS http://127.0.0.1:8000/openapi.json > /tmp/marketing-ai-openapi.json
uv run --locked python -m json.tool /tmp/marketing-ai-openapi.json
```

Liveness should return 200/alive. Readiness should return 200/ready when PostgreSQL succeeds; configured Redis adds background capability status. Request and correlation headers should be UUIDs. Open `http://127.0.0.1:8000/docs` for the exact current route schemas.

List routes from the actual OpenAPI document:

```bash
uv run --locked python - <<'PY'
import json
from pathlib import Path
spec = json.loads(Path('/tmp/marketing-ai-openapi.json').read_text())
for path, operations in spec['paths'].items():
    for method in operations:
        if method.lower() in {'get', 'post', 'delete', 'patch', 'put'}:
            print(method.upper(), path)
PY
```

These checks establish an actual listening process, schema and dependency readiness. They do not prove every business integration is configured.

## 5. Create a local-only development identity

Generate a signed local token using the app container's configured identity values. The script explicitly refuses a nonlocal environment and prints only the local bearer token, not its signing secret:

```bash
TOKEN="$(dc exec -T app python - <<'PY'
import base64
import hashlib
import hmac
import json
import time
from marketing_ai.core.config import load_settings

settings = load_settings()
if settings.ENVIRONMENT != 'local':
    raise SystemExit('Use the platform identity service outside local development')

def encode(value):
    raw = json.dumps(value, sort_keys=True, separators=(',', ':')).encode()
    return base64.urlsafe_b64encode(raw).rstrip(b'=').decode()

header = encode({'alg': 'HS256', 'typ': 'JWT'})
claims = encode({
    'iss': settings.IDENTITY_JWT_ISSUER,
    'aud': settings.IDENTITY_JWT_AUDIENCE,
    'sub': '11111111-1111-4111-8111-111111111111',
    'seller_id': '22222222-2222-4222-8222-222222222222',
    'roles': ['ads_admin'],
    'permissions': [],
    'exp': int(time.time()) + 3600,
})
signature = base64.urlsafe_b64encode(hmac.new(
    settings.IDENTITY_JWT_HS256_SECRET.get_secret_value().encode(),
    f'{header}.{claims}'.encode(),
    hashlib.sha256,
).digest()).rstrip(b'=').decode()
print(f'{header}.{claims}.{signature}')
PY
)"
test -n "$TOKEN"
```

This synthetic seller identity is only for the local stack. Real staging requires a platform-issued token for a real seller with current permission. Do not generate production tokens by copying a shared signing key into a shell.

## 6. Verify authentication and seller-scoped reads

```bash
curl -i http://127.0.0.1:8000/api/v1/campaign-proposals
curl -i -H 'Authorization: Bearer invalid' http://127.0.0.1:8000/api/v1/campaign-proposals
curl -i -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/meta/connections
curl -i -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/api/v1/campaign-proposals
curl -i -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/api/v1/campaigns
```

Expect 401 for absent/invalid identity. A fresh migrated database returns `[]` for connections/proposals and `{"items":[],"next_cursor":null}` for campaigns. Existing data can legitimately produce nonempty scoped results.

Check a nonexistent local UUID:

```bash
curl -i -H "Authorization: Bearer $TOKEN" \
  http://127.0.0.1:8000/api/v1/campaigns/99999999-9999-4999-8999-999999999999
```

Expect scoped 404. To verify permission and tenant isolation with real data, obtain a read-only identity and a second seller identity from the intended identity integration. A viewer must not mutate; the second seller must not read the first seller's owned UUIDs. An empty database cannot demonstrate isolation of a real stored resource.

## 7. Inspect persisted state without exposing credentials

The following queries read safe fields only:

```bash
dc exec -T postgres psql -U marketing_ai -d marketing_ai <<'SQL'
SELECT draft_id, seller_id, status, version, budget_centimes
FROM campaign_drafts
WHERE seller_id = '22222222-2222-4222-8222-222222222222'
ORDER BY created_at, draft_id;

SELECT approval_id, draft_id, status, proposal_version, payload_hash, expires_at
FROM approvals
WHERE seller_id = '22222222-2222-4222-8222-222222222222';

SELECT execution_id, draft_id, status, failure_code,
       external_campaign_id, external_status
FROM campaign_executions
WHERE seller_id = '22222222-2222-4222-8222-222222222222';
SQL
```

Use the actual staging seller ID when reviewing staging. Do not select credential references, raw proposal text, or whole rows for evidence screenshots. Empty results are expected before business data exists.

## 8. Know what is required for a complete real campaign exercise

Before continuing, establish:

| Dependency | Evidence required |
|---|---|
| Identity | Real seller and correct manage/approve/read permissions |
| Catalog/Inventory/Orders/Content Hub | Owned product and creative, valid stock/margin/outcome sample, approved media origin |
| Meta lifecycle | Completed trusted OAuth integration and active owned MAD account link |
| Credential protection | Real vault/encryption/secret manager and runtime resolver |
| Meta gateway | Injected gateway with verified fixed tool/API contract |
| AI | Injected structured provider and context loader adapter |
| Approval | Human review of the generated material payload within its configured validity |
| Performance worker | Broker/limits plus real MCP origin and protected resolver factory |

The supplied app factory does not automatically compose the vault/gateway/provider/loader. Setting an origin alone does not install these dependencies. Missing composition can legitimately return 503. Do not bypass it by inserting connection rows or approving records directly in SQL.

There is no complete public OAuth callback route in the current repository. P07's server-side completion needs the trusted platform integration. Do not invent a callback URL or paste access tokens into a public request.

## 9. Generate a real proposal, once those prerequisites are satisfied

Use real seller-owned values from your staging data. The commands below are a **template**: assign these variables before execution. Do not use random UUIDs and expect a valid proposal.

```bash
: "${PRODUCT_ID:?Set the owned product UUID}"
: "${CREATIVE_ID:?Set the owned creative UUID}"
: "${AD_ACCOUNT_ID:?Set the linked Meta account ID}"
: "${TOKEN:?Set the intended seller bearer token}"
BASE_URL=http://127.0.0.1:8000
proposal_budget_centimes="$(dc exec -T app python - <<'PY'
from marketing_ai.core.config import load_settings
from marketing_ai.domain.advertising.value_objects import Money
s = load_settings()
print(Money.from_decimal(s.MIN_DAILY_BUDGET_MAD, s.PLATFORM_CURRENCY).centimes)
PY
)"
uv run --locked python - "$PRODUCT_ID" "$CREATIVE_ID" "$AD_ACCOUNT_ID" "$proposal_budget_centimes" <<'PY' > /tmp/marketing-ai-proposal.json
import json
import sys
product, creative, account, budget = sys.argv[1:]
print(json.dumps({
    'product_id': product,
    'creative_id': creative,
    'ad_account_id': account,
    'objective': 'SALES',
    'daily_budget_centimes': int(budget),
    'locations': ['MA'],
    'instructions': 'Explain the product using only supported facts.',
}))
PY
PROPOSAL_KEY="$(uv run --locked python -c 'from uuid import uuid4; print(uuid4())')"
curl -fsS -X POST "$BASE_URL/api/v1/campaign-proposals/generate" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Idempotency-Key: $PROPOSAL_KEY" \
  -H 'Content-Type: application/json' \
  --data-binary @/tmp/marketing-ai-proposal.json > /tmp/marketing-ai-generated.json
uv run --locked python -m json.tool /tmp/marketing-ai-generated.json
DRAFT_ID="$(uv run --locked python -c 'import json; print(json.load(open("/tmp/marketing-ai-generated.json"))["draft_id"])')"
```

For a remote staging app, set `BASE_URL` accordingly and obtain its approved budget through its deployment configuration rather than reading the unrelated local container. Keep the token appropriate for that environment.

Expect a new draft with structured strategy, protected input equality, and model/prompt provenance. Replay the identical request with the same proposal key: expect the same draft, not a second model generation. Change material input while reusing the key: expect conflict. Invalid policy should fail before unsafe execution.

P09 manual creation uses `goal` and `budget_centimes`, while P10 generation uses `objective` and `daily_budget_centimes`. A manually created draft alone cannot currently pass the AI-content approval policy. Use the AI flow for this publication walkthrough.

## 10. Request approval and review it

```bash
curl -fsS -X POST "$BASE_URL/api/v1/campaign-proposals/$DRAFT_ID/approvals" \
  -H "Authorization: Bearer $TOKEN" > /tmp/marketing-ai-approval.json
uv run --locked python -m json.tool /tmp/marketing-ai-approval.json
proposal_approval_id="$(uv run --locked python -c 'import json; print(json.load(open("/tmp/marketing-ai-approval.json"))["approval_id"])')"
```

Review the generated product/account/objective/budget/targeting/creative/copy/CTA, pending approval hash/version and expiry. The decision must concern this exact content. A valid request is not an approval decision.

Use an appropriately authorized approver identity for the next request. Set `APPROVER_TOKEN` to that token; a local ads-admin token can exercise local permissions, but does not replace real human review:

```bash
: "${APPROVER_TOKEN:?Set the authorized approver token after review}"
curl -i -X POST "$BASE_URL/api/v1/campaign-proposals/$DRAFT_ID/approvals/$proposal_approval_id/decision" \
  -H "Authorization: Bearer $APPROVER_TOKEN" \
  -H 'Content-Type: application/json' \
  --data '{"decision":"APPROVE"}'
```

Expect an approved decision and the corresponding draft state/version. An unauthorized viewer, wrong seller, expired approval, or mismatched content must not authorize publication. Create separate proposals for negative cases so you do not corrupt the main scenario.

## 11. Publish paused and verify both systems

Only do this with an authorized staging account and reviewed approval. Create one stable publication key and keep it for replay/recovery:

```bash
PUBLISH_KEY="$(uv run --locked python -c 'from uuid import uuid4; print(uuid4())')"
curl -i -X POST "$BASE_URL/api/v1/campaign-proposals/$DRAFT_ID/publish" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Idempotency-Key: $PUBLISH_KEY"
curl -i -X POST "$BASE_URL/api/v1/campaign-proposals/$DRAFT_ID/publish" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Idempotency-Key: $PUBLISH_KEY"
curl -sS -H "Authorization: Bearer $TOKEN" "$BASE_URL/api/v1/campaigns/$DRAFT_ID" | uv run --locked python -m json.tool
```

Inspect the body, not just 2xx. A complete new publication normally returns 201; replay returns 200; unresolved/noncomplete execution can return 202. The draft/execution should show known publication, the safe campaign view should show paused provider state, and Meta should contain exactly the expected original campaign and related objects.

Do not issue a new key because a request timed out. Keep the original execution and follow [P13](P13-external-mutation-reconciliation.md) and [the runbook](../runbooks/meta-ambiguous-write.md). The default Beat schedule does not automatically run recovery helpers.

## 12. Test campaign list and controls

```bash
curl -sS -H "Authorization: Bearer $TOKEN" "$BASE_URL/api/v1/campaigns?limit=1" | uv run --locked python -m json.tool
curl -sS -H "Authorization: Bearer $TOKEN" "$BASE_URL/api/v1/campaigns?status=PAUSED" | uv run --locked python -m json.tool
PAUSE_KEY="$(uv run --locked python -c 'from uuid import uuid4; print(uuid4())')"
curl -i -X POST "$BASE_URL/api/v1/campaigns/$DRAFT_ID/pause" \
  -H "Authorization: Bearer $TOKEN" -H "Idempotency-Key: $PAUSE_KEY"
```

An already-known paused campaign should return `changed=false`. Follow `next_cursor` when present; it is the local campaign UUID. A resume request uses the analogous `/resume` route and a key, but requests `ACTIVE` and can enable delivery. Run it only as an explicitly intended staging delivery exercise, verify remotely, then pause again. Current resume lacks a fresh stock/publication-policy check; the documentation is not a claim that this gap is fixed.

An ambiguous action returns 202 and a warning while retaining publication identity. It is status-change uncertainty, not a reason to recreate the campaign.

## 13. Exercise real background synchronization

First read [P15](P15-background-performance-sync.md) and configure the real trusted resolver factory/MCP origin for the worker. The development overlay has worker operational demonstration values but no real provider resolver. An empty database can exercise startup/dispatch, not real observations.

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app --profile background up -d --build --wait postgres redis app worker beat
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app --profile background ps
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile background logs --tail=100 worker beat
dc exec -T postgres psql -U marketing_ai -d marketing_ai <<'SQL'
SELECT campaign_id, time_bucket, observed_at, date_start, date_end,
       spend_centimes, impressions, clicks
FROM campaign_performance_snapshots
WHERE seller_id = '22222222-2222-4222-8222-222222222222'
ORDER BY observed_at DESC
LIMIT 10;
SQL
```

With a valid published campaign and configured provider, wait for the centralized sync cadence or use the P15 documented dispatcher. Verify owned campaign/account IDs, reporting dates and integer metrics. Compare with the provider's corresponding reporting period. Repeated work for the same bucket should not create duplicate snapshot rows. Redis coordination is not the durable result store.

Snapshots are cumulative observations. Do not sum successive daily observations as though each were new incremental spend. P16 now adds commerce snapshots and delivered profitability reads. Follow [the P16 manual procedure](P16-commerce-profitability-analytics.md#16-how-to-test-it-manually) to inspect range summaries and daily pages. Empty commerce evidence must remain unavailable; live collection requires the Orders aggregate contract and compatible provider reporting timezone.

## 14. Optional controlled dependency-failure checks

On your isolated local stack, stop Redis and check readiness, then restore it:

```bash
dc stop redis
curl -i http://127.0.0.1:8000/health/ready
dc start redis
```

Expect background degradation without losing mandatory database readiness. Separately stop PostgreSQL: readiness should become 503 while liveness remains independent. Restore PostgreSQL immediately afterward:

```bash
dc stop postgres
curl -i http://127.0.0.1:8000/health/ready
curl -i http://127.0.0.1:8000/health/live
dc start postgres
```

These are local outage exercises. Do not run them on a shared environment or while an authorized business mutation is in progress.

## 15. Record what you have actually verified

| Check | Evidence |
|---|---|
| Startup/migration | Container status, current revision, schema tables |
| HTTP/auth | Status/body, request/correlation headers, scoped read results |
| Commerce context | Valid owned facts and negative ownership/data failures |
| Proposal | Draft ID, structured fields, prompt/model provenance, same-key replay |
| Approval | Human reviewed content, hash/version/expiry and decision |
| Publication | Execution ID, original key, local result, all remote paused objects |
| Recovery | Lookup-before-write sequence and no duplicate logical campaign |
| Controls | Existing external ID, provider target state, warning when uncertain |
| Sync | Owned snapshot, reporting dates, observation bucket and replay behavior |
| Analytics | Owned date-range/daily responses, source/configuration versions, exact metrics or explicit unavailable reasons |

A successful local health/read result is useful evidence. If provider/commerce composition is absent, state that the integrated campaign exercise is not yet verified. “Everything works perfectly” requires considerably more than a green health endpoint or empty list.

## 16. Automated checks remain useful alongside manual evidence

After the live exercise, use the existing checks for regressions and edge cases:

```bash
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest -q
uv run --locked pytest -q -m database
uv run --locked pytest -q -m container
```

These complement the running-stack evidence. The marked suites create disposable infrastructure and need Docker access; they are not instructions to reset your current stack.
