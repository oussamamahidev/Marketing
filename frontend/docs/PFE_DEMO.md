# PFE demonstration — Atlas Studio and honest evidence

Current audit: [release verdict and evidence](../../docs/verification/PRODUCTION_READINESS_REPORT.md). Show the distinct routes and their actual LIVE / SIMULATED / BLOCKED status. The 43 passing browser checks exercise fixtures and do not authorize production or real advertising writes.

Prepared 2026-10-12. Use three visible labels throughout: **LIVE / local**, **SIMULATED / isolated**, and **BLOCKED**. The actual product is Maroc Affiliate AI Marketing Assistant; Atlas Studio is its visual direction. This presentation does not claim a complete live advertising/financial journey or production release.

## 1. Product and boundaries — 30 seconds

Explain the seller journey: authorized commerce context → structured unpublished proposal → separate exact human review/approval → safe publication/recovery → sourced campaign reports and advisory recommendations. Delivered-order evidence is authoritative; Meta conversions are informational. Show the original [static design direction](../../docs/frontend/atlas-studio-concept.svg) as a concept, then an actual application screenshot. A concept is not a live screenshot.

## 2. LIVE / local — 60 seconds

Open the normal Docker frontend at `http://127.0.0.1:5173`. The recorded walkthrough used a short-lived local CLI identity through the real backend verifier and a session-only trusted-host adapter; it did not verify the platform's genuine login. Never show/copy the bearer or private environment in a presentation.

Show actual health/admitted seller lists, the empty campaign state, known-thread history and the real notification feed. Admin GET showed writes disabled; no toggle is performed. Show [live evidence](verification/f05-local-browser.json): approved browser Origin and safe request IDs, own thread creation/reload, existing foreign-thread 404 after switching isolated sellers, and viewer admin 403. These denials used an actual existing local resource, not a fabricated foreign-looking ID.

A supported `explain_campaign` request for a verified nonexistent campaign produced error SSE and a durable FAILED receipt. This proves error framing/persistence and isolation only. A successful explanation/metrics response is **BLOCKED** because there is no authorized local campaign. Creating a thread does not create a campaign. Empty analytics is not evidence of populated profitability.

Real captured images: [local assistant history](screenshots/f05-local-assistant-history.png) and [local admin read](screenshots/f05-local-admin-read.png). They show local verification identities and actual responses, not real provider activity.

## 3. SIMULATED / isolated — 90 seconds

Use only the separately built, intercepted test harness, clearly labeled as simulation. Do not install fixture identities or enable financial gates in the production entry. Use existing Playwright journeys/screenshots:

| Demonstration                               | What the fixture establishes                                                                                     | Actual render                                                                                                                  |
| ------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| Generate-first proposal and complete review | One AI creation, exact returned fields, no save-then-generate fiction                                            | [F02 review](screenshots/f02-desktop-review-fixture.png)                                                                       |
| Separate approval and paused publication    | Real contract version offsets, human confirmation, PUBLISHED distinct from ACTIVE                                | F02 isolated Chrome journeys                                                                                                   |
| Unknown/202/reconciliation outcome          | No optimistic success, automatic activation or fresh-key write retry                                             | F02/F03 isolated journeys                                                                                                      |
| Delivered-order versus Meta report          | Units, unknown/estimated values, source/completeness and date gaps, not a financial arithmetic acceptance oracle | [F03 report](screenshots/f03-desktop-report-fixture.png)                                                                       |
| Advisory-only assistant                     | Four intents, safe nested results, durable recovery, no approve/publish/chat tools/token animation               | [F04 workbench](screenshots/f04-desktop-assistant-fixture.png)                                                                 |
| Full review unavailable after reload        | Missing canonical fields stay blocked with readable warnings                                                     | [F05 desktop](screenshots/f05-desktop-blocked-review-fixture.png), [mobile](screenshots/f05-mobile-blocked-review-fixture.png) |

The final acceptance also walks every route with long labels and selected axe checks, handles adverse HTTP/offline states, clears in-flight former-seller output and tests keyboard/touch use. Automated green accessibility checks are not a complete accessibility certification.

## 4. Deployment architecture — 45 seconds

```mermaid
flowchart LR
  B[Browser + genuine trusted host session] --> T[Approved public TLS origin]
  T --> F[Separate static frontend digest]
  F --> A[Paired backend digest; Origin and bearer preserved]
  A --> D[PostgreSQL / Redis]
  A --> P[Protected commerce / Meta / LLM adapters]
```

Show the immutable asset/contract manifest, UI-only SPA fallback, API forwarding and non-buffered keyed SSE. Static Chrome/proxy probes use a synthetic read/SSE upstream, so they prove hosting behavior rather than real commerce/Meta integration. The owner manually promotes the same staging-tested **frontend/backend digest pair** after protected review; no release occurred here.

## 5. BLOCKED — 30 seconds

List genuine host/session/authorized selector integration, complete OAuth/account linking and external approvals, real provider credentials and accepted AI accounting, canonical full proposal/approval reads, real financial/stock/recovery acceptance, populated observations and diagnosis. Current image security still rejects three medium BusyBox findings; protected CI/staging/DR acceptance is absent. Existing backend deployment scripts are missing in this checkout. No frontend gate was weakened to make a demo work.

Use [the final scorecard](frontend-readiness.md) and [deployment/rollback guide](static-deployment.md) for ownership and evidence. Explain what the project demonstrates today and exactly which external/backend conditions must be satisfied next.

## Reproducible presentation checks

From `frontend/`, with the documented pinned tools and already configured local backend:

```bash
npx --yes npm@10.9.4 run build
npx --yes npm@10.9.4 run test:e2e
```

The browser script is an intentional local persistence check, not sign-in UI or a provider simulator:

```bash
node scripts/browser-live-local.mjs --create-local-thread
```

It retains local thread/failed read-operation records and performs no admin PUT, ad action or paid model request. Successful real campaign/provider demonstrations remain blocked; do not substitute the fixture presentation for them.
