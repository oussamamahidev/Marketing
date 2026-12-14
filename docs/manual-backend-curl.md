# Real backend verification with curl

This guide calls the normal Docker backend. It does not use pytest, intercepted requests, seeded campaigns or the QA provider simulator. The local identity helper signs a CLI identity against the real verifier; it does not integrate a real Maroc Affiliate login.

## Choose the checks that can run now

With the current local configuration, run startup/health, authentication, the read-only inventory, and the local assistant persistence/SSE script. These establish real infrastructure, database reads/writes, transport, access controls and error handling.

**Stop before the populated campaign, proposal, Meta and diagnosis examples until their prerequisites exist.** The remaining sections describe conditional workflows; they are not one script to paste from top to bottom. An empty campaign list gives no valid campaign ID. Docker readiness does not create external commerce services or supply Meta/LLM credentials.

## Start the backend

```bash
cd /home/oussama/Documents/marketing_ai
./scripts/dev-up.sh
./scripts/dev-status.sh
```

The launcher owns PostgreSQL, Redis, migrations, API, Celery worker and Beat. It reads `.env` and regenerates protected `.docker-local/` files. Edit `.env`, never those derived files. Existing database volumes and credentials are preserved. The latest migration is `0011_audit_notifications`.

Open `http://127.0.0.1:8000/docs`. Swagger shows registered operations; it does not prove upstream services are connected.

```bash
API=http://127.0.0.1:8000
curl -i "$API/health/live"
curl -i "$API/health/ready"
curl -sS "$API/openapi.json" | python3 -m json.tool
curl -i -H 'Origin: http://127.0.0.1:5173' "$API/health/ready"
curl -i -X OPTIONS "$API/api/v1/campaigns" \
  -H 'Origin: http://127.0.0.1:5173' \
  -H 'Access-Control-Request-Method: GET' \
  -H 'Access-Control-Request-Headers: authorization'
```

Expected: health and the authorized local Origin succeed; preflight exposes the exact allowed origin. Unknown browser origins return 403. Readiness proves configured database/broker availability, not Meta/commerce/AI readiness. `./scripts/dev-status.sh` lists missing integration settings without displaying secrets.

## Authenticate curl

Capture the bearer; do not print it or enable `set -x`:

```bash
SELLER_ID=22222222-2222-4222-8222-222222222222
USER_ID=11111111-1111-4111-8111-111111111111
TOKEN="$(./scripts/dev-token.sh \
  --seller-id "$SELLER_ID" --user-id "$USER_ID" \
  --role ads_admin --expires-in 3600)"
```

The UUIDs above are an isolated local CLI identity, not a real seller provisioned by Maroc Affiliate. The helper refuses nonlocal environments and nonlocal identity issuers. For real seller resources, use a platform-issued token for that seller instead. The one-hour lifetime is an explicit local CLI choice, not a new domain policy.

Define a small curl helper; the authorization header travels through stdin:

```bash
api() {
  printf 'header = "Authorization: Bearer %s"\n' "$TOKEN" |
    curl --silent --show-error --config - "$@"
}
new_key() { cat /proc/sys/kernel/random/uuid; }
require_values() {
  local name
  for name in "$@"; do
    if [[ -z "${!name}" ]]; then
      printf 'Stop: set %s from a real authorized resource or approved input first.\n' "$name" >&2
      return 1
    fi
  done
}
DATE_START=$(date -u +%F)
DATE_END=$(date -u -d tomorrow +%F)
```

Reporting periods are `[DATE_START, DATE_END)` in UTC. The end date is exclusive. Use dates matching real observations for populated reporting; today's empty page does not prove historical arithmetic.

```bash
curl -i "$API/api/v1/campaigns"           # 401 without bearer
api -i "$API/meta/connections"
api -i "$API/api/v1/campaign-proposals"
api -i "$API/api/v1/campaigns?limit=20"
api -i "$API/api/v1/analytics/campaigns?date_start=$DATE_START&date_end=$DATE_END"
api -i "$API/api/v1/notifications?unread_only=true&limit=20"
```

These are actual database-backed routes. A 200 with `[]` or `items: []` means the seller has no visible records. It does not mean campaigns have been published or performance synchronized.

Keep the returned identifiers separate:

| Variable       | Where it comes from                            | What it identifies                                           |
| -------------- | ---------------------------------------------- | ------------------------------------------------------------ |
| `THREAD_ID`    | `thread_id` in assistant thread creation       | A conversation; creating it does not create a campaign       |
| `CAMPAIGN_ID`  | `campaign_id` in `GET /api/v1/campaigns` items | An existing seller-owned campaign                            |
| `OPERATION_ID` | `X-Assistant-Operation-ID` or an SSE event     | One assistant operation in its thread                        |
| `DRAFT_ID`     | `draft_id` in a proposal response              | A proposal awaiting its explicit review/publication workflow |

All four may be UUIDs, but their roles differ. Copying a thread UUID into `CAMPAIGN_ID` cannot make it a campaign. Do not use a random UUID to fill a missing resource.

## Run the actual read-only curl inventory

```bash
python3 scripts/manual/curl_readonly.py \
  --output /tmp/marketing-ai-curl-readonly.json
```

This script runs curl, not a unit suite. It makes 25 requests covering all 17 public GET routes, allowed/denied Origin, authentication, supported filters and validation. It refuses to generate a token for a real identity deployment. Existing populated thread/campaign IDs are not guessed: missing-resource probes return 404, which establishes safe denial only. See the checked-in [actual receipt](qa/BACKEND_CURL_LOCAL_RESULTS.json).

Observed after local `.env` and runtime updates:

| Feature                                                                         | Actual local result    | Meaning                                          |
| ------------------------------------------------------------------------------- | ---------------------- | ------------------------------------------------ |
| Health/OpenAPI                                                                  | 200                    | Running app/database/broker                      |
| Local browser Origin health/campaigns                                           | 200                    | CORS configuration repaired                      |
| Missing bearer / unknown Origin                                                 | 401 / 403              | Access boundary enforced                         |
| Connections/proposals/campaigns/analytics lists                                 | 200, empty             | SQL reads work; no campaigns/observations yet    |
| Authorized platform-admin control GET                                           | 200                    | Persisted control readable                       |
| Missing draft/campaign/thread/operation/report/recommendations                  | 404                    | Resource denial; no successful populated journey |
| Invalid dates/page limit                                                        | 422                    | Input validation                                 |
| Meta account/insight reads                                                      | 503                    | Real MCP/resolver absent                         |
| Assistant thread/SSE/replay, admin disable and real notification acknowledgment | 201/200                | Actual local persistence and transport verified  |
| Existing foreign thread/operation                                               | 404                    | Actual seller isolation verified                 |
| Thread/operation/control/acknowledgment after API restart                       | 200                    | Actual PostgreSQL persistence verified           |
| Paid AI, Meta lifecycle/publication and populated reporting                     | NOT EXECUTED / BLOCKED | External services/data and acceptance missing    |

The 14 public mutations are documented below. Automatic approval review rejected the original broad mutation audit because it included potentially paid/external operations. The user then explicitly approved the narrower local assistant/SSE checks and write-disable/notification checks. The [local mutation receipt](qa/BACKEND_CURL_LOCAL_WRITES.json) contains 15 actual curl calls: thread creation/read, SSE/durable missing-campaign denial/replay, global write disable, real notification acknowledgment, foreign existing-resource denials and persistence after restarting the HTTP container. Together the two receipts contain 40 curl calls. No model, OAuth or ad publication/status mutation was called. The global Meta switch is now disabled, as requested.

A subsequent [full guide validation](qa/BACKEND_CURL_GUIDE_VALIDATION.md) recorded 104 fresh real curl calls, checked all 31 HTTP operations, including missing-bearer denial on all 29 protected operations, existing-resource isolation, SSE/idempotency, restart persistence and actual database/broker outage recovery. It leaves the full external business workflow blocked; route coverage includes negative requests.

## The `.env` values to supply manually

`.env` already exists, has private permissions and contains local database/Redis/identity settings. Local browser origins are configured. No manual PostgreSQL/Redis password or installation is needed. Required business values remain the owner-approved configuration.

The following entries now exist in `.env` and are actually consumed by typed settings. Fill only with real owner-supplied values; blank optional values disable their feature. Do not source `.env` as shell code.

```dotenv
# Four existing Maroc Affiliate services, reachable from the Docker containers.
CATALOG_SERVICE_BASE_URL=
INVENTORY_SERVICE_BASE_URL=
ORDERS_SERVICE_BASE_URL=
CONTENT_HUB_SERVICE_BASE_URL=
INTERNAL_SERVICE_IDENTITY=
INTERNAL_READ_TIMEOUT_SECONDS=
INTERNAL_READ_MAX_RETRIES=
CONTENT_HUB_APPROVED_STORAGE_HOSTS=[]

# Installed protected vault/resolver factories, not arbitrary module names.
META_MCP_BASE_URL=
META_CREDENTIAL_RESOLVER_FACTORY=
META_TOKEN_VAULT_FACTORY=
META_LIVE_WRITES_ENABLED=false

# Concrete hosted OpenAI Responses connection, disabled until configured/reviewed.
OPENAI_ENABLED=false
OPENAI_API_KEY=
OPENAI_MODEL=
OPENAI_REASONING_EFFORT=
LLM_INPUT_COST_CENTIMES_PER_MILLION_TOKENS=
LLM_OUTPUT_COST_CENTIMES_PER_MILLION_TOKENS=
LLM_COST_TARIFF_VERSION=
```

The four service origins need real contract-compatible endpoints and a service identity. Empty timeout/retry settings also need explicit operating values. Their required response paths/shapes are in the existing P06 adapters and learning guide. Docker does not create those external business systems. `localhost` inside a container refers to that container; supply reachable DNS/network addresses.

The normal app now installs the authoritative product context loader when all four adapters are configured. It installs a real Meta read gateway when the MCP origin and installed resolver factory are configured. `META_TOKEN_VAULT_FACTORY=module:callable` must return the protected `EnvelopeTokenVault`; no test/plaintext vault fallback is installed. Deployment-specific KMS/secret manager and resolver implementations still belong to that integration.

The OpenAI transport is now implemented and composed when `OPENAI_ENABLED=true` with a key, model and complete tariff. It uses the [official Responses API JSON format](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses), includes the existing application response schema in its prompt, validates through the existing graphs/Pydantic models, disables tools/storage, and respects configured deadlines/token/retry limits. JSON mode is not a claim of provider-enforced schema matching. No real model call has been executed here.

The two tariff values mean **MAD centimes per one million tokens**, not dollars. Input/output usage is charged against the configured tariff and rounded up once to integer centimes. Supply approved positive integers and a tariff version; there is no guessed currency conversion or copied pricing default. Returned cost is an estimate using that tariff, not a reconciled provider invoice. Keep these settings empty until approved. Known daily-cost concurrency/failed-attempt accounting findings D02/D03 still block paid-AI acceptance; configuring a provider does not close them.

For real identity, replace the isolated identity settings only with the existing platform's exact issuer/audience/HS256 key. Then obtain its bearer normally; the local helper deliberately stops minting tokens. The frontend additionally requires the real host login/session bridge.

After editing `.env`:

```bash
./scripts/dev-up.sh
./scripts/dev-status.sh
```

Credentials alone do not create seller-owned products, creatives, linked Meta accounts, campaigns or historical snapshots.

## Local assistant persistence and SSE

These commands mutate the local database. The approved local checks have executed successfully; they require no campaign publication. To reproduce the same scoped checks (creates another durable thread and keeps writes disabled):

```bash
python3 scripts/manual/curl_local_writes.py --disable-meta-writes \
  --output /tmp/marketing-ai-curl-local-writes.json
```

The equivalent manual requests follow:

```bash
THREAD_JSON=$(api -X POST "$API/api/v1/assistant/threads")
printf '%s\n' "$THREAD_JSON" | python3 -m json.tool
THREAD_ID=$(printf '%s' "$THREAD_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["thread_id"])')
api -i "$API/api/v1/assistant/threads/$THREAD_ID"
```

Fetch the actual campaign list before testing a successful campaign message. This read-only example selects the first returned campaign for inspection; review the displayed record. Do not reuse this selection automatically for publication or pause/resume:

```bash
CAMPAIGN_JSON=$(api --fail-with-body "$API/api/v1/campaigns?limit=20")
printf '%s\n' "$CAMPAIGN_JSON" | python3 -m json.tool
CAMPAIGN_ID=$(printf '%s' "$CAMPAIGN_JSON" | python3 -c '
import json, sys
body = json.load(sys.stdin)
if "items" not in body:
    sys.exit("Stop: campaign list request failed; inspect the response.")
items = body["items"]
print(items[0]["campaign_id"] if items else "")
')
if require_values THREAD_ID CAMPAIGN_ID; then
  MESSAGE_KEY=$(new_key)
  api -i -N -X POST "$API/api/v1/assistant/threads/$THREAD_ID/messages" \
    -H 'Content-Type: application/json' -H "Idempotency-Key: $MESSAGE_KEY" \
    --data "{\"intent\":\"explain_campaign\",\"text\":\"Explain this campaign\",\"campaign_id\":\"$CAMPAIGN_ID\"}"
fi
```

If `items` is empty, this block clears `CAMPAIGN_ID`, prints a stop message and sends no assistant request. Creating another thread or changing its UUID does not fill the campaign list. Successful populated messages require a real campaign first.

Inspect the `status`, `text`/`error` and `done` SSE events. HTTP 200 means a stream opened; success also requires a successful operation and `done`. A nonexistent campaign gives an error/FAILED operation, not a successful explanation. No free-form chat intent exists.

Copy the operation ID from `X-Assistant-Operation-ID` or the SSE event:

```bash
# Set OPERATION_ID to the value returned by your actual SSE request.
if require_values THREAD_ID OPERATION_ID; then
  api -i "$API/api/v1/assistant/threads/$THREAD_ID/operations/$OPERATION_ID"
fi
```

Other actual message shapes are `inspect_metrics`, `list_recommendations`, and `start_proposal`. Each requires the same thread and a distinct key for a distinct logical message. The first two require a real owned campaign:

```bash
if require_values THREAD_ID CAMPAIGN_ID DATE_START DATE_END; then
  metrics_message_key=$(new_key)
  api -i -N -X POST "$API/api/v1/assistant/threads/$THREAD_ID/messages" \
    -H 'Content-Type: application/json' -H "Idempotency-Key: $metrics_message_key" \
    --data "{\"intent\":\"inspect_metrics\",\"text\":\"Explain available metrics\",\"campaign_id\":\"$CAMPAIGN_ID\",\"date_start\":\"$DATE_START\",\"date_end\":\"$DATE_END\"}"
  RECOMMENDATIONS_MESSAGE_KEY=$(new_key)
  api -i -N -X POST "$API/api/v1/assistant/threads/$THREAD_ID/messages" \
    -H 'Content-Type: application/json' -H "Idempotency-Key: $RECOMMENDATIONS_MESSAGE_KEY" \
    --data "{\"intent\":\"list_recommendations\",\"text\":\"Show saved advice\",\"campaign_id\":\"$CAMPAIGN_ID\"}"
fi
```

The fourth intent, `start_proposal`, is a billed generation operation after provider admission. Its example appears in the proposal section after the required inputs and validation. It requires ads.manage as well as ads.read. No free-form LLM conversation route exists here.

## Meta connection and account reads

**Skip this section with the current configuration.** `./scripts/dev-status.sh` reports no `META_TOKEN_VAULT_FACTORY`, `META_MCP_BASE_URL` or `META_CREDENTIAL_RESOLVER_FACTORY`. Connection start needs the composed protected vault/state signer; account/insight reads need the gateway/resolver. Their current 503 responses describe these missing dependencies. Changing `SESSION_ID` or the bearer will not configure them.

After protected vault composition, OAuth state start is:

```bash
SESSION_ID=$(new_key)
api -i -X POST "$API/meta/connections/start" \
  -H 'Content-Type: application/json' \
  --data "{\"session_id\":\"$SESSION_ID\",\"scopes\":[\"ads_read\",\"ads_management\"]}"
api -i "$API/meta/connections"
api -i "$API/meta/connections/ad-accounts"
```

Start returns connection/state identifiers. **There is no public OAuth code-exchange callback/account-linking route in this backend.** A trusted external Meta OAuth handoff must call the existing completion use case after verifying session/state, exchanging the code and obtaining authorized accounts. Adding guessed app-ID or access-token environment entries does not implement this missing capability. Pending state alone is not a connected account.

Use real account/campaign references and reporting dates:

```bash
AD_ACCOUNT_ID=                       # e.g. the real act_… returned by account GET
EXTERNAL_CAMPAIGN_ID=
api -i "$API/meta/connections/ad-accounts/$AD_ACCOUNT_ID/campaigns/$EXTERNAL_CAMPAIGN_ID/insights?date_start=$DATE_START&date_end=$DATE_END"
```

The Meta insight adapter validates its provider date contract separately; choose the dates appropriate to its actual reporting response. Authorized account currency must be MAD. Disconnect revokes the local connection/protected credential:

```bash
CONNECTION_ID=
api -i -X DELETE "$API/meta/connections/$CONNECTION_ID"
```

A successful disconnect is 204 with no JSON body. Do not disconnect a connection used by your live campaigns for an exploratory check.

## Create proposals and request/decide approval

Get real seller-owned product/creative IDs from the platform; this backend has no catalog creation/list endpoint. A usable linked account and commerce service responses are prerequisites for both manual and AI drafts. Placeholder IDs deliberately do not bypass reference/stock/ownership policy.

```bash
# Set PRODUCT_ID and CREATIVE_ID from the actual seller-owned platform records.
# Set AD_ACCOUNT_ID from the actual authorized Meta account response.
# Set budget_centimes to an approved integer MAD budget in centimes.
# Leave these variables unset when their real values do not exist.
proposal_inputs_ready() {
  require_values PRODUCT_ID CREATIVE_ID AD_ACCOUNT_ID budget_centimes || return 1
  if [[ ! "$budget_centimes" =~ ^[1-9][0-9]*$ ]]; then
    printf 'Stop: budget_centimes must be a positive integer, without leading zeros.\n' >&2
    return 1
  fi
  python3 - "$PRODUCT_ID" "$CREATIVE_ID" <<'PY_INPUTS'
import sys
from uuid import UUID
try:
    for value in sys.argv[1:]:
        UUID(value)
except ValueError:
    sys.exit("Stop: product and creative IDs must be valid UUIDs from actual records.")
PY_INPUTS
}
if proposal_inputs_ready; then
  MANUAL_KEY=$(new_key)
  api -i -X POST "$API/api/v1/campaign-proposals" \
    -H 'Content-Type: application/json' -H "Idempotency-Key: $MANUAL_KEY" \
    --data "{\"product_id\":\"$PRODUCT_ID\",\"creative_id\":\"$CREATIVE_ID\",\"ad_account_id\":\"$AD_ACCOUNT_ID\",\"goal\":\"SALES\",\"budget_centimes\":$budget_centimes,\"instructions\":\"Reviewed manual proposal\"}"
fi
```

If any input is missing, the guard prints a stop message and sends no request. These checks catch local input mistakes; the backend still validates ownership, eligibility and the centrally configured budget policy. An unset budget in the original example produced `"daily_budget_centimes":,`, which is malformed JSON and correctly returned 422. Filling in random IDs would still fail resource/ownership checks.

The manual request uses `budget_centimes`/`goal`; the AI request uses `daily_budget_centimes`/`objective`. AI generation requires complete commerce, Meta references and explicitly enabled OpenAI key/model/tariff configuration. It is a billed operation after provider admission:

```bash
if proposal_inputs_ready; then
  GENERATE_KEY=$(new_key)
  api -i -X POST "$API/api/v1/campaign-proposals/generate" \
    -H 'Content-Type: application/json' -H "Idempotency-Key: $GENERATE_KEY" \
    --data "{\"product_id\":\"$PRODUCT_ID\",\"creative_id\":\"$CREATIVE_ID\",\"ad_account_id\":\"$AD_ACCOUNT_ID\",\"objective\":\"SALES\",\"daily_budget_centimes\":$budget_centimes,\"locations\":[\"MA\"],\"instructions\":\"Use authorized product facts\"}"
fi
```

The assistant `start_proposal` intent uses the same prerequisites, validated inputs and billed generation workflow:

```bash
if require_values THREAD_ID && proposal_inputs_ready; then
  PROPOSAL_MESSAGE_KEY=$(new_key)
  api -i -N -X POST "$API/api/v1/assistant/threads/$THREAD_ID/messages" \
    -H 'Content-Type: application/json' -H "Idempotency-Key: $PROPOSAL_MESSAGE_KEY" \
    --data "{\"intent\":\"start_proposal\",\"text\":\"Use authorized product facts\",\"proposal\":{\"product_id\":\"$PRODUCT_ID\",\"creative_id\":\"$CREATIVE_ID\",\"ad_account_id\":\"$AD_ACCOUNT_ID\",\"objective\":\"SALES\",\"daily_budget_centimes\":$budget_centimes,\"locations\":[\"MA\"]}}"
fi
```

Only `start_proposal` invokes proposal generation through this assistant. Repeating the same logical message uses the same key; do not generate a new key after an uncertain response.

Expect 201 creation or 200 replay for the same key/input. Do not automatically retry with new keys. Manual drafts do not contain generated `ai_proposal`; the current full approval/publish policy expects that structured proposal, so a manual draft's existence is not proof it is publishable.

```bash
DRAFT_ID=                           # Returned draft_id
api -i "$API/api/v1/campaign-proposals/$DRAFT_ID"
api -i "$API/api/v1/campaign-proposals?limit=20"
# For the next proposal page, add after=<last returned draft UUID>, not cursor.
api -i -X POST "$API/api/v1/campaign-proposals/$DRAFT_ID/approvals"
```

Review the full generated payload before approval. Supply an authorized approver bearer as `TOKEN` (local helper role `ads_approver` for isolated inspection; real identity for real data):

```bash
approval_id=                        # Returned approval_id
api -i -X POST "$API/api/v1/campaign-proposals/$DRAFT_ID/approvals/$approval_id/decision" \
  -H 'Content-Type: application/json' --data '{"decision":"APPROVE"}'
```

To test rejection, use a separate pending approval and `{"decision":"REJECT"}`; an already decided approval is immutable. Verify actor/status/hash/version/expiry in the response. Approval does not publish or activate a Meta campaign.

## Publication and pause/resume: live prerequisites

These operations are blocked until Meta credentials/connected MAD account, deterministic eligibility, exact approval, protected write control and outstanding backend financial/recovery findings are accepted. D01/D04 and scheduled reconciliation remain unresolved in the historical validation report. `META_LIVE_WRITES_ENABLED` remains false; this guide does not enable it or execute real writes.

When those prerequisites have been resolved and you explicitly authorize the live operation, use an ads.manage bearer:

```bash
PUBLISH_KEY=$(new_key)
api -i -X POST "$API/api/v1/campaign-proposals/$DRAFT_ID/publish" \
  -H "Idempotency-Key: $PUBLISH_KEY"
```

Publication creates initially PAUSED objects. Interpret returned execution status; 202/EXECUTING/RECONCILIATION_REQUIRED is not success. Keep the same key on replay, observe existing state and reconcile unknown outcomes before further writes. There is no public execution/reconciliation/history endpoint to invent.

```bash
api -i "$API/api/v1/campaigns?limit=20"
CAMPAIGN_ID=                        # Actual returned campaign_id
api -i "$API/api/v1/campaigns/$CAMPAIGN_ID"
PAUSE_KEY=$(new_key)
api -i -X POST "$API/api/v1/campaigns/$CAMPAIGN_ID/pause" \
  -H "Idempotency-Key: $PAUSE_KEY"
RESUME_KEY=$(new_key)
api -i -X POST "$API/api/v1/campaigns/$CAMPAIGN_ID/resume" \
  -H "Idempotency-Key: $RESUME_KEY"
```

These POSTs have **no JSON body**. Resume can start ad spend. Response is `{action,changed,campaign}`; read business and external statuses separately and retain upstream uncertainty. Use the same key for retry of one logical action.

Supported list filters: `status`, `product_id`, `ad_account_id`, `created_from`, `created_to`, UUID `cursor`, `limit`. Creation bounds are timezone-aware instants with inclusive comparisons, not analytics half-open dates. No server search query exists.

## Analytics and advisory diagnosis

Real worker/provider/attributed Orders observations must exist. The current local performance and commerce snapshot tables are empty. Do not insert fake snapshots and call them real analytics.

```bash
api -i "$API/api/v1/analytics/campaigns?date_start=$DATE_START&date_end=$DATE_END&limit=20"
api -i "$API/api/v1/analytics/campaigns/$CAMPAIGN_ID?date_start=$DATE_START&date_end=$DATE_END"
api -i "$API/api/v1/analytics/campaigns/$CAMPAIGN_ID/daily?date_start=$DATE_START&date_end=$DATE_END&limit=20"
```

Analytics collection cursor is a UUID; daily cursor is an ISO date. Use the actual returned `next_cursor`. Collection does not accept product/account/status filters. Inspect availability/reasons, authoritative delivered ROAS, estimated contribution, provenance, version and observation dates. Unavailable is not zero; percent values are already percent; stored money is MAD centimes. Complete known-total verification requires actual attributed observations.

Explicit diagnosis is metered and needs ads.read + ads.manage:

```bash
ANALYZE_KEY=$(new_key)
api -i -X POST "$API/api/v1/campaigns/$CAMPAIGN_ID/analyze" \
  -H 'Content-Type: application/json' -H "Idempotency-Key: $ANALYZE_KEY" \
  --data "{\"date_start\":\"$DATE_START\",\"date_end\":\"$DATE_END\"}"
api -i "$API/api/v1/campaigns/$CAMPAIGN_ID/recommendations?limit=20"
```

201/200/202 may carry COMPLETED, INSUFFICIENT_DATA, FAILED or RUNNING. Inspect the state, not only the HTTP code. RUNNING can be observed via the per-campaign collection. There is no by-run/evidence-ID/Apply endpoint. Advice stays `executable:false`.

## Admin switch and notifications

Platform admin requires both a trusted `is_platform_admin` claim and ads.admin permission. A seller's ads_admin role alone is insufficient.

```bash
ADMIN_TOKEN="$(./scripts/dev-token.sh \
  --seller-id "$SELLER_ID" --user-id "$USER_ID" \
  --role ads_admin --expires-in 3600 --platform-admin)"
TOKEN=$ADMIN_TOKEN
api -i "$API/api/v1/admin/meta-write-control"
```

Disabling writes is a real versioned database mutation. Use the **current returned** version:

```bash
CONTROL_VERSION=
api -i -X PUT "$API/api/v1/admin/meta-write-control" \
  -H 'Content-Type: application/json' \
  --data "{\"disabled\":true,\"expected_version\":$CONTROL_VERSION}"
```

Do not set `disabled:false` as part of an exploratory curl check. Submitting the already current `disabled:true` state with the current version is a no-op and keeps the version unchanged. A mismatched version returns conflict, except a one-version-behind request matching the current state is accepted as replay. The global switch is separate from `META_LIVE_WRITES_ENABLED`; both gates must allow a real write, in addition to the domain policy.

```bash
api -i "$API/api/v1/notifications?limit=20"
NOTIFICATION_ID=                   # Actual returned notification_id
api -i -X POST "$API/api/v1/notifications/$NOTIFICATION_ID/read"
```

An empty feed has no valid notification to acknowledge. A 404 on an arbitrary UUID is not a successful acknowledgment.

## Read errors correctly

| Result                     | What to inspect                                                                       |
| -------------------------- | ------------------------------------------------------------------------------------- |
| 401 UNAUTHENTICATED        | Missing/expired token, exact issuer/audience/signature                                |
| 403 FORBIDDEN              | Role/permission, platform-admin claim or exact Origin                                 |
| 404 RESOURCE_NOT_FOUND     | Actual ID and token seller; foreign objects are hidden                                |
| 409 STATE_CONFLICT         | Version, immutable decision, key/input reuse or uncertain workflow                    |
| 422                        | Request fields/dates/budget or invalid generated output                               |
| 429                        | Request/daily AI/cost admission; keep the same logical key and observe limits         |
| 503 DEPENDENCY_UNAVAILABLE | `./scripts/dev-status.sh`; missing/unreachable DB/Redis/commerce/provider/vault       |
| 503 META_WRITES_DISABLED   | Explicit admin write barrier                                                          |
| 500 INTERNAL_ERROR         | Preserve request ID; actual backend defect, not fixed by choosing a random .env value |

To inspect infrastructure:

```bash
./scripts/dev-compose.sh ps --all
./scripts/dev-compose.sh exec -T app alembic current
./scripts/dev-compose.sh logs --tail=80 app worker beat
```

Do not post private `.env`, bearer tokens, OAuth state or raw provider logs. The canonical error body gives a safe `request_id`. An actual PostgreSQL stop/restore check now verified canonical 503 for readiness and authenticated campaign reads. With Redis stopped, readiness returns HTTP 200 with `status: degraded` and `background: unavailable`, while authenticated reads return canonical 503. Both dependencies were restored; subsequent readiness/reads and the actual worker probe succeeded. See the [live guide validation](qa/BACKEND_CURL_GUIDE_VALIDATION.md).

All 31 public operations are represented in this guide. [Actual curl results](qa/BACKEND_CURL_LOCAL_RESULTS.json) distinguish observed reads, missing resources and missing integrations. A complete populated journey remains blocked by external data/OAuth composition and the remaining documented application acceptance defects.
