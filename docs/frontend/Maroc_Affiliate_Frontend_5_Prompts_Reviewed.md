# Maroc Affiliate frontend — five implementation prompts matched to the backend

Prepared on 2026-10-10; creative design direction added on 2026-10-11 at the owner’s request. This file replaces assumptions in the supplied five-prompt document; it does not declare the backend production-ready. See [the review](frontend-prompt-review.md) and the mandatory [Atlas Studio design brief](creative-design-direction.md).

## How to use this document

Give the coding agent this **complete file**, then ask it to implement F01, F02, F03, F04 and F05 sequentially. Every phase must follow the shared brief and contract appendix below. If copying one prompt into another session, include the shared brief and appendix or attach this file. Re-audit contracts at the start of each phase: source changes may resolve a gap or introduce a new one.

These are frontend implementation instructions for a later implementation task. No live provider writes, production deployment or backend feature changes are authorized merely by reading this document.

## Shared brief — mandatory in every phase

Act as a senior React/TypeScript engineer who understands approval-sensitive advertising workflows. Build a useful, accessible seller interface on the actual Maroc Affiliate backend. Keep the frontend maintainable and explainable for a PFE presentation. Extend prior phases instead of repeatedly replacing their foundations.

### Scope and source of truth

1. Read the repository's applicable `AGENTS.md`, `PROJECT_CONTEXT.md`, `BUSINESS_CONSTANTS.md`, architecture/learning documentation and current validation records. Inspect registered routes, schemas, dependencies and the application services behind each feature. Use OpenAPI when available, supplemented by source for runtime status codes, SSE, replay behavior and permissions.
2. Preserve the backend, migrations, approval rules, tenant scoping, protected vault, AI orchestration, audit, rate admission, idempotency, reconciliation and existing deployment gates. Implement in `frontend/` unless an existing host frontend is provided. Only add scoped frontend CI/static-hosting artifacts in F05; do not silently rewrite backend workflows or container images.
3. No browser-to-Meta or browser-to-LLM calls, token exchange, internal service credentials, database access, self-issued JWT, client approval signature, automatic budget adjustment or write-capable AI tool. Bearer identity comes from the trusted host integration. UI capability checks do not authorize requests.
4. Do not invent public endpoints from internal Python protocols. Track missing capabilities in `frontend/docs/backend-gaps.md`, with source evidence, user impact, owner and the exact required contract. Block only the dependent interaction; continue independent supported work. Do not turn a blocked integration into a simulated production success.
5. No business constants copied into component rules. There is no public effective-policy endpoint today. Validate input shape and units locally; use backend decisions for budget, stock, confidence, expiry, cost and admission. Any trusted host-supplied policy hints need a documented version/source and are still not authorization. Omit `limit` to use server pagination defaults where practical. Never place protected secrets in `VITE_*`, HTML, fixtures shipped in the production bundle or browser storage.
6. Use fixtures/MSW only in automated tests. A local backend simulator, if separately provided, is a explicitly labeled integration harness, not proof of real Meta/LLM/commerce operation. Do not fabricate cards, growth rates, seller totals or records in the application.

### Identity, API client and isolation

- Establish a documented `HostIdentityAdapter` that supplies current seller/principal, trusted bearer access, capabilities, identity-change events and supported refresh/logout actions. This is a frontend integration boundary, **not** a new backend endpoint. If the host contract is absent, implement setup/sign-in-required states and report live authentication BLOCKED. Do not add a password form pointing to a guessed route or generate developer tokens in the production UI.
- API requests use `Authorization: Bearer ...`; the current API is not cookie-authenticated. Use API `credentials: 'omit'`. The host may have its own independent session transport; do not change it. Keep bearer material in the adapter's permitted memory mechanism, outside URL, logs, localStorage and sessionStorage.
- Cache keys include seller, principal, identity epoch, resource ID and applicable filters/date range. On logout/identity change, stop streams/polling, abort reads, clear queries and mutation UI, discard old responses and sensitive in-memory forms/results. Guard asynchronous callbacks with the identity epoch so a late seller-A response cannot populate seller-B state. Client abort cannot undo an already committed mutation.
- One typed API client handles bearer injection, safe request/correlation IDs, content type, JSON and 204 responses, schema validation, canonical errors, network errors, abort and request deadlines. Store only safe support IDs in diagnostics; do not log bearer headers, OAuth state, seller instructions or raw AI/API payloads.
- Exact frontend Origin allowlisting is required. Backend CORS disallows credentials and exposes `X-Request-ID`, `X-Correlation-ID` and `X-Assistant-Operation-ID`. Inspect allowed headers before adding any. Empty `CORS_ALLOW_ORIGINS` rejects browser Origin requests; health success from curl does not prove browser access. Do not strip Origin at a proxy to bypass this control.
- Configure TanStack read retry centrally, with bounded behavior for eligible transient read failures. No automatic retries for mutations, assistant POST, authentication denials, validation/conflict errors or rate/cost rejection. No offline mutation replay. Poll only when necessary, visible and within a documented frontend refresh policy; authenticated polls also consume Redis admission.

### Financial mutations and truthfulness

- Stable `Idempotency-Key` per supported logical action, bound to identity, action, resource and immutable input. Double-clicks share the in-flight action. Different input requires a new explicitly initiated action/key. A client request fingerprint is bookkeeping, never the server approval hash.
- Never retry financial writes automatically. Timeout, disconnect, response parsing failure after send, abort or 5xx may leave an unknown outcome. Show an uncertain state and use available authoritative GETs. Do not send a new key, assume rollback, activate a campaign, or claim client-driven reconciliation. If state cannot be resolved, keep the action blocked and offer the request ID for support.
- A 200/201/202 response is not itself proof of the desired state: validate the returned status. `PUBLISHED` is distinct from `ACTIVE`; publication normally creates PAUSED external objects. Resume may start spending and requires explicit confirmation. No optimistic approval/publication/activation or automatic successor action.
- Current validation records contain unresolved publication/reconciliation, fresh-stock and AI cost-control defects. Keep real publication/pause/resume controls unavailable until relevant backend fixes and executed integration evidence are recorded. Gate paid AI generation/analysis against resolved admission/accounting and configured provider prerequisites. Build typed services and test their intended behavior without claiming that these gates fix server security. Do not test financial flows against live Meta merely because an account is called “test.”
- Render untrusted AI text as escaped text or sanitized Markdown without raw HTML. A conversational “yes” cannot approve or publish. Use only allowlisted application links derived from validated IDs, never arbitrary model-provided URLs/actions.

### Money, dates and UI quality

- MAD amounts are integer centimes. Parse budget text to integer centimes with exact decimal-string logic; reject excess fractional precision and unsafe integers. Do not use floating multiplication/`Math.round` to manufacture financial input. Reject unsafe JSON integer values or use a reviewed lossless parser; casting an already rounded number to BigInt does not repair it.
- Ratios may be decimal strings with exact numerator/denominator metadata. Format without silently changing meaning; percentage values are already percentages. Preserve `null`, per-metric status and reason. Never recompute authoritative profitability, approval hashes or policy decisions in React.
- Analytics date ranges are half-open UTC dates: start inclusive, end exclusive. Convert date-picker ranges using calendar-date logic, not local-midnight timestamps. Display this clearly. Other endpoints' date semantics must be checked independently.
- Build a calm B2B interface with readable typography, consistent spacing, semantic colors, clear labels, useful empty states and mobile navigation. Financial values deserve prominence; unavailable information deserves explanation. No chart filler or decorative KPI cards without a real source.
- Use semantic components, keyboard focus, accessible dialogs, reduced motion, visible errors and chart/table alternatives. Localize display through a small message/formatting layer, using the host's language/locale if supplied; do not assume an unprovided language or translation requirement.

### Mandatory creative direction — Atlas Studio

Read and implement [creative-design-direction.md](creative-design-direction.md). “Atlas Studio” is the visual direction, not a product rename. Retain Maroc Affiliate branding and actual API behavior.

- Warm ivory `#F7F4EB` canvas, paper `#FFFEFA` surfaces, forest `#163F35` navigation/actions, saffron `#F0B544` emphasis with dark ink, readable muted text and semantic status colors.
- Editorial Fraunces display typography with Manrope for readable body/forms/tables; verify font source/license and self-host the selected assets. Use tabular financial numerals and resilient fallbacks.
- Original, restrained SVG arch/diamond linework, generous whitespace, fine dividers and purposeful surface hierarchy. Decorations carry no business meaning.
- A distinctive studio hero and campaign wizard, report-style analytics, a contextual four-intent assistant and a deliberately sober approval/publication screen. Every route shares tokens but has a layout suited to its workflow.
- Creatively designed empty/setup/blocked states. No fake charts, totals, sample products or fabricated activity as visual filler.
- Responsive compositions, useful micro-interactions, accessible contrast, keyboard focus and reduced motion. Never animate financial success or fake streaming/progress.
- Centralize the palette/type/spacing/motion tokens in frontend theme code. These design values are not business constants. Use accessible component primitives, applying the defined visual identity throughout.

A polished implementation needs real desktop/mobile screenshots and an implemented design-system note. The supplied static concept is a visual reference, not a screenshot or proof of application functionality.

### Deliverables and acceptance in every phase

Maintain `frontend/docs/backend-contract-map.md`, `backend-gaps.md`, `frontend-readiness.md`, `manual-verification.md` and a phase learning note explaining the design, files, contracts, examples, failure recovery and how to verify it. Include exact scripts, executed results and limitations in the final report for each phase.

Report separate gates:

- **Engineering:** frontend lint/typecheck/tests/build and implemented UI behavior.
- **Live integration:** each workflow observed against the real configured backend/host, with safe evidence. Mark unsupported dependencies BLOCKED and actual defects FAIL.
- **Production readiness:** security/deployment/backend acceptance and externally required integrations. It cannot become PASS because mocked frontend tests passed.

An engineering PASS with explicitly blocked dependent workflows permits work on the next independent frontend phase. Never describe it as completion of the full live seller journey.

## Contract appendix — current HTTP surface

This is a reviewed starting map, not a substitute for re-reading current code. R = `ads.read`, M = `ads.manage`, A = `ads.approve`. Every seller resource is scoped by the verified bearer identity; do not send a body `seller_id` to select another tenant. All protected routes depend on configured Redis admission. API paths below are distinct from frontend navigation URLs.

### Health and Meta connections

| Method | API path | Permission | Contract |
|---|---|---|---|
| GET | `/health/live` | anonymous | `{"status":"alive"}`; proves liveness only. |
| GET | `/health/ready` | anonymous | `{"status":"ready"}` on successful DB readiness; not proof of every provider/worker. |
| GET | `/meta/connections` | R | Plain array of connection summaries: `connection_id,status,scopes,expires_at,created_at`. |
| POST | `/meta/connections/start` | M | Body `{session_id: UUID, scopes: string[]}` with nonempty scopes. 201 `{connection_id,state}`. No redirect URL. Host must supply authentic session binding and complete its documented lifecycle. |
| DELETE | `/meta/connections/{connection_id}` | M | No JSON body; 204, no response JSON. Local revocation can be committed before a later vault failure; refetch on uncertainty. |
| GET | `/meta/connections/ad-accounts` | R | Plain account array: `external_account_id,name,currency,is_active`. No connection ID in each account. Gateway composition required. |
| GET | `/meta/connections/ad-accounts/{external_account_id}/campaigns/{external_campaign_id}/insights` | R | Required `date_start,date_end`; provider insight shape from the gateway contract. Meta-only informational view, not commerce profitability. |

Meta routes do **not** have the `/api/v1` prefix. Do not infer account-to-connection mapping or an OAuth callback route. Do not display signed state to the user or put it in diagnostic logs.

### Proposals, approvals and publication

| Method | API path | Permission | Contract |
|---|---|---|---|
| POST | `/api/v1/campaign-proposals` | M | Manual input: `product_id,creative_id,ad_account_id,goal,budget_centimes,instructions`. Optional key. 201 create / 200 replay; base proposal only. |
| POST | `/api/v1/campaign-proposals/generate` | M | Full AI input: `product_id,creative_id,ad_account_id,objective,daily_budget_centimes,locations,instructions`. Objectives `SALES`, `TRAFFIC`, `LEADS`. Optional key; frontend supplies one. 201 create / 200 replay; **new draft**, plus full AI result. No `draft_id` input. |
| GET | `/api/v1/campaign-proposals` | R | Optional `after: UUID,limit`; plain array, no `next_cursor`. Use last ID as `after`; an empty next page establishes exhaustion. |
| GET | `/api/v1/campaign-proposals/{draft_id}` | R | Base proposal only; no persisted AI JSON in this response. |
| POST | `/api/v1/campaign-proposals/{draft_id}/approvals` | M | No JSON body or key contract. 201 create / 200 replay; `ApprovalOut`. Requires an AI proposal. |
| POST | `/api/v1/campaign-proposals/{draft_id}/approvals/{approval_id}/decision` | A | `{decision:"APPROVE"|"REJECT"}`; 200 `ApprovalOut`. No key header contract. |
| POST | `/api/v1/campaign-proposals/{draft_id}/publish` | M | Required key, no JSON body. 201 / 200 replay / 202 pending or uncertain; inspect `CampaignExecutionOut.status`. |

Base proposal: `draft_id,product_id,creative_id,ad_account_id,goal,budget_centimes,instructions,status,version,created_at,updated_at`.

AI generation adds `ai_proposal,ai_prompt_version,ai_model_version,ai_input_tokens,ai_output_tokens,ai_estimated_cost_centimes`. Validate AI JSON against current `ai/schemas.py`: objective, daily budget, currency MAD, targeting locations, creative ID, headline, primary text, call to action, explanation, evidence, prompt/model versions. The outer response identifies the product/account; do not invent those inside the AI object.

Approval: `approval_id,draft_id,proposal_version,payload_hash,status,requested_by,requested_at,expires_at,decided_by,decided_at`. It contains **no full approval snapshot**. Requesting approval increments draft version; the stored approval version precedes that increment. Decision increments it again. Do not implement naive `draft.version === approval.proposal_version` or guess ETags.

Execution: `execution_id,draft_id,approval_id,status,requested_at,updated_at` and nullable external campaign/ad-set/creative/ad IDs, `external_status,failure_code`. No execution GET endpoint exists. Campaign and draft GETs provide only their own published read fields; they are not a full execution history.

### Campaigns, analytics and recommendations

| Method | API path | Permission | Contract |
|---|---|---|---|
| GET | `/api/v1/campaigns` | R | Optional `status,product_id,ad_account_id,created_from,created_to,cursor:UUID,limit`; `{items,next_cursor}`. Created timestamps must be timezone-aware. No search parameter. |
| GET | `/api/v1/campaigns/{campaign_id}` | R | `CampaignOut`; the current campaign ID is the draft ID. |
| POST | `/api/v1/campaigns/{campaign_id}/pause` | M | Required key, no JSON body; 200/202 `{action:"PAUSE",changed,campaign}`. |
| POST | `/api/v1/campaigns/{campaign_id}/resume` | M | Same contract with `RESUME`; may cause spend. |
| GET | `/api/v1/analytics/campaigns` | R | Required `date_start,date_end`; optional UUID cursor/limit; `{items,next_cursor}`. No account/product/status filter. |
| GET | `/api/v1/analytics/campaigns/{campaign_id}` | R | Required dates; `AnalyticsOut`. |
| GET | `/api/v1/analytics/campaigns/{campaign_id}/daily` | R | Required dates; optional **date** cursor/limit; `{items,next_cursor}`. |
| POST | `/api/v1/campaigns/{campaign_id}/analyze` | R + M | Required key; `{date_start,date_end}`; 201 / 200 replay / 202 RUNNING, `AnalysisRunOut`. |
| GET | `/api/v1/campaigns/{campaign_id}/recommendations` | R | Optional UUID cursor/limit; `{items,next_cursor}`. No global recommendation list or by-run GET. |

`CampaignOut`: `campaign_id,product_id,ad_account_id,status,created_at,updated_at,external_campaign_id,external_status,failure_code,upstream_state_warning`. There is no budget, creative, approval history, execution history or last-sync timestamp in this shape. Obtain any enrichment through a separately confirmed authorized resource; do not add assumed fields.

Keep these three status types separate:

- Draft: `DRAFT, VALIDATED, PENDING_APPROVAL, APPROVED, REJECTED, EXECUTING, PUBLISHED, FAILED, RECONCILIATION_REQUIRED`.
- Execution: `PENDING, EXECUTING, PUBLISHED, FAILED, RECONCILIATION_REQUIRED`.
- Campaign business: `DRAFT, PENDING_APPROVAL, READY_TO_PUBLISH, PUBLISHING, PUBLISHED, PAUSED, ACTIVE, RECONCILIATION_REQUIRED, FAILED`.

`AnalyticsOut` has campaign/product IDs, date bounds, MAD currency, reporting/cohort/formula provenance, nullable spend/impressions/clicks/Meta purchases, commerce counts, `metrics`, day coverage, completeness/provisional flags, observation times and source/configuration/attribution versions, reporting timezones and period-alignment availability. Inspect `api/schemas/analytics.py` for all exact fields.

Each `MetricOut` is `{value:int|string|null,unit,status,reason,numerator?,denominator?}`. Status is `AVAILABLE`, `ESTIMATED` or `UNAVAILABLE`. Metrics are `meta_roas`, `delivered_order_roas`, `cost_per_delivered_order`, `cancellation_rate_pct`, `return_rate_pct`, `net_revenue_centimes`, `delivery_cost_centimes`, `cogs_centimes`, `estimated_contribution_centimes`, `breakeven_delivered_roas`. Commerce counts include placed, confirmed, shipped, delivered, cancelled, returned, pending, confirmation-eligible and delivery-attempted. A cumulative funnel is not automatically a mutually exclusive pie chart.

Provider reporting-day observations are authoritative; do not sum hourly cumulative snapshots. The range maximum resolves through `SYNC_BACKFILL_MAX_DAYS`, and retention through its named setting; there is no public policy endpoint. Explain rejected ranges through real server responses, not copied policy literals.

`AnalysisRunOut`: `run_id,campaign_id,status,requested_at,prompt_version,model_versions,evidence_digest,evidence_snapshot,diagnosis,executable:false`. Run statuses: `RUNNING,COMPLETED,INSUFFICIENT_DATA,FAILED`. Diagnosis schema in `ai/analysis_schemas.py` includes signal, summary, supporting evidence, likely causes, recommendations, confidence and caveats. Recommendations are advice, never executable browser instructions.

### Assistant, notifications and admin

| Method | API path | Permission | Contract |
|---|---|---|---|
| POST | `/api/v1/assistant/threads` | R | No JSON body; 201 `{thread_id,created_at,expires_at}`. |
| GET | `/api/v1/assistant/threads/{thread_id}` | R | `{thread,messages}`. Message: `message_id,role,text,created_at,operation_id`. |
| GET | `/api/v1/assistant/threads/{thread_id}/operations/{operation_id}` | R | Durable operation: `operation_id,thread_id,status,intent,result,failure_code,cost_allowance_centimes`. |
| POST | `/api/v1/assistant/threads/{thread_id}/messages` | R; start proposal also M | Required key; JSON intent input; POST SSE. See F04. |
| GET | `/api/v1/notifications` | R | Optional UUID cursor/limit/`unread_only`; `{items,next_cursor}`. |
| POST | `/api/v1/notifications/{notification_id}/read` | R | No JSON body; returned notification. |
| GET | `/api/v1/admin/meta-write-control` | platform admin + `ads.admin` | `{disabled,version,updated_at}`. |
| PUT | `/api/v1/admin/meta-write-control` | platform admin + `ads.admin` | `{disabled:boolean,expected_version:integer}`; authoritative control response, stale version may return 409. No idempotency-key contract. |

Notification: `notification_id,kind,object_id,created_at,read_at,message`. Kinds: `CONNECTION_EXPIRED,PUBLICATION_SUCCEEDED,PUBLICATION_FAILED,STOCK_RISK,RECOMMENDATION_AVAILABLE,ADMIN_DISABLED_WRITES`. There is no exact unread total, notification detail GET, browser push or WebSocket feed.

## Initial gap register to verify during implementation

| Gap | Needed for | Current safe outcome |
|---|---|---|
| G01: trusted host identity/session integration absent | Live sign-in/session controls and Meta session binding | Setup/sign-in-required view; no token minting. |
| G02: no public complete OAuth callback/account linking/reconnect contract | Complete Meta onboarding | Connection/account reads when composed; onboarding explanation rather than guessed redirect. |
| G03: no browser-safe product/stock/creative selectors | Valid campaign wizard inputs and product context | Authorized host bridge required; block selectors if absent. |
| G04: proposal GET omits full AI result | Review after refresh or another session | Base summary only; full review unavailable, not reconstructed. |
| G05: no approval snapshot GET/list/history | Independent approver inbox and durable exact review | No functional approval inbox; block approval decision when the canonical review cannot be established. |
| G06: no proposal edit/delete/validate endpoint | Autosave/material revision/stale edit demonstrations | Explicit new proposal instead of editing a persisted one. |
| G07: no execution GET or browser reconciliation endpoint | Full execution details and recovery history | Read available campaign/draft state; unresolved outcome stays uncertain. |
| G08: no analytics aggregate/effective public policy endpoint | Seller totals and live policy hints | Per-campaign metrics and server validation only. |
| G09: no thread listing/rename/delete, no free-chat/token contract | Durable conversation sidebar and general AI chatbot | Create/read known thread; four-intent assistant with completed-result SSE. |
| G10: no unread total, notification detail, audit/alert list | Exact badge and broad admin console | Feed/mark-read; restricted global write-control screen only. |
| G11: missing normal vault/gateway/provider composition and unresolved real acceptance defects | Provider-backed AI, writes and scheduled recovery | Typed UI can be tested; relevant live workflows and production readiness remain blocked. |

These are integration/product requirements for separate approval, **not permission to implement backend changes in the frontend task**.

## Error handling appendix

Canonical body:

```json
{
  "error": {
    "code": "VALIDATION_FAILED",
    "message": "Safe server message",
    "details": [{"location": "body", "reason": "invalid"}]
  },
  "request_id": "00000000-0000-4000-8000-000000000001"
}
```

Details identify broad location/reason, not guaranteed form-field paths. Internal `PolicyReasonCode` enums do not prove a rich HTTP policy-details contract. Show form-level errors when the transport cannot safely associate a field.

Handle actual code and HTTP status together: 400 invalid request, 401 unauthenticated, 403 forbidden, 404 not found, 405 unsupported method, 409 state conflict, 422 validation/invalid AI output/AI policy rejection, 429 rate or AI budget rejection, 502 invalid upstream response, 503 dependency unavailable or `META_WRITES_DISABLED`, 504 upstream timeout, 500 internal error. Handle non-JSON proxy errors safely. No `Retry-After` countdown is guaranteed by current responses. A seller cannot read platform admin state just to render a banner; use exposed notifications and `META_WRITES_DISABLED` responses.

## Official library references for the implementation agent

- [Vite environment values](https://vite.dev/guide/env-and-mode): frontend environment values are public bundle input, not a secret store.
- [TanStack Query retries](https://tanstack.com/query/latest/docs/framework/react/guides/query-retries): configure a deliberate read policy.
- [MDN EventSource](https://developer.mozilla.org/en-US/docs/Web/API/EventSource/EventSource) and [readable streams](https://developer.mozilla.org/en-US/docs/Web/API/Streams_API/Using_readable_streams): this authenticated POST stream requires fetch-based parsing.

---
## PROMPT F01 / 5 — Foundation, identity bridge, API contracts and connection reads

**Task:** Implement the frontend foundation in the real repository. Follow this document's shared brief, contract appendix and separate acceptance gates. Do not build a new backend or assume that P00–P23 implementation proves production readiness.

### Before coding

Read all frontend-relevant backend routes/schemas and `main.py`, identity dependencies, security headers/CORS, error handlers, numeric configuration and current validation reports. Find an existing host frontend if available; reuse its identity, router and visual conventions. Otherwise create `frontend/` with Vite, React and strict TypeScript, React Router, TanStack Query, Zod, React Hook Form, accessible headless primitives, Tailwind, Lucide, Vitest, Testing Library, MSW and Playwright. Choose compatible supported versions, pin the package manager/toolchain and commit one lockfile. Avoid extra state libraries until necessary.

Produce the initial contract map and gap register before implementing feature calls. Check all 31 operations against registered source and OpenAPI when available. Record runtime replay/status/permission differences that OpenAPI does not describe. Do not require a running provider stack to inspect source or implement independent foundation work.

### Implement

1. Feature structure: `src/app`, `src/shared/api`, `src/shared/ui`, `src/features/auth`, `meta`, `proposals`, `campaigns`, `analytics`, `assistant`, `notifications`, `admin`. Routes remain thin. Use a shared error boundary, API adapter layer, runtime validators and feature query hooks. Never expose server integration credentials.
2. Implement the host identity adapter and setup/sign-in-required states. Provide protected navigation and expiration handling. Map capabilities from the host contract; never treat merely decoding a JWT as server verification. Do not invent login/refresh/logout/session endpoints. Current seller and principal come from trusted identity, not an editable ID field.
3. Implement the centralized API/error client, safe IDs, 204 handling, explicit retry policy and identity-epoch cache/response isolation from the shared brief. Generate public schema types when feasible and keep manually validated contracts for under-specified responses/SSE. Add `contracts:check` to detect drift in the pinned frontend contract snapshot; do not change Python code to make the snapshot pass.
4. Implement the Atlas Studio design brief: warm paper canvas, forest navigation rail, original vector details, editorial typography and restrained saffron emphasis. Create central tokens and an accessible light theme; add dark theme only with equivalent readability and semantic clarity. Build `AppShell`, `PageHeader`, `StatusBadge`, `MoneyValue`, `MetricValue`, form primitives, designed skeleton/empty/error/permission states, accessible dialogs, responsive table/list and cursor navigation. Use status labels that include the namespace rather than one catch-all enum. Add `frontend/docs/design-system.md` with palette, type scale, spacing, contrast pairs and reusable component examples.
5. Frontend navigation: `/dashboard`, `/connections`, `/campaigns`, `/campaigns/new`, `/proposals/:draftId`, `/campaigns/:campaignId`, `/analytics`, `/assistant/:threadId?`, `/notifications`, `/settings`, restricted `/admin`. These are UI URLs. Omit a functional `/approvals` inbox until G05 is resolved; an explanatory unavailable view is acceptable. No enabled navigation that promises unsupported behavior.
6. `/connections`: real GET list/account reads; statuses/scopes/expiry, accessible account name, active state and MAD compatibility. Account currency mismatch is a visible blocker, not an FX conversion. Account responses cannot be grouped by connection without a documented relation. Preserve 404/no usable connection versus 503/missing gateway distinction.
7. Disconnect uses the existing DELETE and explicit confirmation; invalidate connection/account-dependent reads. Do not parse a 204 as JSON. If the response fails, refetch because local revocation may already have committed. Enable OAuth start only when a documented host completion contract and host session UUID are available. Never construct an OAuth URL from assumptions or call Meta from the browser.
8. Define host product/stock/creative selector interfaces with explicit ownership/media metadata contracts. Until implemented by an authorized host integration, show an actionable blocked state. Do not call internal adapters with a browser-held service identity or offer raw production IDs as a substitute for authorized selection.
9. Compose the overview with an editorial heading and wide forest campaign-studio panel, original geometric artwork, one principal creation/setup action and quieter operational sections. Dashboard initially shows supported navigation and connection/availability information, with designed empty/setup states. It must not display decorative sales/spend totals. Settings may show local display preferences labeled as local; no invented backend settings persistence. Include mobile drawer behavior from the first phase.

### Verification and documentation

Create noninteractive scripts: `lint`, `format:check`, `typecheck`, `test:run`, `test:e2e`, `build`, `contracts:check`. Test meaningful behavior: a late seller-A response/stream after a switch, expiration, forbidden navigation, missing host identity, CORS failure, 204 disconnect, canonical/non-JSON errors, currency mismatch and keyboard/mobile navigation. Test mocks stay outside production imports/build entrypoints.

Run install from the lockfile and the available scripts. When real host/backend access exists, perform read-only browser verification of identity, connection lists and CORS; otherwise mark those checks BLOCKED, with precise prerequisites. No test OAuth redirect can count as live completion when the callback contract is absent.

Deliver `frontend/README.md`, public-only `.env.example`, folder map, contract/gap/readiness/manual-verification documents and `docs/learning/F01-foundation.md`. Report touched files and exact commands/results. Engineering PASS requires a bootable accessible shell, isolation/error tests and build. Live auth/Meta completion may remain BLOCKED; do not collapse those into engineering failure or pretend they passed.

---

## PROMPT F02 / 5 — Correct proposal creation, full review and gated approval/publication

**Task:** Extend F01 with the actual proposal journey. Follow the shared brief and contract appendix. Treat financial safety and canonical review as prerequisites; do not repair backend defects in this phase.

### Inspect and plan

Read proposal routes/schemas, AI schemas/graph, request/decision approval services, material payload construction, publication service, execution enums, idempotency persistence and current real acceptance defects. Confirm G03–G07 and G11. Record which steps have a real UI contract, which can be implemented/tested but cannot safely be enabled live, and which need another backend/host contract.

### Implement the supported journey

1. Build an accessible wizard with account → authorized product/creative → objective/locations/budget/instructions → generate → review. Use server-supported objectives only. Default locations may follow the actual `MA` contract; do not invent age/interests/placements fields. Budget text uses exact centime parsing. Validate references/input shape and show actual backend errors; no copied business-budget or stock thresholds.
2. Keep unsaved input in identity-scoped memory. Show a dirty-state warning on navigation. There is **no persisted draft autosave or edit API**. Do not write input locally as an authoritative server draft. If optional local preferences are used, keep campaign payload and identity material out of them.
3. AI creation sends the full `GenerateAiCampaignProposalBody` to `/generate`, with one stable key. It **creates the saved AI draft**. Do not first POST a manual draft or send a `draft_id`. Use a pending message rather than invented progress percentages or fake graph stages. Aborting a request means stop waiting, not cancel server generation; no generation-status endpoint exists.
4. Manual draft creation may be a distinct optional surface using its own shape (`goal`, `budget_centimes`). Explain that the current approval service requires an AI payload, so this manual branch is not a completed publishable workflow. Do not advertise “generate on this saved draft.”
5. Validate and render the full AI result returned by generation: outer references/account, server daily budget/MAD, objective, targeting, copy, CTA, explanation/evidence and prompt/model version. Reconcile displayed values to server output; do not keep showing pre-generation input if it differs. Treat explanation as AI advice and do not label it audited financial truth.
6. GET/list proposal views show only base fields. Keep a same-session full generation result for presentation, scoped to identity, while explicitly documenting that GET cannot recover it. After refresh/opening another session, show “Full proposal review unavailable” and block dependent exact-review decisions. Do not silently rerun generation to reload content or use localStorage as a trusted canonical snapshot.
7. Changing inputs starts a **new proposal** only after user confirmation; prior draft/approval is not edited/deleted by that action. Do not imply approval invalidation has happened remotely. List proposals with their actual `after` pagination, not a fabricated envelope or total.

### Creative studio layout

Apply the design brief's numbered chapter rail, spacious central form, authorized product/creative selection panels and concise context summary. The stage rail describes the current input/review journey; it is not fictional graph execution progress. On mobile, compress the rail and make the summary a disclosure.

Render the generated copy/media as a clearly labeled ad concept beside the explanation/evidence, using only actual authorized media. Give review fields strong alignment and distinguish AI advice from server-sourced financial details. Missing media gets an intentional neutral placeholder. Approval/publication confirmations use a quieter paper summary: account, budget, version/hash/expiry and explicit decision remain prominent and unambiguous. Decoration never dominates a financial confirmation.

### Approval: implement services; enable only with adequate canonical review

- Keep request, decision and publication separate actions/screens. Request approval uses the actual no-body POST and its returned metadata. An `ads.manage` user cannot decide solely because they requested; decision needs `ads.approve`. Conversely do not invent a distinct-person rule the server does not enforce.
- An approve/reject screen must show the server-sourced material payload and associated approval version/hash/expiry, including full AI content and instructions. A limited same-session decision may use the complete fresh generation response plus the matching approval-request response, after refetching available draft fields and checking that no required review data is missing or inconsistent; the server still revalidates hash, version and expiry. Label this as same-session review. Today there is no independently retrievable approval snapshot/list and proposal GET omits AI JSON. Implement typed request/decision adapters and tests, but block decisions after refresh, identity change or loss of the full review data unless a documented canonical read contract is supplied. A cached generation response alone must not be presented as durable independent approval evidence.
- A limited same-session approval-request display can show metadata returned by the server, with its limitations; it is not a full inbox or history. Do not accept approval IDs from untrusted query text as proof of authority.
- Expiry countdown, if displayed from `expires_at`, is informational; server time/decision remains authoritative. Refresh available resources on conflicts; do not compare draft and approval versions for direct equality or implement unexposed ETags.

### Publication and recovery

Build a tested publication adapter/confirmation view, but keep real financial actions unavailable until G11 and canonical review requirements are closed with executed evidence. The confirmation uses server-sourced account/product/budget and explicit human intent. No automatic activation after success.

Publication sends the required stable key with **no body**, handles 201/200/202 and validates execution status. Only actual `PUBLISHED` can mean publication is confirmed; show external PAUSED separately. Any unexpected 5xx, timeout, loss of response or abort after send means unknown outcome. Read `/api/v1/campaigns/{draft_id}` and the base proposal GET to display the state available, without calling a guessed execution/reconcile endpoint. Bounded observation cannot manufacture reconciliation success. Refresh during an unknown action must not offer a fresh “Publish again” key; preserve an opaque nonsecret operation reference where allowed or refetch before enabling any future action.

### Verify and deliver

Test: direct generate creates one draft; manual creation is not generation; changed input creates a distinct intentional action; server output differs from form input; missing AI review after reload; decision capability denial; metadata version offsets; 409/422/429; malformed AI response; double-click same key; 202 pending; 500 after send/lost response; no automatic retry/new key; kill-switch error; identity change mid-generation; published-paused distinct from active. Use controlled test fixtures, never actual spending.

Run lint/format/typecheck/unit/build and applicable browser tests. If a composed local integration harness is provided, exercise only its isolated safe paths and label simulator versus live data. Document backend blocks instead of seeding production state or weakening server policy. Add `docs/learning/F02-proposals-approvals-publication.md` with a corrected sequence diagram and a manual verification guide.

Engineering PASS means correct supported UI/adapters, blocked states and tested recovery behavior. Full creation → independent approval → publication LIVE remains BLOCKED until the missing canonical reads, deployment composition and backend acceptance defects are resolved. No misleading full-journey PASS.

---

## PROMPT F03 / 5 — Campaign operations, truthful analytics and advisory diagnosis

**Task:** Extend F01/F02 with useful campaign monitoring. Follow the shared brief, per-metric units and actual filtering/pagination contracts. Do not invent a reporting API or financial formula.

### Campaign list and detail

- Implement `/campaigns` with real supported status/product/account/created-date filters, cursor pages and URL-persisted filter state. Use authorized product/account choices. Reset cursors on filter changes. Do not send a search query the server does not support; any current-page filtering must be visibly labeled as such.
- Render actual business status, creation/update time, account/product references and upstream warnings. No assumed creative/budget/execution-history fields in `CampaignOut`. A base proposal lookup can supply available proposal fields when permitted, but not AI/approval history. Prefer an honest ID label over a fabricated product/account name.
- Detail shows local business status and external status separately, `failure_code` and `UPSTREAM_STATE_UNCERTAIN` with safe guidance. “Last updated” is not “last provider sync.” Show provider observation freshness only where analytics supplies it.
- Build pause/resume adapters and explicit confirmations with required keys and no JSON body. Interpret `{changed,campaign}` and 200/202 without optimistic ACTIVE/PAUSED updates. Resume may start spend. Keep real controls gated by resolved backend/live prerequisites; tests use isolated fixtures. Uncertain responses refetch campaign state and block another write. A matching external-looking status alone must not erase a local reconciliation-required condition.

### Analytics

1. Implement campaign analytics index, per-campaign summary and daily view from the three real endpoints. Collection has only date/cursor/limit filters; choose a campaign through authorized campaign reads or link directly to its individual endpoint. Do not send account/product/status filters to analytics collection or silently load every page to simulate a server aggregate.
2. Date picker visibly defines UTC half-open ranges. If it displays an inclusive end date, convert to exclusive end with calendar-day arithmetic. Include a clear invalid-range state. Avoid hard-coded copied max-window/retention values; server validation or approved effective metadata controls admissibility.
3. Implement `MetricValue` for `AVAILABLE/ESTIMATED/UNAVAILABLE`, `null`, reason, unit and exact ratio metadata. Show available zero as zero and unavailable as unavailable. Label Meta ROAS/purchases informational, delivered-order ROAS authoritative and contribution **estimated contribution**, not accounting net profit. Never average ROAS/rate values or infer missing COGS/revenue.
4. Display completeness, provisional status, performance versus commerce observation times, reporting/cohort basis, source/configuration versions and period-alignment warnings in a concise explanation drawer. Do not claim present-time freshness from stale historical observations. Explain that delivery lags affect recognized results.
5. Add spend/impression/click and available profitability trends from **daily reporting responses**, with a date cursor separate from UUID cursors. Null periods create gaps, not zero bars. Show no trend for metrics whose units/data are unsuitable. Currency inputs/outputs remain MAD; no silent conversion.
6. Present available commerce counts as counts with their cohort explanation, not necessarily a mutually exclusive funnel distribution. Show cancellation/return denominators and insufficient confidence via the supplied metric reason. Do not substitute placed orders for delivered orders.
7. Use a chart library only where the data merits a chart. Every graph needs units, timezone/date context, clear tooltips, keyboard-accessible interpretation and a nearby table. Unknowns and estimates must be identifiable without color alone.
8. Dashboard summarizes available campaign rows and operational next steps. Seller-wide financial cards/comparisons require a real aggregate contract; omit them while G08 remains. If showing a count from one page, label it “shown” and never “all campaigns.”

### Visual reporting direction

Use an editorial report composition: a clear campaign/period heading, meaningful metric hierarchy, spacious plot area and a fine-rule table. Use distinct, labeled forest/purple/blue series when actual data permits. Place availability/estimate labels next to values and add a concise provenance disclosure. Keep chart surfaces visually quiet; use geometric artwork only for an honest empty state. Campaign tables prioritize readable names/IDs, local versus external status and scan-friendly alignment.

### Diagnosis and recommendations

- `/campaigns/:campaignId` can request analysis with explicit dates, required key and R+M permissions. No auto-analysis on page load/filter changes: this is a metered operation. Gate paid AI against composition and cost-control readiness; handle 201/200/202, invalid output, insufficient data, rate/cost denial and dependency failure.
- Read per-campaign recommendations through the paginated GET. No global feed or by-run GET is available. A RUNNING result can be observed through the existing collection; if a run is absent from the visible page, don't invent a status or polling URL.
- Render validated diagnosis/evidence, likely causes, confidence and caveats. Distinguish run `INSUFFICIENT_DATA`, FAILED and completed diagnosis states. Preserve `executable:false`. Do not turn suggested budgets or AI text into direct Meta actions; no “Apply recommendation” API exists.
- Evidence details come from the returned snapshot/diagnosis. Do not fetch a guessed evidence-ID endpoint or claim raw customer/order information is available. Linking to a new proposal is navigation requiring fresh selection/input/review, not mutation authorization.

### Verification and delivery

Test API filters and cursor reset, daily date cursor, UTC end conversion across timezone/DST conditions, nullable values versus true zeros, estimated contribution labels, already-percent rates, safe integer rejection, decimal ratios, chart gaps, stale/provisional observations, zero denominator reasons, no page-derived seller total, 403, seller switch while reads resolve, pause/resume ambiguity, metered-analysis key stability and advisory-only cards.

Run all relevant scripts and browser checks. When the real backend has no populated snapshots, record the empty-data check as live and the populated arithmetic journey as BLOCKED; fixtures only prove renderer behavior. Add `docs/learning/F03-campaigns-analytics-diagnosis.md`, API mapping, exact manual GET checks and readiness evidence. Engineering PASS requires sourced fields/units and safe actions; populated live analytics/diagnosis cannot pass without real observations.

---

## PROMPT F04 / 5 — Four-intent assistant, robust POST SSE, notifications and restricted admin

**Task:** Extend prior phases with the actual assistant and administrative surface. Follow the shared brief. Do not implement a generic tool-selecting chatbot or browser-controlled AI actions.

### Assistant UX and request contract

Offer these explicit intents, with context controls and human-readable descriptions:

| Intent | Required input | Restrictions |
|---|---|---|
| `explain_campaign` | nonempty `text`, authorized `campaign_id` | No dates/proposal. Current response explains persisted status, not arbitrary LLM chat. |
| `inspect_metrics` | nonempty `text`, campaign ID, ordered `date_start,date_end` | No proposal. Uses persisted analytics. |
| `list_recommendations` | nonempty `text`, campaign ID | No dates/proposal; returns advisory summaries. |
| `start_proposal` | nonempty `text`, `proposal` object | Also needs `ads.manage`; no campaign ID/dates. Text becomes seller instructions. Uses authorized selectors and the gated AI creation prerequisites. |

Proposal object: `product_id,creative_id,ad_account_id,objective,daily_budget_centimes,locations`. Do not include an extra instructions field or assistant-selected tool payload. No approve/publish/pause/resume intent exists. Long instruction limits remain server-controlled, not a copied UI constant.

Create a thread with no-body POST, load it by known ID, and show its messages/expiry. There is no thread-list/rename/delete route. An optional tab-local list of known IDs must be labeled local recents and cleared on identity change, never advertised as complete durable history. Deep links fetch authorized thread data and handle expiration/404 without leaking existence.

### Creative assistant workspace

Build a contextual workbench with four clearly labeled intent choices, campaign/period controls, a readable paper-like transcript and structured result panels. Let actual evidence and safe resource links create the visual hierarchy. A small geometric mark can identify assistant output, but content remains human-readable and safely rendered. Avoid fictional typing/token animation: show the actual operation's working, uncertain or completed state. The composer and its controls remain usable on mobile and by keyboard.

Notifications use a chronological feed with meaningful icons, a slim visual rail and readable timestamps. Admin control uses the design system's restrained high-impact confirmation treatment; do not make global financial control playful.

### SSE implementation

Use `fetch` POST with bearer, JSON body, `Accept: text/event-stream` and stable key. Do not use native EventSource, put bearer in a URL or repeatedly POST to simulate token streaming. Validate HTTP errors/content type before parsing.

Capture `X-Assistant-Operation-ID` as soon as headers arrive. Parse UTF-8 incrementally across arbitrary network chunks and CRLF/LF boundaries. Support comments and multiline `data:`; dispatch only complete frames. Validate the frame envelope and match operation ID, identity epoch and event type. Deduplicate display using the frame ID/operation rather than guessing from repeated text. Bound malformed input defensively through documented frontend parser settings, not a new backend business limit.

Expected framing:

```text
id: <operation_id>:<sequence>
event: status
data: {"type":"status","operation_id":"...","request_id":"...","data":{"status":"RUNNING"}}

```

Actual event kinds are `status`, `text`, `proposal_ready`, `recommendation_ready`, `error`, `done`. There is **no `token` event**. The stream normally waits for a completed application result; do not advertise word-by-word model generation. Result-event `data` contains the result object `{event,display,data,...}`: render `display` safely and decode its nested `data` by the known intent. Do not confuse the two nesting levels.

`done.data` includes status and `poll_required`. `done` with RUNNING, EOF without done or transport timeout is not proof of completion/failure. Recover through the durable GET `/threads/{thread_id}/operations/{operation_id}` and then refetch thread history as appropriate. Stop/close aborts the stream, **not committed server work**. Use “Stop listening” wording when that is the actual behavior.

When no operation ID was received, report outcome unknown; do not blindly create another message with a fresh key. Any explicit replay of the same immutable message must use the original key and be documented against existing idempotency behavior. No automatic retry/resubmit loop. Close subscriptions and suppress late output on identity change or unmount.

Proposal-ready links identify an unpublished draft. The result may contain its AI proposal, but it does not fill G04/G05 or authorize human approval. Recommendation-ready items contain run summaries; use the known campaign context for a real recommendations destination because those summaries may omit campaign ID. Never execute model text as navigation or an action.

### Notifications

Implement GET feed pagination/unread-only filtering and no-body POST mark-read. Use actual IDs/timestamps/messages with safe text, absolute-time access and kind icons. A bell dot can mean unread records were observed; an exact total is unavailable. A loaded-item count must say what it counts. No invented notification detail fetch/push system.

Verify object-ID semantics from current migrations/services before routing: publication notifications use draft/campaign ID; stock/recommendation notifications use campaign ID; expiry uses connection ID; admin-disabled writes may have no target. Allowlisted routes only, reauthorize on destination fetch. Mark-read only when intentionally opened/acknowledged, and refetch authoritative state. Poll visibility-aware within the shared admission budget; never use production fixtures to populate a quiet feed.

### Admin and settings

Only show `/admin` when host identity indicates platform admin **and** `ads.admin`; the backend remains authoritative. GET global write control; PUT `{disabled,expected_version}` with explicit high-impact confirmation and no optimistic toggle. A stale 409 requires GET and fresh confirmation, not automatic reapplication. Explain that enabling writes does not resolve provider/policy readiness or override per-action approval. Keep real toggles out of demo smoke runs; tests use isolated fixtures.

There is no audit/alert listing endpoint. Do not show invented admin tables or fetch guessed routes. Sellers do not call this admin endpoint to discover a kill-switch banner; handle their notifications and `META_WRITES_DISABLED` errors. Settings show only documented host context/local preferences and connection shortcuts; no server persistence claim without a contract.

### Verification and delivery

Test every intent's exact body constraints, permission denial, header-only operation recovery, fragmented/multiline/UTF-8 SSE, unknown/malformed events, duplicate frames, nested result objects, error envelope, RUNNING done, EOF, abort after commit, expired thread, seller switch midstream, escaped XSS text, no token assumptions and no financial action dispatched from chat. Test notification cursor/target semantics, no fake unread total, platform-admin flag distinction and stale control version confirmation.

Run scripts and browser checks. A real `explain_campaign`/`inspect_metrics` SSE against a known authorized campaign may prove that limited integration; it does not prove free-form AI or provider-backed proposal generation. Add `docs/learning/F04-assistant-notifications-admin.md` with request examples, stream lifecycle and recovery diagram. Report engineering and individual live integrations separately.

---

## PROMPT F05 / 5 — Browser acceptance, polish, static deployment and honest PFE demo

**Task:** Audit the frontend built by F01–F04. Fix frontend defects and refine usability without expanding backend scope or weakening existing gates. Follow this document's shared brief and preserve explicit blocked workflows.

### Product audit and polish

Walk every route with browser tools: permissions, loading/empty/error states, API calls, money/date labels, status namespaces, navigation, dialogs, responsive tables, charts, assistant lifecycle and identity changes. Remove dead controls, contradictory labels, production mocks, invented counts and stale optimistic financial states. Improve typography, layout, hierarchy and accessible interaction based on screenshots and observed behavior.

Inspect Atlas Studio consistency across all routes: real theme tokens, editorial titles, readable operational typography, intentional surface hierarchy, original SVG details and designed empty/blocked states. Capture actual desktop and mobile screenshots when browser tooling exists, including long labels and financial warnings. Compare them with the static concept as a direction, not a pixel-exact template. Refine layout to fit real content and avoid hiding essential review fields for visual symmetry.

Meet the applicable accessibility requirements with semantic HTML, keyboard-only flows, labels/described errors, focus restoration, visible contrast, adequate touch controls, reduced motion, status indicators beyond color and chart/table alternatives. Use automated checks and manual inspection; do not call automated green tests a complete accessibility certification. Measure bundle/performance and fix demonstrated problems. Avoid arbitrary rewrites or invented pass thresholds when no target has been agreed.

### Three verification tracks

1. **Frontend automated acceptance:** MSW fixtures exercise supported happy/error/uncertain states, isolation and missing-capability UI. Playwright tests use the real built frontend and a controlled test backend or MSW harness clearly labeled as such. No real Meta spend, no secret tokens in reports and no destructive shared database seeding. Test the corrected generate-first flow; do not preserve the original save-then-generate fictional journey.
2. **Real browser-to-backend verification:** use configured trusted host identity and exact CORS origin; observe health, authenticated lists, authorized resource reads, available analytics and a supported assistant intent. Verify a denied role/cross-seller read with approved isolated identities/data. Capture sanitized status/request-ID evidence. Empty data verifies an empty-state integration, not populated metrics. Provider-backed generation, canonical approval, publication, populated analytics or complete OAuth remain BLOCKED until prerequisites and backend defects are resolved. No pytest-only evidence as a substitute for a real browser walkthrough.
3. **Production readiness:** verify frontend configuration, artifact integrity, headers/proxy behavior, security scan and existing backend/hosted acceptance gates. Unresolved financial safety, provider composition, OAuth approval, protected CI or disaster-recovery requirements block production even when the frontend builds. Do not deploy merely to turn a BLOCKED line into PASS.

Required adverse cases: 401/403/404/409/422/429/non-JSON5xx; identity change with in-flight reads/streams; offline; lost mutation response; 202/reconciliation-required; local/remote status disagreement; unavailable canonical approval; mismatch currency; unavailable/estimated financial values; UTC dates; malformed/aborted SSE; no fake chat-token stream; notification partial pagination; seller-role versus platform-admin authorization; responsive keyboard use. Some defects need fixture coverage plus an explicit live block, not hazardous real reproduction.

### Static hosting and CI

- Establish exact commands using the pinned package manager/Node toolchain: clean lockfile install, `format:check`, `lint`, `typecheck`, `contracts:check`, `test:run`, `build`, and `test:e2e` against the built output with an isolated harness. Do not fabricate results for a command unavailable in the environment. Scope CI to frontend changes and preserve existing backend jobs/security gates.
- Produce a frontend static artifact or separate frontend image suitable for the approved Docker-host target. Do not replace the backend Dockerfile or assume its production Compose serves React. Document the trusted reverse-proxy/static-host contract, SPA fallback for UI routes only, immutable hashed assets and correct caching of HTML/config. API `/api/v1`, `/meta/connections` and health routes must reach the backend, not the SPA fallback.
- Prefer one public application origin with explicit backend Origin allowlisting; do not strip Origin to bypass CORS. API bearer stays client-to-backend, while TLS and frontend document CSP/headers are the static host/proxy's responsibility. Backend response headers do not automatically secure the HTML document. Disable proxy buffering for assistant SSE and document actual stream-duration/proxy compatibility. No secrets in build arguments/public runtime config.
- Preserve the owner's policy: GitHub protected environments, reviewer approval, **manual promotion of a staging-tested image digest to production**. A new frontend artifact must be immutable and its relationship to the backend digest recorded; do not silently promote a separately rebuilt UI with untested contracts. Record rollback pairing and retain existing release rejection on missing staging/security evidence. Prepare a reviewable deployment change; no actual production publish/promotion is authorized by this prompt.

### Required final artifacts

Finalize README with exact install/config/start/build/test commands and prerequisites; public `.env.example`; source/contract folder map; updated gap/readiness ledger; manual browser checklist with expected responses; troubleshooting for host identity, CORS/Redis dependency, missing gateway/provider, incomplete review and SSE disconnect; CI/static-host deployment/rollback guide. Complete learning documents F01–F05 explaining why contracts differ from the original prompt and linking real code examples.

Create `frontend/docs/PFE_DEMO.md` with a short presentation that distinguishes:

- **LIVE:** actual configured read/assistant/notification integrations with observed evidence.
- **SIMULATED:** isolated test-harness scenarios demonstrating intended generation/approval/publication/analytics UI.
- **BLOCKED:** missing host/backend contracts, unresolved real defects and external approvals.

Use real screenshots captured by tools and sanitized identities, or explicitly state screenshots unavailable. Do not make fake screenshots. Demonstrate delivered-order versus Meta metrics, advisory-only AI, approval separation, uncertain-write handling, identity isolation and the deployment architecture only to the extent actually supported/evidenced. Never claim a complete live financial journey from a simulated presentation.

### Final scorecard

For each feature, record implementation state, verification track, command/browser evidence and blocking dependency. Include foundation/auth, connection reads/full OAuth, authorized selectors, AI creation, full review after reload, independent human approval, safe publication/recovery, campaign reads/actions, populated analytics, diagnosis, four-intent assistant, notifications, global admin control, security, accessibility/responsiveness, CI/build and production readiness.

Use PASS / FAIL / BLOCKED with evidence. Run all relevant scripts once after final changes; repeat only when changes/failures justify it. An overall engineering PASS can coexist with blocked live workflows. State the remaining production gate explicitly. Do not assert “everything works,” “100% complete” or successful release without the actual evidence.
