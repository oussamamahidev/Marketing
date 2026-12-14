# Manual browser acceptance — F01–F05

For the 2026-10-20 continuation, use the [route reproduction and evidence matrix](../../docs/verification/ROUTE_AUDIT.md) and [current integration classification](../../docs/verification/REAL_INTEGRATION_RESULTS.md). A route-specific setup screen is expected without the real host adapter; do not enable fixture identities in the normal app.

Current checkpoint 2026-10-12. Use the normal frontend/browser against the actual configured backend for LIVE checks, and the explicitly isolated harness for unsafe/unavailable scenarios. Never use shared database seeding, real ad spend or a production admin toggle to manufacture a demo result. See [the scorecard](frontend-readiness.md).

## Prepare and observe safely

Use the README's exact Node/npm/config/Docker commands. Open `http://127.0.0.1:5173`, supply the documented genuine trusted host adapter if available, and observe browser Network status plus safe request IDs. Do not copy bearer headers, signed OAuth state, seller instructions or raw AI payloads into reports/traces. Exact browser Origin and protected Redis admission matter; curl without Origin is different evidence.

The recorded local check used isolated short-lived local CLI identities and a session-only adapter, not genuine platform login. Reproduce it deliberately with `node scripts/browser-live-local.mjs --create-local-thread`; it retains local verification records, no financial/provider/admin write. Local screenshots and [safe receipt](verification/f05-local-browser.json) are available.

## Actual browser checklist

| Surface/action                    | Expected behavior / HTTP                                                                                                                | Track and current boundary                                                      |
| --------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| No host/session                   | Designed setup/sign-in boundary, no guessed token/password route or private requests                                                    | PASS automated; genuine login lifecycle BLOCKED                                 |
| Health with actual browser Origin | 200 live/ready when dependencies healthy; allowed-origin response observed                                                              | PASS local; not proof of providers/workers                                      |
| Authorized lists                  | 200 actual connections/proposals/campaigns/notifications; empty data is visible and counts page-only                                    | PASS local                                                                      |
| Different role                    | Viewer sees read UI, preparation/global admin hidden/restricted; actual admin GET with viewer is 403                                    | PASS local isolated identities                                                  |
| Existing other-seller thread      | Switch identity, clear prior UI/cache/stream; actual authorized GET for foreign existing thread is 404                                  | PASS local; do not substitute a random UUID for this ownership proof            |
| Connections/accounts              | Actual summaries; dependency 503 when vault/gateway absent, mismatch MAD currency visibly blocks selection                              | Reads/empty local PASS; real accounts/full OAuth BLOCKED, mismatch fixture PASS |
| Authorized product/creative       | Host-authorized metadata and matching association; missing capability blocks selectors without raw IDs                                  | Fixture PASS; genuine selectors BLOCKED                                         |
| AI proposal creation              | Explicit generate-first body/key, new draft and full returned content; no preliminary manual save                                       | SIMULATED PASS; billed live gate closed                                         |
| Base proposal after reload        | Available base fields; full AI/canonical approval review remains unavailable                                                            | Safe limitation PASS; full durable review BLOCKED                               |
| Approval/publication              | Separate explicit review/decision/publish, material versions/hash/expiry; no chat yes/automatic activation                              | SIMULATED PASS; real financial journey BLOCKED                                  |
| Lost/202/uncertain write          | No fresh-key retry or optimistic success; observe actual available GET; local reconciliation wins over external-looking PAUSED          | SIMULATED PASS; actual successful recovery acceptance BLOCKED                   |
| Analytics                         | UTC inclusive picker becomes half-open API dates, correct units, unknown/estimated values and provenance, charts/table gaps             | Renderer/empty local PASS; populated live arithmetic BLOCKED                    |
| Saved advice/diagnosis            | Advisory-only results, no Apply; paid diagnosis explicit and gated                                                                      | SIMULATED PASS; real mature observations/provider accounting BLOCKED            |
| Thread create/load                | No-body POST 201, known ID GET 200, saved messages/UTC expiry; recents explicitly tab-local                                             | PASS local                                                                      |
| Assistant missing-resource intent | POST SSE opens 200, then safe error/done FAILED; durable GET 200 with FAILED receipt                                                    | PASS local error framing only                                                   |
| Successful campaign assistant     | Authorized known campaign and correct strict intent context; completed nested result and receipt                                        | SIMULATED PASS; actual known-campaign SSE BLOCKED                               |
| Interrupted/malformed SSE         | Capture operation header, validate complete UTF-8 frames, durable GET; RUNNING/EOF/abort is uncertainty, no token animation/resend loop | SIMULATED PASS; successful live campaign recovery BLOCKED                       |
| Notification page/filter          | Actual cursor/unread filtering; dot means unread observed, no exact total                                                               | PASS local feed; partial paging fixture PASS                                    |
| Acknowledge notification          | Intentional no-body POST, returned read state and refetch; verified allowlisted target only                                             | Fixture/local prior acknowledgment evidence; no automatic marking               |
| Global control                    | Platform-admin flag AND ads.admin; GET authoritative state; no optimistic PUT; stale 409 needs fresh GET/confirmation                   | Actual GET PASS; real toggles excluded, fixture PUT/409 PASS                    |
| Settings/help                     | Host/local preferences only; keyboard Help reaches lazy support target; no claimed server save                                          | PASS automated/browser                                                          |
| Offline/identity switch           | Explicit guidance, no queued reconnect write or former-seller output; status check for committed work                                   | PASS unit/browser fixtures                                                      |
| Static host                       | Deep links only for UI, API errors remain API, no-store HTML/manifest, immutable hashed assets, strict document CSP, progressive SSE    | PASS actual container with synthetic proxy upstream                             |
| Production release                | Exact paired staging digests, authenticated scans/backend/host/DR gates and protected manual reviewer                                   | BLOCKED; current image scan FAIL                                                |

## Keyboard/mobile/visual pass

Use only keyboard through navigation, fields, paging, dialogs, Help and assistant Stop listening/status controls. Confirm focus is visible/restored, labels and described errors are readable, long references wrap and tables/charts have keyboard-readable alternatives. At 390px and with reduced motion, confirm no page overflow, readable warnings/material fields and usable touch controls. Inspect actual screenshots alongside the concept; do not hide review fields for symmetry. Automated axe does not certify all assistive technologies/zoom/locales.

## Adverse-state checklist

Fixtures cover 401/403/404/409/422/429, non-JSON 502, offline, in-flight reads/streams on identity change, unknown writes, 202/reconciliation, local/external disagreement, missing canonical approval, non-MAD accounts, unavailable/estimated financial values, UTC dates, aborted/malformed SSE and notification paging. A 200 opening a stream or a receipt returning 200 is not completion: inspect done/receipt business status. No real hazardous write reproduction is needed.

## Troubleshooting

| Problem                         | Check                                                                                                                              |
| ------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| Setup or expired session        | Trusted adapter/version/session/token authority; request platform login/refresh through its documented bridge                      |
| Browser fails but curl succeeds | Exact API Origin, backend allowed/exposed headers, credentials omitted and Redis configuration; do not strip Origin                |
| 503 dependency                  | Actual service/provider/vault/resolver/account/credential composition, not fabricated local records                                |
| Missing full review             | Base GET omits AI/canonical approval data; require G04/G05 contract, never regenerate to pretend it is a read                      |
| Stream closes                   | Same operation durable GET and history; Stop listening does not cancel work; explicit replay preserves immutable original key/body |
| Proxy returns SPA for API       | Static host routing is wrong; keep API/health/Meta errors out of fallback                                                          |
| Static image build lacks dist   | Build/test/create manifest, then use the public context helper on legacy Docker                                                    |
| Image/hosted release rejects    | Security findings, missing staging/reviewer/attestation/rollback pair and existing backend acceptance/delivery prerequisites apply |

The [deployment guide](static-deployment.md) and [F05 learning](../../docs/learning/F05-browser-acceptance-static-deployment.md) contain exact commands, data flow and remaining ownership. No production publication/promotion was performed.
