# API / frontend traceability matrix

Starting surface: 31 HTTP operations. Source manifest and schemas: `frontend/docs/backend-contract.snapshot.json`, `frontend/docs/openapi.snapshot.json`; runtime nuances: [reviewed frontend contract map](../../frontend/docs/backend-contract-map.md). API source is `src/marketing_ai/api/v1/`; shared frontend transport is `frontend/src/shared/api/`. No new route is implied by this audit.

R = ads.read, M = ads.manage, A = ads.approve, X = platform admin AND ads.admin. All protected operations require valid trusted bearer and configured shared Redis admission; resource lookup is tenant scoped. D = PostgreSQL; C = authorized commerce/context; V = protected Meta vault; G = Meta gateway; L = metered AI. Tests mentioned below are isolated unless explicitly marked actual local HTTP.

| # | Method/path | Frontend feature | Permission | Request → success | Dependency / automated evidence | Live verdict |
|---|---|---|---|---|---|---|
| 1 | GET `/health/live` | Operational probe | Public | none → 200 health | App; API health tests | PASS local HTTP |
| 2 | GET `/health/ready` | Operational probe | Public | none → 200 or 503; inspect background state | D/Redis readiness; outage tests | PASS baseline and actual PostgreSQL outage |
| 3 | GET `/meta/connections` | Connections | R | none → 200 array | D; Meta API tests | PASS isolated empty HTTP |
| 4 | POST `/meta/connections/start` | Connections | M | session UUID, scopes → 201 state/connection ID | D/V/signing; lifecycle tests | BLOCKED complete OAuth |
| 5 | DELETE `/meta/connections/{connection_id}` | Connections | M | no body → 204 empty | D/V; revocation tests | BLOCKED real connection |
| 6 | GET `/meta/connections/ad-accounts` | Connections/wizard | R | none → 200 array | G/V; gateway contract tests | BLOCKED; actual local 503 |
| 7 | GET `/meta/connections/ad-accounts/{external_account_id}/campaigns/{external_campaign_id}/insights` | Meta insight adapter | R | date bounds → 200 insights | G/V; read contracts | BLOCKED real provider |
| 8 | POST `/api/v1/campaign-proposals` | Manual proposal adapter | M | references, goal, budget_centimes, instructions → 201/200 base draft | D/C; proposal API/SQL | BLOCKED real references |
| 9 | GET `/api/v1/campaign-proposals` | Proposals | R | after UUID, limit → 200 plain array | D; proposal API/SQL/browser | PASS isolated empty HTTP |
| 10 | GET `/api/v1/campaign-proposals/{draft_id}` | Review | R | UUID → 200 base draft | D; ownership/browser tests | BLOCKED real populated review |
| 11 | POST `/api/v1/campaign-proposals/generate` | Wizard | M | references, objective, daily_budget_centimes, locations, instructions; stable key → 201/200 new AI draft | D/C/L; graph/eval/fixture browser | BLOCKED cost/provider gates |
| 12 | POST `/api/v1/campaign-proposals/{draft_id}/approvals` | Review/approval | M | no body → 201/200 approval metadata | D/C; approval tests | BLOCKED canonical independent review |
| 13 | POST `/api/v1/campaign-proposals/{draft_id}/approvals/{approval_id}/decision` | Approval | A | APPROVE/REJECT → 200 metadata | D; role/hash/expiry tests | BLOCKED full review contract |
| 14 | POST `/api/v1/campaign-proposals/{draft_id}/publish` | Publication | M | no body, required stable key → 201/200/202 execution | D/C/G/V/control; SQL publication and resilience | BLOCKED real financial acceptance |
| 15 | GET `/api/v1/campaigns` | Dashboard/campaign list | R | status/product/account/date filters, UUID cursor, limit → 200 items/cursor | D; campaign API/SQL/browser | PASS isolated empty HTTP |
| 16 | GET `/api/v1/campaigns/{campaign_id}` | Campaign detail | R | UUID → 200 CampaignOut | D; IDOR/browser | BLOCKED actual populated record |
| 17 | POST `/api/v1/campaigns/{campaign_id}/pause` | Campaign detail | M | no body, required key → 200/202 action/campaign | D/G/V/control; action contracts/browser fixtures | BLOCKED action safety |
| 18 | POST `/api/v1/campaigns/{campaign_id}/resume` | Campaign detail | M | no body, required key → 200/202 action/campaign | D/G/V/control; action contracts/browser fixtures | BLOCKED fresh approval/eligibility |
| 19 | GET `/api/v1/analytics/campaigns` | Analytics index | R | required date bounds, UUID cursor, limit → 200 items/cursor | D snapshots; analytics API/SQL/UI | BLOCKED live populated commerce |
| 20 | GET `/api/v1/analytics/campaigns/{campaign_id}` | Campaign report | R | required dates → 200 AnalyticsOut | D snapshots; exact-money/provenance tests | BLOCKED live populated commerce |
| 21 | GET `/api/v1/analytics/campaigns/{campaign_id}/daily` | Daily report | R | dates, date cursor, limit → 200 daily items/cursor | D snapshots; daily tests/browser | BLOCKED live populated commerce |
| 22 | POST `/api/v1/campaigns/{campaign_id}/analyze` | Report/advice | R+M | dates, required key → 201/200/202 run | D/C/L; diagnosis/eval/reservation tests | BLOCKED real AI/cost acceptance |
| 23 | GET `/api/v1/campaigns/{campaign_id}/recommendations` | Report/assistant | R | UUID cursor, limit → 200 items/cursor | D; advisory/schema/tenant tests | BLOCKED real saved advice |
| 24 | POST `/api/v1/assistant/threads` | Assistant | R | no body → 201 thread metadata | D; assistant API/SQL | PASS isolated real HTTP/SQL |
| 25 | GET `/api/v1/assistant/threads/{thread_id}` | Assistant history | R | UUID → 200 thread/messages | D; foreign resource tests | PASS isolated real HTTP/SQL |
| 26 | POST `/api/v1/assistant/threads/{thread_id}/messages` | Assistant POST SSE | R; proposal also M | exact intent body, required key → 200 SSE | D; C/L for proposal; framing/receipt tests | PASS missing-resource transport; successful business path BLOCKED |
| 27 | GET `/api/v1/assistant/threads/{thread_id}/operations/{operation_id}` | Assistant recovery | R | UUIDs → 200 durable operation | D; SQL/replay/browser | PASS isolated failed receipt/replay |
| 28 | GET `/api/v1/notifications` | Feed/bell | R | unread_only, UUID cursor, limit → 200 items/cursor | D; notification/tenant/browser | PASS isolated empty HTTP; populated live BLOCKED |
| 29 | POST `/api/v1/notifications/{notification_id}/read` | Notification acknowledgment | R | no body → 200 notification | D; acknowledgment/tenant/browser | BLOCKED real populated notification |
| 30 | GET `/api/v1/admin/meta-write-control` | Restricted admin | X | none → 200 disabled/version/time | D; admin role tests | Denied local role verified; genuine admin BLOCKED |
| 31 | PUT `/api/v1/admin/meta-write-control` | Restricted admin confirmation | X | disabled, expected_version → 200; stale 409 | D; isolated role/version/audit tests | NOT RUN live; not authorized |

## Transport and semantic invariants

Unauthenticated 401; permission denial 403; absent/foreign resource 404; stale state 409; validation 422; rate/cost admission 429; invalid/timeout/unavailable provider 502/504/503. Canonical errors contain safe code/message/details and request_id. HTTP-level and business-level outcomes are distinct, especially SSE 200 and publication 202.

Connections DELETE consumes no JSON response. Publish/pause/resume have no body. Notifications mark-read has no body. Request approval and decision do not promise an idempotency-key contract. Generation creates a new draft; there is no update/autosave endpoint. Proposal GET is not full persisted AI material. There is no execution GET, OAuth callback, global recommendation feed or approval inbox in this surface.

Campaign ID aliases draft ID. PUBLISHED does not mean ACTIVE. Unknown writes retain the original key and require authoritative observation/reconciliation. All ratios/centimes and UTC half-open analytics bounds follow server contracts. The browser uses memory bearer, credentials omitted, identity-scoped query keys, cancellation and epoch invalidation. No paid or destructive feature is enabled merely because an adapter test passes.

See [real integration classification](REAL_INTEGRATION_RESULTS.md) and [route mapping](ROUTE_AUDIT.md). Commands and evidence are in the adjacent test reports; no claim of 31 successful live business journeys is made.
