# Trusted platform integration contract

The platform integration team owns this bridge. It is the frontend's proposed integration boundary, not an already implemented backend login API. The browser application does not verify or sign JWT claims; the backend independently verifies the supplied trusted bearer and scopes every resource.

## Identity adapter

Expose `window.marocAffiliateHost` before the frontend entry module executes. Implement the version-1 TypeScript interface in `src/features/auth/host.ts`:

| Member                     | Required behavior                                                                                                                                       |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `version: 1`               | Explicit protocol version; incompatible/missing adapter produces setup state                                                                            |
| `getSession()`             | Resolve current `HostSession` or `null`; use the actual authenticated platform identity                                                                 |
| `getAccessToken({signal})` | Resolve the actual API bearer through the host's protected memory/session integration; respect cancellation                                             |
| `subscribe(listener)`      | Notify synchronously whenever seller, principal, roles, permissions, session, authentication or token authority changes; return an unsubscribe function |
| `signIn?()`                | Delegate to the existing platform sign-in, then permit session reload                                                                                   |
| `signOut?()`               | End the host session; local frontend identity is cleared before this call                                                                               |
| `refresh?()`               | Delegate to supported platform refresh; no guessed backend route                                                                                        |

Session fields: required seller/principal UUIDs, `roles` and `permissions` arrays, and platform-admin boolean; optional genuine session UUID, display/seller names and locale. Known roles are `ads_viewer`, `ads_manager`, `ads_approver`, `ads_admin`; permissions are `ads.read`, `ads.manage`, `ads.approve`, `ads.admin`. Unknown identity data fails closed. The seller advertising-admin role does not establish `isPlatformAdmin`.

The host must publish a consistent session/token pair. Switch authority, then notify all subscribers in the same task. Consumers immediately increment the identity epoch and clear sensitive caches/forms, then asynchronously load the new session. Never return seller A's bearer for seller B's session. Token rotation affecting authority must emit an event too. Async host work must honor its abort signal and must never update UI after the corresponding identity has changed.

`locale` supplies default number/date formatting; local preferences may explicitly override it. Interface copy is currently English. No complete translation catalogue or Arabic interface is claimed.

No production sample bearer, signing secret or identity-minting helper is provided. Test adapters are intentionally confined to unit/browser test files. Never install these test adapters in the host.

## Meta authorization handoff

Connection summaries and authorized account reads require no OAuth bridge. New authorization additionally requires a real `sessionId` and `metaOAuth` with approved `scopes` plus `launchAuthorization({connectionId,state,signal})`.

The frontend calls the existing POST `/meta/connections/start` with the actual session UUID and scope list. It receives a connection UUID and signed state, then passes both directly to the trusted host handoff. **No redirect URL exists in this response.** The host owns the documented external authorization/callback/account-linking integration. It must bind the operation to the same identity/session, complete the actual backend lifecycle and return without claiming success prematurely.

The UI reports only that the handoff occurred; a refreshed connection read establishes the observed status. State remains ephemeral memory and never enters frontend logs, storage, URLs or UI. Missing scope/session/handoff integration produces an explanation rather than a guessed Meta link. The backend's callback/account-linking gap is tracked as G02.

## Product and creative selectors

Optional `catalog` implements `src/features/catalog/contracts.ts`:

- `approvedMediaOrigins`: exact HTTPS origins authorized by the platform; no credentials or wildcard origin.
- `listProducts({signal})`: seller-authorized product summaries containing product UUID, title, available units or null, margin string or null, and thumbnail URL or null.
- `listCreatives({productId,signal})`: creative UUID, matching product UUID, title, media URL or null and status.

The platform owns stock/margin freshness, authorization and metadata provenance. The frontend checks shape, safe integer stock, product association and exact allowed media origin. These checks do not establish advertising eligibility. The server must revalidate eligibility for any future financial workflow. Raw internal Catalog/Inventory/Orders/Content Hub URLs or service credentials must never be provided to the browser.

If an adapter is absent, selection is blocked with a useful integration explanation. No raw-ID entry substitutes for authorized production selection. Media errors fall back to a neutral placeholder; no invented product image is generated.

## Browser API access

`VITE_API_BASE_URL` is public, credential-free HTTPS origin (loopback HTTP is allowed locally). The backend must explicitly permit the precise frontend origin in `CORS_ALLOW_ORIGINS`. Requests use bearer headers and `credentials: 'omit'`; frontend code never changes the host's independent session transport.

The client sends the already allowed `Authorization`, `Content-Type` when needed, `X-Request-ID`, `X-Correlation-ID` and `Accept` headers. Meta DELETE/start endpoints have no idempotency-key contract. F02 generation/publication use the already allowed `Idempotency-Key` header; approval request/decision do not invent a key contract. Allowed CORS origins and protected Redis/database/provider configuration belong to the backend deployment owner. No proxy strips Origin to evade admission.

## F02 proposal context and readiness

The proposal wizard consumes the same seller-authorized catalog metadata; no additional host method or secret is required. Product/creative UUIDs and association must match the returned generation references before corresponding media is used. Switching identity clears unsaved input, full AI review, approval metadata and logical operation memory as well as requests/query caches.

The production runtime keeps paid generation and publication disabled in code. A host boolean, URL query, local preference or environment flag cannot supply missing canonical review or prove backend acceptance. Real provider/vault/context composition, durable proposal/approval reads and resolved G11 defects are required before a reviewed enablement change.

For the current local Docker stack, the browser's `http://127.0.0.1:5173` Origin is rejected with HTTP 403. The backend deployment owner must explicitly add the precise origin through its existing typed `CORS_ALLOW_ORIGINS` configuration when supplying real browser integration. F02 does not change protected `.env` values or weaken Origin admission. Curl without Origin does not prove browser admission.

## F03 authorized filters and monitoring gates

Campaign filter choices reuse the existing seller-authorized host product bridge and account API. Missing choices leave unfiltered reads available; arbitrary product/account names are never inferred from IDs. Reporting campaign choices come from an authorized current campaign page or its direct resource link. All report/filter keys and operation memory remain tied to seller/principal/epoch.

Real pause/resume and paid diagnosis default to unavailable in code, with no host/environment enable toggle. Identity changes abort former reads and clear logical operation state. CORS/real provider-context and backend financial/cost/recovery acceptance evidence remain prerequisites; local CLI empty responses do not prove actual browser/platform integration.
