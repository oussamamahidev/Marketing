# F01 learning guide — frontend foundation and Atlas Studio

Current F05 checkpoint (2026-10-12): this chapter retains its phase-specific contracts. Read [F05 acceptance and deployment](../../../docs/learning/F05-browser-acceptance-static-deployment.md) for final browser evidence, CSP/offline/navigation fixes, static hosting, the LIVE/SIMULATED/BLOCKED demo and remaining production gates. The original generic chat/save-then-generate/complete durable review assumptions are not restored.

## 1. What this phase accomplishes

F01 gives Maroc Affiliate a bootable browser application with a visual identity, routes, authenticated API boundary, reusable UI and actual connection/account reads. It also reads current campaign records. It does not complete proposal generation, approval, publication, analytics, the assistant or production hosting. The foundation permits those later features to share correct identity and transport behavior.

## 2. The business journey behind the screens

A seller prepares an advertising idea from an authorized product, stock and creative. Evidence supports a proposal; a human approves the exact material payload. Publication and subsequent activation are separate server-controlled operations. F01 prepares account/context readiness without submitting financial actions. Delivered orders remain the profitability authority; an attractive dashboard must not substitute Meta conversions or invented totals for delivered evidence.

## 3. Browser, host and backend responsibilities

The host platform already owns identity. The frontend asks its trusted bridge for the current session and bearer. The backend verifies the bearer, identifies the seller, checks permissions, admits requests through Redis and runs domain/application services. Commerce, Meta credentials and AI providers stay behind protected integrations. React does not sign identities, calculate approval hashes or decide stock/budget eligibility.

```mermaid
flowchart LR
    H[Trusted platform session] --> I[Identity store and epoch]
    I --> C[API client and isolated query cache]
    C --> A[Authorized backend API]
    A --> D[PostgreSQL and Redis]
    A --> P[Protected commerce / Meta adapters]
    C --> U[Validated Atlas Studio views]
```

## 4. How the application starts

`main.tsx` creates a runtime, applies self-hosted styling and mounts `App`. `runtime.ts` creates the identity store, QueryClient and API client together so they share one lifetime. `App.tsx` provides them through context and starts the host subscription. A missing bridge is a valid setup state, not a blank screen. Invalid public API configuration produces a useful setup error; unexpected render failures have a redacted error boundary.

## 5. Why React, TypeScript and Vite

React supplies component composition; TypeScript catches incompatible contracts and component usage before execution. Vite serves local modules and builds production assets. Strict checks include unchecked-index access and unused code. Runtime validation remains necessary because TypeScript types are erased and cannot guarantee that a real response contains a valid UUID, safe integer or expected status.

## 6. Feature ownership

`app/` owns composition and navigation. `features/auth`, `meta`, `campaigns` and `catalog` own their workflow contracts and screens. `shared/api` owns transport/schemas/errors, while `shared/ui` owns reusable presentation. This avoids copying authorization headers, error parsing or account logic into every screen. Settings and feature routes load through separate chunks so the first overview does not eagerly download every screen.

## 7. Identity is a changing context

`IdentityStore` tracks phase, session, expiration and an increasing epoch. A host notification immediately replaces the current identity with a checking state at a new epoch. It then asynchronously loads and validates the new session. Only a lookup for the current epoch may publish its result. Old lookups cannot restore a superseded seller, even if they finish later. Host sign-in/refresh callbacks also capture the epoch; an older refresh failure cannot clear a newer seller session.

## 8. Cache isolation is more than a seller ID

Query keys include seller, principal and epoch before the feature/resource/cursor. Two principals for the same seller can have different access. Token-authority or permission changes can invalidate a previously valid view. Runtime identity subscribers synchronously abort active transport and clear both query and mutation caches. The main outlet uses the epoch as a React key, which also removes old local forms/results. Clearing cache alone would not clear a component's `useState`.

## 9. Cancellation and stale responses

Abort signals reduce unnecessary work, but cannot undo a server commit and are not the only isolation protection. Every request captures its epoch and checks it after token acquisition, fetch and body read. A delayed old response is rejected even if the transport ignores abort. The client also races each asynchronous transport stage against its deadline, so an uncooperative token adapter cannot leave a request pending forever.

## 10. Permissions and role meaning

Viewer grants read; manager grants read/manage; approver grants read/approve; advertising admin grants the advertising capabilities. Explicit permissions can also be supplied by the trusted platform. The UI hides/gates unavailable operations, while the server independently authorizes each call. Platform control requires both `ads.admin` and the trusted platform-admin flag. A seller's advertising-admin role never establishes global administration.

## 11. Public configuration versus credentials

`VITE_API_BASE_URL` is a public API origin embedded in the build. It must contain no user/password, query, fragment or arbitrary path. Shared environments require HTTPS; local loopback may use HTTP. Vite variables are visible to every user. Bearer material comes from the host in memory, Meta credentials remain encrypted behind the backend vault, and internal service identities never enter this bundle.

## 12. What the API client does

`ApiClient.request` validates a relative path, captures identity, creates UUID request/correlation headers and obtains the current bearer. It sends cookies omitted, redirects rejected and cache disabled. JSON bodies receive their content type; DELETE without a body does not. A single deadline covers token lookup, fetch and body parsing. A 204 is validated as an empty result rather than parsed as JSON. All successful payloads pass the supplied Zod schema before reaching the UI.

## 13. Errors and recovery

Canonical backend errors contain code, message, broad validation details and request UUID. The frontend maps codes to reviewed display text instead of echoing arbitrary upstream messages. It preserves a safe support UUID. `body/invalid` is not an exact field path, so the UI does not pretend to know which input was rejected. Non-JSON proxies and browser network failures receive safe generic guidance. A 401 expires identity and clears sensitive state; a 403 indicates denied access. Network failure is not proof of expired identity.

## 14. Read retry versus mutation retry

TanStack Query may retry an eligible transient read once with a documented frontend delay. F05 sets networkMode to always for reads/mutations: offline requests fail visibly instead of remaining paused, and mutations are not queued for reconnection. Authentication, conflict, rate/cost and write-control rejection are not retried automatically. Mutations have retry disabled, with no offline replay queue. An interrupted write may have committed; a new request is not a recovery strategy. F01's disconnect therefore refreshes relevant reads after both success and failure. Transport deadline, cache freshness and retry timing are frontend operational settings, not copied business thresholds.

## 15. Schema and source drift

`docs/openapi.snapshot.json` records public schemas from the actual app factory without starting its lifespan/providers. `generated.ts` is produced by openapi-typescript. Runtime Zod schemas check incoming values and are checked against generated public types. `backend-contract.snapshot.json` also hashes relevant route/schema/security source because some runtime behavior is not represented by OpenAPI. `contracts:check` compares both snapshots and generated output. A failure asks for contract review, not Python changes to silence it.

## 16. Exact MAD arithmetic

Amounts are integer centimes. `parseBudget('50.01')` uses decimal text and BigInt to obtain 5001, without floating multiplication. More than two decimal places, exponent notation and unsafe integers are rejected. JSON parsing rejects integers that JavaScript cannot represent safely, before a rounded value reaches a schema. `formatMoney` separates integer and fraction with BigInt and uses Intl formatting parts. It never recomputes authoritative profitability or an approval payload.

## 17. Dates, locale and availability

Observed timestamps display in UTC. The default formatter follows the host locale when supplied; a local display preference can select English or French number/date formatting. Interface text is English and does not claim full translation coverage. Null financial metrics stay unavailable, estimated results carry a label, and statuses include their own namespace. Published local state is separate from observed provider ACTIVE or PAUSED state.

## 18. Why browser access needs a real check

Bearer requests with custom headers require browser CORS authorization when the API is cross-origin. A curl liveness success does not establish that authorization. Backend exact origins and allowed headers must match the running frontend. The client uses `credentials: 'omit'` and never strips Origin. The real backend also needs Redis admission for protected routes. Fixture browser checks exercise UI behavior but cannot prove the deployed CORS/vault/provider configuration.

## 19. Meta connections as the first usable workflow

Connection GETs use `/meta/connections`, without `/api/v1`. Summaries contain status, scopes and UTC timestamps. Authorized account reads return names, currencies and active state; they contain no connection relation, so the UI does not group accounts by connection. Non-MAD currency is shown as a blocker, with no conversion. Disconnect requires a dialog, sends exactly the documented DELETE and understands empty 204. A failed response still triggers a read because revocation may already be committed.

## 20. OAuth and selectors have real owners

POST/start returns UUID/state rather than a redirect URL. A genuine host session UUID, scopes and documented host completion handoff must exist before the app starts onboarding. Otherwise the screen explains the missing integration. Authorized product/creative selection similarly needs the optional host catalog interface. Product association, shape and media origin are checked, but eligibility remains a server decision. Missing bridges do not become sample products, developer JWTs or raw production-ID inputs.

## 21. The creative design in code

`styles.css` centralizes warm ivory, paper, forest, saffron and semantic states. Fraunces adds editorial hierarchy; Manrope keeps operational text readable. Original SVG linework gives the studio an identity without carrying business meaning. The overview has one principal setup/preparation action, with useful operational reads below it. No fake sales/spend totals make the page look busy. Selected variable fonts are self-hosted with OFL notices and resilient fallbacks.

## 22. Accessibility and local preferences

Native semantics, labelled form controls, table captions, a skip link and visible focus make the shell usable without a mouse. Radix dialogs trap focus and handle Escape; explicit return focus supports custom triggers. Navigation becomes a dialog on mobile, tables scroll within their own region and reduced motion disables animation. Only locale/density preferences enter localStorage. Identity, campaign inputs and account data remain outside persistent browser storage.

## 23. What verification found

Unit/component checks exercise state transitions, late responses, cache/mutation clearing, exact money, permission denial, missing integrations, canonical errors, 204 and uncertain disconnects. Built Chrome tests additionally caught a native-fetch receiver problem: calling stored browser fetch as an object method caused failure, while mocked fetch did not. A wrapper fixes it. Axe also identified two unnamed complementary landmarks; distinct labels fix their navigation ambiguity. Route splitting removed the initial large-entry-bundle warning. Final results are recorded separately in `frontend-readiness.md`; screenshots show the actual built UI, with fixture states labelled as such.

## 24. How to continue safely

Read `manual-verification.md` and follow the browser steps before calling live integration complete. The platform owner must implement identity, OAuth completion and authorized selectors; backend owners must provide exact CORS, admission and protected provider composition. Later phases add proposal/approval, reporting and assistant interfaces on this foundation, respecting unresolved backend acceptance gates. F01 engineering completion is useful progress, not proof of the entire live seller journey or production deployment.
