# Frontend route audit

Root cause confirmed: the shared `IdentityGate` returned the same `SessionState` on every protected URL when `window.marocAffiliateHost` was missing. Distinct React feature components were already mapped correctly. `Shell` and its outlet were not the cause.

`src/features/auth/route-access.ts`, `src/features/auth/Gate.tsx` and `src/app/App.tsx` now preserve route-specific context, prerequisites and navigation while refusing protected data access without identity. This improves the blocked state; actual feature pages remain dependent on a trusted platform session.

## Route matrix

Paths below are browser routes, not API endpoints. All component paths are relative to `frontend/src/`.

| Browser path | Component | Distinct content / behavior |
|---|---|---|
| `/dashboard` | `app/Overview.tsx` | Workspace overview, selected campaign and honest page-level counts |
| `/connections` | `features/meta/Connections.tsx` | Connection state and authorized account/currency checks |
| `/campaigns` | `features/campaigns/Campaigns.tsx` | Seller campaigns, filters, pagination |
| `/campaigns/new` | `features/proposals/Wizard.tsx` | Account/product/creative preparation; management permission |
| `/campaigns/:campaignId` | `features/campaigns/Campaigns.tsx` | Individual campaign state and uncertainty |
| `/proposals` | `features/proposals/Proposals.tsx` | Saved draft collection |
| `/proposals/:draftId` | `features/proposals/Review.tsx` | Available material and explicit missing full review evidence |
| `/proposals/:draftId/approval` | `features/proposals/Review.tsx` | Approval evidence/privilege gate |
| `/proposals/:draftId/publication` | `features/proposals/Review.tsx` | Publication gate and execution uncertainty |
| `/analytics` | `features/analytics/Analytics.tsx` | UTC range and authorized campaign report selection |
| `/analytics/:campaignId` | `features/analytics/Analytics.tsx` | Daily series/table, provenance and exact metric units |
| `/assistant/:threadId?` | `features/assistant/Assistant.tsx` | Four intents, thread history, durable operation recovery |
| `/notifications` | `features/notifications/Notifications.tsx` | Unread filter, feed and explicit acknowledgment |
| `/settings` | `app/Settings.tsx` | Local preferences and platform setup guidance |
| `/admin` | `features/admin/Controls.tsx` | Platform-admin AND ads.admin gate, versioned control |
| Unknown URL | `app/Shell.tsx` NotFound | Real not-found view, no dashboard redirect |
| `/approvals` | Not implemented | No independent canonical review inbox contract; do not invent it |

## Proof and limitations

- [Before observations](evidence/frontend/routes-before.json), [before connections](evidence/frontend/before-connections.png), [before campaigns](evidence/frontend/before-campaigns.png).
- [After blocked views](evidence/frontend/routes-after-blocked.json), [after connections](evidence/frontend/after-connections.png), [after campaigns](evidence/frontend/after-campaigns.png).
- [Functional route requests](evidence/frontend/routes-functional.json) use a synthetic host and intercepted API fixtures against the built production frontend.
- [Browser log](evidence/current/frontend-browser.log): 43 passed. `frontend/tests/acceptance.spec.ts` checks meaningful content and API requests, direct URLs, reload, navigation/back/forward and unknown routes. Other browser suites exercise roles, identity switching, forms, SSE and analytics.

Manual check: run the built preview, visit connections/campaigns/analytics directly and reload. Without the host, each page must explain its own prerequisites and send no protected request. For real functional pages the platform owner must provide the genuine version-1 adapter described in `frontend/docs/host-integration.md`. Never insert a generated seller token into the normal frontend to claim production login works.
