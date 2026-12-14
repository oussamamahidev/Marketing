# Review of the five frontend prompts

Reviewed on 2026-10-10 against the current `marketing_ai` checkout and the supplied `Maroc_Affiliate_Frontend_5_Complete_Prompts.md`.

## Verdict

**A good starting structure, but unsuitable to run unchanged against this backend.** Keep the five implementation stages, accessible React/TypeScript interface, backend authority, test isolation and explicit gap reporting. Replace the assumed workflows with the actual transport contracts and separate frontend implementation acceptance from live integration and production acceptance.

The biggest problem is internal inconsistency: the prompts correctly prohibit inventing endpoints, but their happy paths and PASS criteria require several endpoints or integrations that do not exist. An agent following them would either block unnecessarily, build misleading UI, or improvise unsafe backend behavior.

The attached document was reviewed as a candidate specification. It was **not** treated as an instruction to build the frontend. This review changes documentation only.

## Scope and evidence

The source inventory covered all 192 files under `src/`, excluding generated `__pycache__` files: 20,458 lines. All Python modules were included in the static responsibility/symbol review; the registered HTTP routes, public schemas, authorization/error handling and frontend-facing application workflows received detailed inspection. Configuration, AI contracts, persistence, integrations, workers, observability and recovery code were included in the whole-source scan. No existing frontend/package manifest was found in this checkout.

Static application construction with synthetic settings confirmed **31 registered HTTP operations**, including two health operations. This did not start the lifespan, connect to providers, or prove live integration. Existing backend validation records were read; their evidence is historical, not a new execution during this review. This is not a line-by-line behavioral certification or a production sign-off.

## Changes the prompts need

| Topic | Problem in the supplied prompts | Required correction |
|---|---|---|
| Readiness | “P00–P23 already implemented” implies a complete working product. | Inspect current source and validation records. Implementation presence is distinct from live acceptance. |
| Identity | Login/session/logout integration is assumed. | This checkout verifies bearer identity but exposes no login, refresh or current-session endpoint. Require a documented host identity bridge; show setup/sign-in-required states when absent. |
| Meta onboarding | Start is treated as OAuth redirect/callback/reconnect support. | Start returns `connection_id` and signed `state`, not an authorization URL. No public callback, account-link or reconnect route exists. Keep these dependent interactions blocked until a documented host/backend contract exists. |
| Product selection | Internal adapters can be mistaken for browser APIs. | Catalog, Inventory, Orders and Content Hub adapters are internal. Require authorized host selectors or a browser-safe backend contract; never expose service credentials. |
| AI creation | Save a draft, then generate on that draft. | `/generate` takes complete input and creates a **new** draft. It does not accept `draft_id`. A manually saved draft lacks the AI payload required by approval validation. |
| Editing | Autosave/material edits, approval invalidation and ETags are assumed. | No proposal update/delete/validate route or ETag contract exists. Changed inputs create a new proposal only after explicit confirmation. |
| Proposal review | GET is assumed to reload the AI proposal. | Proposal GET/list return base fields only. The AI JSON/metadata are returned by generation POST. A refresh cannot reconstruct a full review from GET. |
| Approval | An approval inbox, history and exact snapshot read are implied. | Only request and decision routes exist. `ApprovalOut` contains hash/version metadata, not the material snapshot. Durable independent review needs an additional approved read contract. Browser cache is not that contract. |
| Execution | Generic `SUCCEEDED` status and execution polling are proposed. | Execution success is `PUBLISHED`; draft, execution and campaign-business statuses are different enums. No execution GET route exists. Read the existing campaign/proposal resources to observe the state they actually expose. |
| Analytics | Account filters, seller totals and comparative KPIs are assumed. | Analytics collection supports dates/cursor/limit only. No server aggregate exists. Do not sum one page, average ratios or present missing values as zero. Render each metric's availability, estimate, unit and reason. |
| Assistant | Free-form chatbot, token streaming and thread list are implied. | There are four explicit intents. POST SSE sends status and completed results, not model tokens. Threads can be created and read by known ID; there is no thread-list route. |
| Notifications | Exact unread count and detail page are assumed. | List/mark-read exist; no unread-total or notification-detail endpoint. A dot or clearly labeled count of loaded unread items is honest. |
| Admin | Seller `ads_admin` can be confused with platform admin. | Control endpoints require **both** platform-admin identity and `ads.admin`. No public audit-list or alert endpoint exists. |
| Final acceptance | One gate mixes mock tests, a working UI and live financial workflows. | Report engineering, live integration and production readiness separately. Test fixtures do not prove real publication, OAuth or analytics. |

These corrections follow the [proposal routes](../../src/marketing_ai/api/v1/campaign_proposals.py), [proposal schemas](../../src/marketing_ai/api/schemas/campaign_proposals.py), [approval validation](../../src/marketing_ai/application/proposals/request_approval.py), [Meta routes](../../src/marketing_ai/api/v1/meta_connections.py), [analytics routes](../../src/marketing_ai/api/v1/analytics.py), [assistant transport](../../src/marketing_ai/api/v1/assistant.py), [notifications](../../src/marketing_ai/api/v1/notifications.py) and [admin controls](../../src/marketing_ai/api/v1/admin.py).

## Backend risks that affect frontend acceptance

The existing [real backend validation report](../qa/P00_P21_BACKEND_VALIDATION_REPORT.md) records publication failing **after external creation**, unresolved reconciliation, non-atomic AI cost admission, uncharged failed AI attempts, insufficient fresh stock validation, database-outage error classification and missing publication-failure metrics. Treat these as unresolved until a newer executed record demonstrates correction. A broad passing pytest run alone does not close these real acceptance defects.

Consequently, an HTTP 500 after publication must not be presented as proof that nothing was created. A timeout, lost response or browser abort also cannot justify a new publish request. Live financial controls must stay unavailable until the relevant backend defects and integration prerequisites have been resolved and validated. Frontend feature flags are a delivery precaution, not a backend security fix.

The standard application factory does not compose the protected Meta vault/gateway and AI provider/context dependencies merely because integration URLs are configured. The current [Celery composition](../../src/marketing_ai/workers/celery_app.py) schedules performance sync and assistant retention; reconciliation helpers existing in another module do not prove scheduled recovery. The [P23 validation record](../architecture/p23-validation.md) also leaves the overall production gate at FAIL despite successful isolated recovery tests. The frontend must preserve these distinctions.

## Recommended frontend approach

Use a `frontend/` Vite React/TypeScript application because no frontend currently exists here, unless a real host application is provided before implementation. Use typed API adapters, TanStack Query, accessible components, focused feature modules, Vitest/Testing Library/MSW and Playwright. Pin compatible supported tooling during implementation rather than hard-coding a stale version in this document.

Keep the dashboard operational: campaign lists, available analytics, advisory recommendations, connection status and notifications. Avoid invented seller-wide financial KPI cards. Make the assistant a contextual four-intent interface. Keep canonical review and explicit human decisions visibly distinct from AI advice. Prefer clear blocked states with a useful next step over dead buttons.

Use `fetch` and a streaming decoder for this backend's POST SSE because it requires a JSON body and bearer header; native EventSource's constructor does not provide those request controls. See [MDN EventSource](https://developer.mozilla.org/en-US/docs/Web/API/EventSource/EventSource) and [MDN readable streams](https://developer.mozilla.org/en-US/docs/Web/API/Streams_API/Using_readable_streams). Explicitly configure retry behavior for reads and mutations; library defaults are not a financial recovery policy. See [TanStack Query retries](https://tanstack.com/query/latest/docs/framework/react/guides/query-retries). Keep all protected credentials outside frontend environment variables: `VITE_*` values are exposed to client code. See [Vite environment documentation](https://vite.dev/guide/env-and-mode).

## Replacement

Use [the revised five complete prompts](Maroc_Affiliate_Frontend_5_Prompts_Reviewed.md). They include the shared safety brief, actual endpoint map, missing-contract register, corrected workflows, required verification and separate acceptance gates. Give the implementation agent that complete file, then run F01 through F05 sequentially. No frontend implementation was performed by this review.
