# F04 learning guide — assistant, notifications and restricted administration

Current F05 checkpoint (2026-10-12): this chapter retains its phase-specific contracts. Read [F05 acceptance and deployment](F05-browser-acceptance-static-deployment.md) for final browser evidence, CSP/offline/navigation fixes, static hosting, the LIVE/SIMULATED/BLOCKED demo and remaining production gates. The original generic chat/save-then-generate/complete durable review assumptions are not restored.

Implemented and verified on 2026-10-12. This chapter explains the current frontend code and its actual backend contract. Read [F03](F03-campaigns-analytics-diagnosis.md) for metric semantics and [F02](F02-proposals-approvals-publication.md) for exact review and financial action gates.

## 1. What F04 delivers

Atlas Studio now has a focused assistant workbench, a real notification feed and a restricted global Meta write-control screen. The assistant supports exactly four intents. A thread stores messages and operation references; each message operation has a durable receipt independent of the browser stream. The UI shows escaped text and structured evidence rather than simulated typing.

F04 changes frontend code, tests and documentation. It does not change backend policy, business constants, migrations, provider composition or approval contracts. The shipped generation, diagnosis, publication and campaign-operation gates remain closed. A proposal received through the assistant is unpublished and still needs its separate review workflow.

## 2. Engineering success and live integration are separate

| Evidence                            | Current result                                                                     | What it proves                                                                                                                              |
| ----------------------------------- | ---------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| Unit/UI checks                      | 188 checks across 15 files passed                                                  | Request contracts, parsing, recovery, isolation and rendered behavior, including earlier phases                                             |
| Chrome journeys                     | 29 passed: F01 11, F02 5, F03 6, F04 7                                             | Built-app interaction with controlled test fixtures where needed                                                                            |
| Real Docker browser                 | Thread POST 201, known-thread GET/reload 200, notifications GET 200, admin GET 200 | These local persistence/read integrations work with an actual local bearer and no intercepted API                                           |
| Successful campaign-based SSE       | BLOCKED                                                                            | There is no authorized local campaign to explain or inspect                                                                                 |
| Provider-backed proposal generation | BLOCKED                                                                            | Real selectors/services/provider credentials and accepted cost controls are absent; production generation gate remains closed               |
| Real platform host session          | BLOCKED                                                                            | The browser check injected a local demonstration host for one session; it did not verify the platform's login/refresh/logout implementation |
| Production readiness                | BLOCKED                                                                            | Existing backend acceptance defects, full-review API gaps, real integrations and F05 acceptance remain outstanding                          |

The [local browser receipt](../../frontend/docs/verification/f04-local-browser-checks.json) contains request paths/statuses and a nonsecret integration inventory. One actual thread was retained. No real admin PUT, Meta mutation or paid model call was made. Synthetic campaign data exists only in tests and the separately built test harness.

## 3. File map and architectural responsibilities

| File under `frontend/`                                      | Responsibility                                                                                          |
| ----------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| `src/features/assistant/Assistant.tsx`                      | Intent rail, authorized context, thread transcript, composer and visible polling lifecycle              |
| `src/features/assistant/contracts.ts`                       | Exact input variants, thread/receipt/event schemas and intent-specific nested result validation         |
| `src/features/assistant/api.ts`                             | No-body creation, authorized thread read and matching durable operation read                            |
| `src/features/assistant/workspace.ts`                       | Immutable keyed attempts, stream state, recovery, memory recents and identity cleanup                   |
| `src/features/assistant/sse.ts`                             | Incremental bounded UTF-8/framing parser and duplicate-frame checks                                     |
| `src/features/assistant/policy.ts`                          | Central browser transport/resource safeguards; these are not business-policy defaults                   |
| `src/features/assistant/Results.tsx`, `StoredOperation.tsx` | Safe structured results and inspection of persisted operation IDs after reload                          |
| `src/features/notifications/`                               | Actual feed schemas, paging, visibility-aware reads, deliberate acknowledgment and observed-unread bell |
| `src/features/admin/Controls.tsx`                           | Two-part admin authority, authoritative GET, reviewed versioned PUT and conflict recovery               |
| `src/shared/api/client.ts`                                  | Common trusted origin, bearer, deadline, identity epoch, canonical errors and streaming POST transport  |
| `src/shared/ui/visibility.ts`                               | Subscription that tracks whether automatic reads should run                                             |
| `src/app/runtime.ts`, `App.tsx`, `Shell.tsx`                | Scoped workspace composition, cleanup, routes and shell notification bell                               |

The backend sources to trace are `api/v1/assistant.py`, `application/assistant/send_message.py`, `application/assistant/router.py`, `infrastructure/database/repositories/assistant.py`, the notification repository and migration `0011_create_audit_notifications.py`, and `application/admin/controls.py`.

## 4. The four intents and permission boundary

| Intent                 | Required input besides `intent`                         | Interpretation                                                                             | Permission                                             |
| ---------------------- | ------------------------------------------------------- | ------------------------------------------------------------------------------------------ | ------------------------------------------------------ |
| `explain_campaign`     | `text`, `campaign_id`                                   | Explain saved campaign state; current backend does not run arbitrary LLM chat              | `ads.read`                                             |
| `inspect_metrics`      | `text`, `campaign_id`, ordered `date_start`, `date_end` | Read persisted advertising/commerce analytics for this period                              | `ads.read`                                             |
| `list_recommendations` | `text`, `campaign_id`                                   | Summarize stored advisory runs; it does not trigger diagnosis                              | `ads.read`                                             |
| `start_proposal`       | `text`, `proposal`                                      | Generate an unpublished proposal using authorized inputs; text becomes seller instructions | `ads.read` and `ads.manage`, plus generation readiness |

There is no approve, publish, pause, resume or arbitrary tool intent. Backend authorization remains authoritative even when the UI hides an action. Every input variant is strict: the first and third reject dates/proposal, metrics reject proposal, and proposal rejects campaign/dates. Empty/whitespace-only text is rejected. The frontend does not copy the server's instruction-length or budget policy into a second set of business constants.

## 5. Exact request examples

These are illustrative JSON bodies. Replace every resource reference with an actual resource returned for the current seller; a thread ID is not a campaign ID.

```json
{
  "intent": "explain_campaign",
  "text": "Explain this campaign's saved state",
  "campaign_id": "<authorized-campaign-uuid>"
}
```

```json
{
  "intent": "inspect_metrics",
  "text": "Explain the available metrics and their limitations",
  "campaign_id": "<authorized-campaign-uuid>",
  "date_start": "2026-10-01",
  "date_end": "2026-10-12"
}
```

```json
{
  "intent": "list_recommendations",
  "text": "Show saved advisory runs",
  "campaign_id": "<authorized-campaign-uuid>"
}
```

```json
{
  "intent": "start_proposal",
  "text": "Use the authorized product facts and this approved creative",
  "proposal": {
    "product_id": "<authorized-product-uuid>",
    "creative_id": "<authorized-creative-uuid>",
    "ad_account_id": "<authorized-meta-account-id>",
    "objective": "SALES",
    "daily_budget_centimes": 10000,
    "locations": ["MA"]
  }
}
```

The example budget is an illustrative user input, not a new default or permission to spend. Money is a safe positive integer in centimes. Proposal objective uses the existing SALES/TRAFFIC/LEADS enum. `proposal.instructions`, `seller_id`, tools and model-selected actions do not belong in these bodies. The server owns eligibility, stock, margin, daily cost and configured limits.

## 6. Authorized context and dates

Campaign choices come from the actual authorized campaign collection, with a separate `campaign_cursor` for its pages. A linked campaign ID is read independently before sending. A missing/forbidden reference never becomes an invented campaign. Proposal choices reuse the browser-safe host Catalog selectors and backend Meta account read; inactive/non-MAD accounts cannot be selected. Creative-to-product association is checked. Missing selectors/accounts show the real prerequisite or dependency error.

Metrics reuse the F03 reporting picker. The UI's inclusive final date becomes the next UTC calendar date in the API's half-open interval `[date_start,date_end)`. A returned result must match the submitted campaign and both API dates. Its analytics link carries that same period; `previousUtcDay` converts the exclusive end back to the inclusive UI date. There is no local recomputation of delivered profitability or conversion of unknown metrics into zero.

## 7. Thread creation, known IDs and expiry

`POST /api/v1/assistant/threads` sends no JSON body. It returns `thread_id,created_at,expires_at` with HTTP 201. `GET /api/v1/assistant/threads/{thread_id}` returns `{thread,messages}`. Each saved message has its own `message_id`, `operation_id`, `role`, `text` and `created_at`.

The browser prevents duplicate concurrent creation clicks, but creation has no idempotency contract. A lost create response cannot establish the new ID; do not claim a listing/recovery endpoint that does not exist. The thread header displays returned expiry in UTC. Local expiry disables sending; server 404/expiry remains authoritative and does not disclose another tenant's existence.

The sidebar says **Local recents**: known IDs in this tab's memory, bounded and cleared on reload or identity change. It is not complete durable history. Deep links still fetch server authorization. There are no thread list, rename or delete routes.

## 8. One immutable message and one stable key

The workspace validates and copies the command, freezes its proposal/locations if present, and assigns one random UUID `Idempotency-Key`. The attempt retains that exact body/key in memory. An unresolved working/pending/unknown attempt blocks sending a distinct message in the same thread.

The backend's `SendMessage.prepare` authorizes the intent, hashes the thread ID plus canonical command, and reserves/commits a seller-scoped receipt before dispatch. A matching repeated key returns the existing operation; a reused key with different material input conflicts. An existing RUNNING operation is observed, never automatically redispatched by the backend. Its inner proposal generation receives an operation-derived key. This is why an explicit replay must preserve the original body and key.

F04 does not automatically retry a message. After reload, the browser has saved operation IDs from history but no original request/key; it can inspect durable receipts, not pretend it retained replay authority or regenerate a fresh key for unfinished work.

## 9. POST transport and response headers

The transport is `fetch` POST to `/api/v1/assistant/threads/{thread_id}/messages`, with:

```text
Authorization: Bearer <private-host-token>
Content-Type: application/json
Accept: text/event-stream
Idempotency-Key: <stable-attempt-uuid>
X-Request-ID: <request-uuid>
X-Correlation-ID: <request-uuid>
```

It uses the same validated API origin, session epoch and abort registry as ordinary requests. Cookies are omitted and redirects are rejected. Tokens are obtained through the trusted host adapter, never placed in URLs, browser storage or user input controls. `X-Assistant-Operation-ID` is captured as soon as response headers arrive, before reading the body. CORS must expose it for a cross-origin browser; backend local CORS now does so.

A canonical non-success HTTP response is decoded as an API error. Successful responses require `text/event-stream` and a readable body. Native EventSource cannot express this keyed POST body contract and is not used. The transport does not repeatedly POST to emulate token delivery.

## 10. Incremental SSE framing

A network chunk is not an event: it can split a Unicode character, newline or JSON token, or contain several complete events. `SseParser` uses fatal incremental UTF-8 decoding, accepts LF, CR and CRLF including a CRLF split across chunks, skips comment lines and joins multiline `data:` fields with newline. Empty lines end frames; only a complete frame is dispatched.

```text
: heartbeat comment
id: <operation_id>:0
event: status
data: {"type":"status","operation_id":"...","request_id":"...","data":{"status":"RUNNING"}}

```

The example uses abbreviated IDs for explanation; real UUIDs must validate. `retry:` does not start a resend loop. An incomplete final frame is discarded at EOF, and the operation goes through recovery instead of treating partial JSON as success. Decoder or framing failure is a transport observation, not proof of server failure.

## 11. Frontend parser and recovery safeguards

These settings are centralized in `assistant/policy.ts`. They limit browser resource use and automatic observation; they do not replace values in backend `BUSINESS_CONSTANTS.md` or disable approval policy.

| Frontend setting    | Value      | Purpose                                                                   |
| ------------------- | ---------- | ------------------------------------------------------------------------- |
| `deadlineMs`        | 360,000 ms | Entire browser streaming request lifetime, including token lookup/reading |
| `maxFrameChars`     | 65,536     | Bound decoded frame/line accumulation                                     |
| `maxStreamChars`    | 1,048,576  | Bound total decoded stream text                                           |
| `maxFrames`         | 1,024      | Bound complete frame processing, including repeated frames                |
| `pollIntervalMs`    | 5,000 ms   | Space visible durable GET observations                                    |
| `maxAutomaticPolls` | 12         | Stop automatic observation after a bounded recovery window                |
| `maxLocalRecents`   | 12         | Bound tab-memory known thread references                                  |

The parser validates safe JSON integers and frame IDs. Invalid UTF-8, oversized input or unknown/malformed envelopes causes recovery when an operation ID is known. The deadline applies even to a transport/host that ignores abort. Hitting a bound never authorizes another message POST. The server separately enforces its configured stream lifetime, instruction length, AI limits and admission policy.

## 12. Events, IDs and duplicate display

Valid event kinds are `status`, `text`, `proposal_ready`, `recommendation_ready`, `error` and `done`. There is no `token` event. The backend normally waits for a completed application result; the UI shows working state without a fictional word-by-word animation.

Each frame's `id` must be `<operation_uuid>:<nonnegative-safe-sequence>`. Its prefix must match the envelope operation ID and captured header, and `event` must match `type`. Request IDs must be UUIDs; a nested error envelope must match its outer request ID. Identity epoch must still be current when bytes/results are applied.

The parser deduplicates complete frames by ID and their event/data signature. An identical repeated frame does not duplicate output. The same ID carrying changed data is invalid. It never guesses duplication from repeated text, which could be legitimate content. The workspace rejects additional semantic frames after a completed `done` boundary.

## 13. The two nested data levels

A result event has an outer streaming envelope and an inner application result:

```json
{
  "type": "recommendation_ready",
  "operation_id": "<operation-uuid>",
  "request_id": "<request-uuid>",
  "data": {
    "event": "recommendation_ready",
    "display": "These are advisory results.",
    "data": {
      "items": [
        { "run_id": "<run-uuid>", "status": "COMPLETED", "signal": null }
      ],
      "next_cursor": null
    },
    "executable": false,
    "approval_required": false
  }
}
```

`envelope.data.display` is escaped text. `envelope.data.data` is the intent-specific structured content. The frontend requires `executable:false`, the expected result event, and `approval_required:true` only for proposal generation. Campaign and metric results use their existing complete schemas, advice uses run/status/signal summaries, and proposal uses `draft_id,status,version,proposal`. Malformed nested content cannot become a completed result panel.

## 14. Stream state and recovery diagram

```mermaid
flowchart TD
  A[Validated immutable message and stable key] --> B[One POST; capture operation header]
  B --> C{Complete valid result and terminal done?}
  C -->|Yes| D[Show completed result or safe failure; refetch history]
  C -->|RUNNING done, EOF, timeout, abort or malformed stream| E{Known operation ID?}
  E -->|Yes| F[Authorized durable operation GET]
  E -->|No| G[Outcome unknown; block automatic resubmission]
  F --> H{Receipt status}
  H -->|COMPLETED| D
  H -->|FAILED| D
  H -->|RUNNING| I[Pending; bounded visible GET observations]
  I --> F
  F -->|Error or automatic budget exhausted| J[Pause automatic observation; allow deliberate status check]
  G -->|Explicit replay confirmation| K[Same immutable body and original key]
  K --> B
  B -->|Identity change or unmount| L[Abort listening; suppress late output]
```

`done.data` contains `status` and `poll_required`. RUNNING done, EOF without done, malformed frames or a browser timeout do not prove completion/failure. A terminal COMPLETED done requires validated result content and no error; FAILED requires a safe error. Otherwise the workspace keeps the attempt pending and observes the durable receipt.

## 15. Durable GET, stop listening and explicit replay

Recovery calls only `GET /api/v1/assistant/threads/{thread_id}/operations/{operation_id}`. A receipt must match the requested thread, operation and known intent. Its status/result/failure combination is validated: RUNNING has neither result nor failure, COMPLETED has a result and no failure, FAILED has a failure and no result. A receipt's HTTP 200 alone is not business success.

After a known-ID interruption, the visible active thread performs one immediate GET. RUNNING can then trigger bounded visible five-second observations. Recovery errors, including 429, pause automatic checks; no automatic message resubmission follows. Once completed/failed, thread history is refetched. A missing/expired resource also refreshes thread state.

**Stop listening** aborts the browser stream. The backend has already committed a receipt and can continue application work. It is not a cancellation button. Closing the route removes automatic polling/listening; no disconnected browser is required for server correctness.

With no operation ID, the attempt is outcome unknown. A reviewed explicit replay uses the exact retained command/key and lets existing backend idempotency decide the response. It does not assert that the first request failed. A fresh-key retry is not offered for this unknown message. Pre-admission HTTP 4xx without an operation ID is displayed as a request rejection; no background POST is retried.

## 16. Identity isolation, subscriptions and saved operations

Every cache key contains seller/principal/session epoch. Identity change aborts shared transport and clears query state, proposal/monitoring workspaces and assistant memory. The stream checks its original epoch plus attempt reference before accepting headers/chunks/results. Former-identity GETs cannot repopulate the current workspace. Component cleanup stops listening and removes visibility/timer subscriptions.

Saved user messages expose their actual operation IDs. **Inspect saved operation** performs a scoped durable GET when deliberately opened, including after reload. The original request body is not reconstructed from free text. A saved metrics/campaign/proposal receipt can supply its own validated resource data. Saved advice summaries may omit campaign ID, so after reload the UI shows those summaries without guessing a recommendations destination. The current tab's known advice command can supply that safe campaign link.

The implementation uses a memoized `useScope` tuple so query invalidation effects do not rerun merely because a new array reference was rendered. Recents, attempts and unsent composer state are cleared through identity/remount boundaries.

## 17. Result panels and action boundaries

Campaign output shows persisted local/external status and an allowlisted campaign link. Metrics reuse `AnalyticsSummary`: MAD centimes, ratios, already-scaled percents, unknown/estimated statuses, reasons, provenance and reporting period are preserved. Advice shows actual saved run summaries and, only with known campaign context, a link to its recommendation page.

Proposal output identifies an unpublished draft and displays its supplied AI content as advisory material. The link opens the real proposal route. It does not insert a review into F02's workspace, populate G04/G05 canonical approval metadata, enable an approval decision or publish. Reloading still requires the missing durable full-review contracts for that separate workflow.

All result text uses ordinary React text rendering. No HTML injection, model URL navigation, executable tool content or financial action is dispatched from the transcript. The selected XSS tests display an `<img ...>` string as visible text; no element/handler executes.

## 18. Notification feed, cursors and unread meaning

`GET /api/v1/notifications` accepts the actual optional UUID `cursor` and `unread_only`. The frontend lets the server choose its configured page size and renders `{items,next_cursor}`. Each record uses real `notification_id,kind,object_id,created_at,read_at,message` fields. An invalid cursor is blocked locally with a first-page recovery control. Switching unread-only resets the cursor.

The bell dot means unread records were observed in the fetched unread page. It is not an exact unread total or proof that an empty page means every notification was read. Feed counts say **notifications loaded in this page** and **unread in this page**. Timestamps provide UTC absolute time with machine-readable `dateTime`; kind icons supplement readable labels.

Mounting or viewing a record does not acknowledge it. **Mark read** or **Open related resource** intentionally sends no-body POST `/api/v1/notifications/{notification_id}/read`. The response must match the ID and have `read_at`; then scoped notification queries refetch authoritative state. Nothing is optimistically marked read. Opening uses the returned record's allowlisted target, whose destination performs its own authorization.

## 19. Verified notification object semantics

These mappings were checked against current SQL triggers and repository calls rather than inferred from the notification message.

| Kind                       | Actual object semantics                             | Safe frontend destination                              |
| -------------------------- | --------------------------------------------------- | ------------------------------------------------------ |
| `CONNECTION_EXPIRED`       | Connection UUID from notification repository        | `/connections`; no nonexistent connection-detail route |
| `PUBLICATION_SUCCEEDED`    | Draft UUID; backend campaign UUID aliases the draft | `/campaigns/{object_id}`                               |
| `PUBLICATION_FAILED`       | Draft UUID from execution notification trigger      | `/proposals/{object_id}`                               |
| `STOCK_RISK`               | Campaign UUID                                       | `/campaigns/{object_id}`                               |
| `RECOMMENDATION_AVAILABLE` | Campaign UUID from recommendation trigger           | `/campaigns/{object_id}`                               |
| `ADMIN_DISABLED_WRITES`    | May have no object target                           | No link and no seller admin-control request            |

A null object ID always has no target. Migration `0011_create_audit_notifications.py` uses `NEW.draft_id` for execution publication notifications and `NEW.campaign_id` for stock/recommendation records. Expiry/admin cases come from `NotificationRepository`. Notification text is never parsed as a URL. No notification detail endpoint, exact-count endpoint or push system is invented.

## 20. Visibility and shared admission budgets

Notification refresh uses a centralized 60-second **browser refresh cadence**, not a changed server rate-limit constant. TanStack Query shares identical unread queries between bell/feed; different filter/cursor pages have distinct scoped keys. Background interval refresh is disabled while hidden. Automatic assistant receipt checks run only for the visible active thread and stop at their bounded budget or a recovery error.

These modest reads still consume existing backend admission and can fail with 429 or dependency errors. The UI cannot increase backend quotas or fall back to invented local data. Read behavior follows the existing shared safe-error/retry policy; mutations have retry disabled. Leaving the page or changing identity cleans listeners/controllers/timers. Manual refresh is an intentional read, not an automatic write retry.

## 21. Restricted admin, version conflicts and settings

The host must indicate platform-admin authority **and** the identity must have `ads.admin`; a seller `ads_admin` role alone is insufficient. Both route/navigation gating and the control query enforce this distinction, with backend authorization final. Ordinary sellers make no global admin GET to discover a kill-switch banner; they receive actual notifications or safe `META_WRITES_DISABLED` failures.

`GET /api/v1/admin/meta-write-control` returns `{disabled,version,updated_at}`. The sober dialog captures the displayed version and proposed state. Explicit confirmation sends:

```json
{ "disabled": true, "expected_version": 7 }
```

That version is illustrative: always use the actual reviewed response. The PUT has no idempotency-key contract. There is no optimistic toggle or automatic PUT retry. HTTP 409 closes the old confirmation, performs GET and requires reviewing/confirming a fresh action. On transport uncertainty the UI reads current control; this shows current global state, not an invented receipt proving who changed it. Duplicate rapid confirmation is blocked while the PUT is in flight.

Enabling global writes only permits eligible admission through that barrier. It does not compose providers, override approval/stock/budget policy, activate a campaign or reopen closed frontend release gates. Real toggles are excluded from live/demo smoke checks. Tests intercept isolated state/version fixtures. There is no public audit/alert listing API, so no fictitious admin tables exist. Settings remain documented host/local preferences and connection links without a server-save claim.

## 22. Visual design and accessibility

The forest intent rail, warm paper transcript, serif headings and structured panels continue Atlas Studio. A geometric mark identifies assistant messages without implying a human agent or token animation. User input waiting for server history is explicitly labeled **request in this tab**; only returned records count as saved messages. Status text distinguishes sending, committed work, completion and uncertainty.

Mobile rearranges intent cards into a compact grid and stacks context/composer/results. Inputs/buttons remain keyboard accessible; paging/table regions do not expand the page. Dialogs use the existing focus-managed confirmation. Readable labels accompany icons/color, and reduced-motion settings are respected. Selected Chrome axe checks and desktop/mobile screenshots passed; this is not a complete screen-reader audit.

See [desktop fixture render](../../frontend/docs/screenshots/f04-desktop-assistant-fixture.png), [mobile fixture render](../../frontend/docs/screenshots/f04-mobile-assistant-fixture.png), and the [actual local empty-data render](../../frontend/docs/screenshots/f04-local-empty-assistant.png). Fixture screenshots demonstrate UI behavior and escaped text, not provider readiness.

## 23. Verification commands and manual walkthrough

Use the existing frontend environment. No new package was added for F04.

```bash
cd /home/oussama/Documents/marketing_ai/frontend
npm run lint
npm run format:check
npm run typecheck
npm run test:run
npm run contracts:check
npm run build
npm run test:e2e
```

`contracts:check` needs the backend `.venv` and verifies frozen source/OpenAPI/generated types without running providers. Build `dist` before browser checks; `test:e2e` additionally builds the separate fixture harness. Never deploy `dist-harness`. F04 added 66 checks and seven Chrome journeys. An earlier full-suite run under concurrent build/browser load hit one existing F02 selector wait; the unchanged complete suite rerun passed all 188. The parser/intent/recovery/admin checks themselves passed.

For the already configured local Docker stack, start/rebuild the frontend from the repository root:

```bash
env -u COMPOSE_FILE -u COMPOSE_PROJECT_NAME docker compose \
  --env-file .docker-local/compose.env -f docker-compose.local.yml \
  --profile frontend up -d --build --wait frontend
```

Open `http://127.0.0.1:5173`. Real authenticated pages require the documented host bridge. The recorded local verification used the existing container's short-lived local identity CLI and a session-only browser bridge; it did not add a browser login/token-entry feature. The Docker stack was left running after verification.

For manual curl, obtain a private valid bearer through your authorized identity tooling and use the following helper so the token is not placed in a URL:

```bash
API=http://127.0.0.1:8000
api() {
  printf 'header = "Authorization: Bearer %s"\n' "$TOKEN" |
    curl --silent --show-error --config - "$@"
}

# Deliberately creates one persisted thread; there is no JSON body.
THREAD_JSON=$(api -X POST "$API/api/v1/assistant/threads")
printf '%s\n' "$THREAD_JSON" | python3 -m json.tool
THREAD_ID=$(printf '%s' "$THREAD_JSON" |
  python3 -c 'import json,sys; print(json.load(sys.stdin)["thread_id"])')
api "$API/api/v1/assistant/threads/$THREAD_ID"
api "$API/api/v1/campaigns"
api "$API/api/v1/notifications?unread_only=true"
```

Only continue a campaign message when an actual authorized campaign exists. Save one body/key; do not substitute the thread UUID or leave variables empty:

```bash
: "${THREAD_ID:?Create or load a real thread first}"
: "${CAMPAIGN_ID:?Use an actual authorized campaign UUID}"
MESSAGE_KEY=$(cat /proc/sys/kernel/random/uuid)
python3 - "$CAMPAIGN_ID" > /tmp/assistant-message.json <<'JSON_BODY'
import json, sys
print(json.dumps({
    "intent": "explain_campaign",
    "text": "Explain this campaign's saved state",
    "campaign_id": sys.argv[1],
}))
JSON_BODY
api -i -N -X POST "$API/api/v1/assistant/threads/$THREAD_ID/messages" \
  -H 'Content-Type: application/json' -H 'Accept: text/event-stream' \
  -H "Idempotency-Key: $MESSAGE_KEY" \
  --data-binary @/tmp/assistant-message.json
```

Take the returned operation UUID from `X-Assistant-Operation-ID` or a validated event; inspect its receipt, then history:

```bash
: "${OPERATION_ID:?Use the actual returned operation UUID}"
api "$API/api/v1/assistant/threads/$THREAD_ID/operations/$OPERATION_ID"
api "$API/api/v1/assistant/threads/$THREAD_ID"
```

HTTP 200 opening SSE is not success: inspect result/error and `done`, or the durable receipt. A RUNNING receipt remains pending. Explicit replay, if needed, must reuse the saved JSON and original `MESSAGE_KEY`; do not regenerate them. For metrics, make a separate intentional operation with the exact metric body/real period. Avoid real proposal generation/admin changes until their prerequisites and intended impact are approved. Negative missing-resource SSE proves failure framing/persistence only, not a working campaign integration.

## 24. Debugging, remaining prerequisites and explanation checklist

| Symptom                                  | Meaning and useful next check                                                                           |
| ---------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| Setup view instead of seller pages       | No trusted host session; inspect the documented host bridge, not a fabricated token UI                  |
| No campaigns in picker                   | Actual authorized collection is empty or page/context unavailable; thread creation creates no campaign  |
| Meta accounts return 503                 | Protected gateway/vault/resolver/provider prerequisites are missing or unavailable                      |
| Proposal composer is gated               | Shipped generation readiness is closed; environment credentials do not override reviewed frontend gates |
| SSE 200 followed by error/done FAILED    | Transport opened successfully, application failed; use the safe failure code/receipt                    |
| Only operation header arrives            | Read the durable operation; do not resend with a fresh key                                              |
| No operation ID after network failure    | Outcome unknown; retain original immutable body/key for any explicit replay                             |
| Advice after reload has no resource link | Stored run summary does not expose campaign ID; no original command survives reload                     |
| Bell has a dot but no number             | Unread records observed; exact unread total is not exposed                                              |
| Admin 409                                | Another control version won or current state differs; GET and fresh confirmation required               |
| Seller admin sees restricted page        | Platform-admin flag and `ads.admin` are both required; seller role is insufficient                      |

Missing live prerequisites remain real Catalog/Inventory/Orders/Content Hub services and authorized host selectors; OpenAI key/model/MAD tariff and accepted cost accounting; protected Meta vault, credential resolver, bridge/account authorization and trusted OAuth handoff; populated campaign/analytics records; genuine platform host session; canonical full proposal/approval reads; and backend financial/stock/recovery acceptance. See [gap ownership](../../frontend/docs/backend-gaps.md) and [readiness](../../frontend/docs/frontend-readiness.md). F04 did not repair or waive those backend findings.

To explain the feature, trace one message from strict intent input to immutable key, committed server receipt, operation header, complete frame validation, nested result, terminal status and history refresh. Then explain why closing a stream cannot cancel committed work, why current global control is not a personal action receipt, why advice/proposals authorize no write, and why fixture success cannot establish live provider readiness.
