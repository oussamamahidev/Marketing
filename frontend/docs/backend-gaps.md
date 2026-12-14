# Backend and host gaps — F01–F05

Current status (2026-10-20): [prioritized gaps and reviewed repair evidence](../../docs/verification/PRODUCTION_GAPS.md). The original D01/D04/D06 mechanisms have focused repairs; full acceptance and independent-review/provider prerequisites remain blocked. Preserve the dated observations below as historical evidence.

Owner for host identity/selectors: Maroc Affiliate platform integration. Owner for API gaps and financial defects: backend engineering/product owner. User impact and safe behavior are listed below.

| Gap                                                                                           | Needed for                                             | Current safe outcome                                                                                   |
| --------------------------------------------------------------------------------------------- | ------------------------------------------------------ | ------------------------------------------------------------------------------------------------------ |
| G01: trusted host identity/session integration absent                                         | Live sign-in/session controls and Meta session binding | Setup/sign-in-required view; no token minting.                                                         |
| G02: no public complete OAuth callback/account linking/reconnect contract                     | Complete Meta onboarding                               | Connection/account reads when composed; onboarding explanation rather than guessed redirect.           |
| G03: no browser-safe product/stock/creative selectors                                         | Valid campaign wizard inputs and product context       | Authorized host bridge required; block selectors if absent.                                            |
| G04: proposal GET omits full AI result                                                        | Review after refresh or another session                | Base summary only; full review unavailable, not reconstructed.                                         |
| G05: no approval snapshot GET/list/history                                                    | Independent approver inbox and durable exact review    | No functional approval inbox; block approval decision when the canonical review cannot be established. |
| G06: no proposal edit/delete/validate endpoint                                                | Autosave/material revision/stale edit demonstrations   | Explicit new proposal instead of editing a persisted one.                                              |
| G07: no execution GET or browser reconciliation endpoint                                      | Full execution details and recovery history            | Read available campaign/draft state; unresolved outcome stays uncertain.                               |
| G08: no analytics aggregate/effective public policy endpoint                                  | Seller totals and live policy hints                    | Per-campaign metrics and server validation only.                                                       |
| G09: no thread listing/rename/delete, no free-chat/token contract                             | Durable conversation sidebar and general AI chatbot    | Create/read known thread; four-intent assistant with completed-result SSE.                             |
| G10: no unread total, notification detail, audit/alert list                                   | Exact badge and broad admin console                    | Feed/mark-read; restricted global write-control screen only.                                           |
| G11: missing normal vault/gateway/provider composition and unresolved real acceptance defects | Provider-backed AI, writes and scheduled recovery      | Typed UI can be tested; relevant live workflows and production readiness remain blocked.               |

These are integration/product requirements for separate approval, **not permission to implement backend changes in the frontend task**.

F01 implements the available browser client and blocked states. It does not resolve these backend gaps. Evidence: `api/v1/meta_connections.py`, `api/schemas/campaign_proposals.py`, `application/proposals/request_approval.py`, `main.py`, and `docs/qa/P00_P21_BACKEND_VALIDATION_REPORT.md`.

## F02 contract requirements and safe behavior

Reviewed on 2026-10-11. The typed frontend and controlled fixture checks do not resolve any gap below. These are explicit separate backend/host work items.

| Gap / owner                            | Required documented contract or evidence                                                                                                                                           | F02 behavior today                                                                                                                                        |
| -------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| G03 / platform integration             | Real host `catalog.listProducts`, `listCreatives({productId,signal})` and approved media origins, with seller authorization and provenance/freshness                               | Wizard blocks missing authorized selection. Fixture metadata is test-only; no raw-ID input.                                                               |
| G04 / backend API + product            | Authorized full proposal read including the complete material AI JSON, instructions, references, versions and provenance; document how to establish current exact review           | Only fresh generation supplies full AI review in identity memory. GET/list shows base fields. Reload blocks dependent decisions.                          |
| G05 / backend API + product            | Authorized approval snapshot read binding full material, approval UUID, draft UUID, hash, version, expiry and decision state; define discovery/list if independent inbox is wanted | Request/decision response metadata is ephemeral. Limited matching same-session decisions only; no independent inbox/history or query-ID authority.        |
| G06 / backend API + product            | Explicit revision/edit/delete semantics, including hash/version/approval effects, if those product features are wanted                                                             | No autosave/edit/delete/validate calls. Confirmed new proposal creates a distinct logical action and leaves old remote records untouched.                 |
| G07 / backend API + operations         | Authorized execution/status history and supported operator/browser recovery contract if richer observation is wanted; define unknown outcomes and safe reattempt admission         | Only base proposal and `/api/v1/campaigns/{draft_id}` reads. Pending/unknown stays unresolved; no guessed reconciliation call or fresh-key publish retry. |
| G11 / backend engineering + deployment | Protected AI/context/vault/gateway composition, corrected acceptance defects and executed real acceptance evidence; durable exact review prerequisites must also be met            | Production generation/publication are disabled with no environment/host toggle. Only isolated test runtime enables the typed workflow.                    |

The existing `docs/qa/P00_P21_BACKEND_VALIDATION_REPORT.md` remains REJECTED: D01 publication/approval-consumption metadata, D02 concurrent AI-cost admission, D03 failed-attempt costs, D04 stock before dispatch, D05 dependency classification, D06 publication-failure metrics. F02 did not repair or rerun those backend acceptance cases. Independent exact review remains blocked even if a provider is later wired.

Version offsets follow the existing service: generated draft `v`, request base `v+1` with approval version `v`, decision base `v+2` with the same approval version. The server owns hash/expiry validation. No browser-generated hash, distinct-approver rule or unexposed ETag is introduced.

The local stack is running, but health requests bearing `Origin: http://127.0.0.1:5173` returned HTTP 403 without an allowed-origin header on 2026-10-11. Backend deployment must authorize that precise origin for real browser access; no proxy/Origin stripping was added. A trusted real identity and catalog bridge is still required. See [host integration](host-integration.md) and [the learning guide](../../docs/learning/F02-proposals-approvals-publication.md).

## F03 reporting, operations and diagnosis prerequisites

G08 still requires a separately approved seller-wide financial aggregate contract, including scope/period/availability/provenance semantics. F03 implements the actual per-campaign collection/summary/daily APIs; it does not imitate an aggregate by loading or summing pages. Dashboard counts say “shown on this page.”

G07/G11 still block real pause/resume, provider mutations and complete recovery. Matching external status cannot override local reconciliation-required state. Current controls are disabled in the production runtime; controlled action fixtures only prove adapter/UI behavior. Paid analysis also remains gated by provider/context composition and verified AI admission/accounting. Existing recommendations can be read without issuing another metered run.

The backend has no global recommendation feed, by-run GET or Apply API. Existing per-campaign collection is the only observation path for a RUNNING run. Missing visible-page evidence is unavailable, not an invented status. A new-proposal link is navigation requiring fresh selection/review.

Local real-backend read-only checks on 2026-10-11 returned 200 with zero campaign/report rows for the local demonstration tenant. Global local SQL counts show zero `campaign_performance_snapshots` and zero `campaign_commerce_snapshots`. No snapshots/campaigns were seeded. This establishes the narrow live empty-data check; populated arithmetic/diagnosis remains BLOCKED. Browser-Origin health/campaign/analytics probes still return 403. Platform identity and exact CORS admission remain prerequisites, independent of CLI success.

Owner assignments: platform integration for trusted identity/catalog/media; backend deployment for exact Origin/provider/vault/context composition; backend/product for G07/G08 optional contracts; backend engineering for G11 acceptance defects and real populated evidence. No production enable flag or backend repair is introduced in F03.

## Later backend curl setup — 2026-10-11

A separate backend request added configuration-driven composition for commerce context, a concrete optional OpenAI transport, and protected Meta gateway/vault factories. Local exact-Origin requests now pass. This partially advances G11, but real credentials/services/model tariff, deployment KMS/resolver, OAuth callback/account linking, populated data and financial/recovery acceptance remain unresolved. The global backend write switch and frontend paid/write gates remain closed. See [actual backend curl evidence](../../docs/manual-backend-curl.md).

## F04 implemented client surfaces and remaining live gaps — 2026-10-12

G09's available surface is now implemented: four strict intents, known-ID threads/history/expiry, POST completed-result SSE, durable receipt recovery and saved-operation inspection. Thread listing/rename/delete and arbitrary chat/token streaming remain absent by contract; the UI does not promise them. G10's available feed/acknowledgment and restricted global write control are implemented. Exact unread totals, notification details, audit and alert listings remain absent.

Real local Docker browser evidence proves thread persistence/reload, actual notification reads and platform-admin control GET. The check used a short-lived local CLI identity and session-only browser bridge, left control disabled and made no financial/provider/admin mutation. Exact-Origin admission now works. Known-campaign SSE and populated advice/metrics remain unverified because the actual tenant has no campaign; real platform identity and provider-backed proposal generation remain blocked.

G01/G03 require genuine host identity and seller-authorized product/media selectors. G02/G11 still need actual protected provider/vault/resolver/account/OAuth integration and accepted cost/financial/stock/recovery behavior. G04/G05 remain durable exact-review gaps: assistant proposal output is advisory unpublished content and does not seed F02 review/approval authority. Frontend generation/diagnosis/publication/campaign-operation gates remain closed; a notification or enabled global control cannot override them. F04 did not repair or waive backend acceptance findings.

See [current readiness receipt](frontend-readiness.md) and [F04 learning](../../docs/learning/F04-assistant-notifications-admin.md). F05 hosting/security/CI acceptance is still outstanding.

## F05 delivery and host/security gates — 2026-10-12

Available frontend surfaces have browser acceptance and a separate prepared static image/CI/proxy. This does not resolve G01–G11 or backend financial acceptance. Actual local browser Origin/read/thread/notification/control integrations and isolated real role/foreign-thread denials passed; successful campaign SSE, populated metrics and provider-backed generation remain blocked. Fixture approval/publication/advice is simulated only.

G12 / delivery owner: current backend workflow references under root `scripts/` are absent in this checkout. Restore and validate the existing backend delivery/security/release verifier before hosted release. Add authenticated frontend/backend digest pairing to the approved protected promotion process, genuine host/CSP/TLS acceptance and a compatible recorded rollback pair. Current frontend image scan rejects three medium BusyBox package findings with no reported vendor fix; preserve the existing rejection policy until a corrected tested runtime is available. The new frontend CI exports no image when that scan fails and performs no registry publish or deployment. See [static deployment](static-deployment.md) and [scorecard](frontend-readiness.md).
