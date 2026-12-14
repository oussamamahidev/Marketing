# Frontend readiness — F01–F05

Current full-stack audit (2026-10-20): [canonical readiness and evidence](../../docs/verification/PRODUCTION_READINESS_REPORT.md). Dated checkpoints below are historical. Route context repairs and 43 built-browser checks are recorded there; genuine platform identity and financial/provider gates remain blocked.

Current checkpoint: 2026-10-12. F05 extends frontend/CI/static-host artifacts and documentation; backend source, business constants, migrations, protected env and existing backend deployment/security jobs were preserved. Historical checkpoints below retain their dates.

## Frontend automated acceptance: PASS

| Executed check                           | Result                                                                                                             |
| ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| Node/npm locked install                  | Node 22.22.1, explicit npm 10.9.4 wrapper, clean `ci --ignore-scripts` PASS                                        |
| `format:check`, `lint`, `typecheck`      | PASS                                                                                                               |
| `contracts:check`                        | PASS; source/public snapshots and generated types unchanged                                                        |
| `test:run`                               | 189 unit/UI checks across 15 files                                                                                 |
| `build` and artifact verification        | PASS; 30 files, exact source/raw hashes, known fixture/protected markers absent                                    |
| `test:e2e`                               | 41 Chrome journeys: F01 11, F02 5, F03 6, F04 7, F05 12                                                            |
| Every-route/selected axe/mobile/keyboard | PASS in checked states; actual long-label/warning screenshots retained, not a complete accessibility certification |
| Workflow syntax                          | actionlint PASS; existing jobs preserved, hosted execution BLOCKED                                                 |
| Artifact tamper/source/pair rejection    | PASS; [receipt](verification/f05-artifact-integrity.json), packaged manifest equals tested bytes                   |
| Actual static container                  | PASS routing/headers/caches/all served hashes/nonroot readonly runtime/CSP/progressive SSE probe                   |
| Locked dependency audit                  | Zero reported vulnerabilities                                                                                      |
| Exact static image scan                  | FAIL: three medium BusyBox-related matches; existing rejection policy unchanged                                    |

Observed fixes: offline reads now fail visibly and mutations do not queue for reconnect; explicit offline notice; CSP-safe Zod configuration before all schema construction without unsafe-eval; synchronous unread checkbox; persistent shell during lazy route loads; cold keyboard Help target/focus; textarea font/focus and mobile touch/long-label polish. The final image packages the browser-tested bytes without recompilation, validates raw hashes/source revision and uses a public-only context compatible with this host's legacy Docker.

All paid/write gates remain closed in the production entry. Isolated harness enables fixture journeys only; it is absent from the static runtime. No real Meta/LLM/admin mutation occurred. Earlier browser/hosting failures were corrected and affected checks rerun, rather than weakening assertions or CSP. Current security rejection is retained.

## Real browser-to-backend: partial PASS

[Actual local receipt](verification/f05-local-browser.json): normal Docker browser/backend, no API interception or seeded campaign, exact allowed Origin/status/request IDs, actual list reads and retained own thread/history, supported missing-campaign error SSE/durable FAILED receipt, notifications/control GET, viewer admin 403 and an actual existing other-seller thread 404 after identity switch. Two short-lived isolated CLI identities supplied a session-only host bridge. No genuine platform login/refresh/logout claim is made. Successful known-campaign explanation/metrics, populated advice/profitability and provider-backed generation remain BLOCKED.

The [static container receipt](verification/f05-static-container.json) tests actual frontend hosting with a synthetic read/SSE upstream, not real business providers. The image/manifest is paired to tested frontend bytes; local uncommitted HEAD labels are not authenticated release provenance. Docker development frontend remains running on port 5173 with backend services healthy.

## Feature scorecard

PASS describes the stated available implementation/evidence only. BLOCKED identifies unavailable real capability or prerequisite. A fixture PASS does not override a release gate.

| Feature                      | Implementation                                | Automated/static evidence                              | Actual local integration                          | Production dependency/result                                               |
| ---------------------------- | --------------------------------------------- | ------------------------------------------------------ | ------------------------------------------------- | -------------------------------------------------------------------------- |
| Foundation/auth              | PASS                                          | Epoch/cache/error/setup checks + route audit           | PASS local verifier/Origin; genuine host BLOCKED  | BLOCKED genuine host lifecycle                                             |
| Connection reads/full OAuth  | PASS reads; full OAuth BLOCKED                | Foundation account/currency/denial checks              | PASS empty list; real gateway/OAuth BLOCKED       | BLOCKED vault/account/OAuth/app approval                                   |
| Authorized selectors         | PASS boundary                                 | F02 selector/association checks                        | BLOCKED genuine host metadata                     | BLOCKED host Catalog/Content Hub integration                               |
| AI creation                  | PASS gated adapter                            | F02 generate-first/returned-value/key checks           | BLOCKED provider and paid gate                    | BLOCKED cost/provider/backend acceptance                                   |
| Full review after reload     | PASS base/blocked UI; full read BLOCKED       | F02 reload + F05 review warnings                       | BLOCKED canonical full JSON                       | BLOCKED G04                                                                |
| Independent human approval   | PASS adapters; independent capability BLOCKED | F02 version/hash/material checks                       | BLOCKED canonical approval snapshot               | BLOCKED G05 and backend acceptance                                         |
| Safe publication/recovery    | PASS gated UI/uncertainty                     | F02/F03 202/lost/reconcile/no-retry checks             | BLOCKED real financial acceptance                 | BLOCKED existing stock/publication/recovery findings                       |
| Campaign reads/actions       | PASS reads/gated actions                      | F03 filters/status/key/permission checks               | PASS empty reads; actions BLOCKED                 | BLOCKED relevant financial/provider gates                                  |
| Populated analytics          | PASS truthful renderer                        | F03 units/unknown/estimated/date/provenance/gaps       | BLOCKED no actual observations                    | BLOCKED populated delivered arithmetic acceptance                          |
| Diagnosis                    | PASS advisory/gated adapter                   | F03 explicit metered/no-apply checks                   | BLOCKED mature data/provider/cost                 | BLOCKED accepted diagnosis/accounting                                      |
| Four-intent assistant        | PASS                                          | F04 parser/recovery/exact-body/epoch checks            | PASS thread/error receipt; known campaign BLOCKED | BLOCKED provider/genuine resource paths                                    |
| Notifications                | PASS                                          | F04 partial cursors/targets/no-body/counts             | PASS actual feed reads                            | BLOCKED broader real workflow populations                                  |
| Global admin control         | PASS                                          | F04 two-part authority/confirmation/409                | PASS GET + viewer403; real toggle excluded        | BLOCKED real protected host/admin acceptance                               |
| Browser security             | PASS checked boundaries                       | Redacted errors/validation/strict CSP/isolation        | PASS actual denial/Origin                         | BLOCKED genuine hosted TLS/CSP/host review                                 |
| Dependency/image security    | PASS npm; image FAIL                          | Exact-image scanner rejects 3 medium findings          | Not a business integration                        | FAIL image gate; no candidate release                                      |
| Accessibility/responsiveness | PASS selected checks                          | Route axe/mobile/keyboard/reduced-motion + screenshots | Limited real local renders                        | BLOCKED full target/assistive-technology acceptance                        |
| CI/build/artifact            | PASS local implementation                     | Locked tools/contracts/build/hash/proxy/actionlint     | PASS local artifact probes                        | BLOCKED protected hosted run/attestations/pairing, missing backend scripts |
| Production readiness         | BLOCKED                                       | Release preflight rejects missing evidence             | BLOCKED no joint staged release                   | BLOCKED security, backend/host/providers/OAuth/DR and protected reviewer   |

## Artifact, performance and security evidence

All lazy-route JavaScript totals 707,970 raw bytes / 222,928 gzip estimate; this is not initial transfer. A local unthrottled fixture sample recorded FCP 84ms/navigation 46.5ms. [The sample](verification/f05-browser-performance.json) is not an approved production SLO or latency distribution. Gzip estimates vary between host/container compressors; integrity uses unchanged raw asset hashes/lengths and manifest bytes.

[Security receipt](verification/f05-security.json): the original high zlib/TIFF findings were remediated by vendor patch/removing unused modules. Three medium CVE-2025-60876 matches in BusyBox-related packages remain without a reported fix. The existing `--fail-on negligible` gate rejects them. No waiver was introduced. Backend D01–D06 acceptance was not repaired or waived by frontend work; root backend delivery scripts absent in this checkout and protected hosted/DR evidence also block release.

Review [exact static deployment/promotion/rollback](static-deployment.md), [manual browser acceptance](manual-verification.md), [honest PFE demo](PFE_DEMO.md), [gap ownership](backend-gaps.md) and [F05 learning](../../docs/learning/F05-browser-acceptance-static-deployment.md). No registry publish, production deploy or promotion occurred.

---

## Historical F04 checkpoint — 2026-10-12

Current checkpoint: 2026-10-12. F04 extends the existing frontend without changing backend source, business policy, migrations or provider configuration. Prior F03 evidence is retained below as a dated historical checkpoint.

## Current engineering: PASS

| Check                                       | Executed result                                                     |
| ------------------------------------------- | ------------------------------------------------------------------- |
| Lint, formatting, TypeScript                | PASS                                                                |
| Unit/UI suite                               | 188 passed across 15 files; 66 F04 checks plus prior regressions    |
| Contract drift                              | PASS; pinned backend/OpenAPI/generated types unchanged              |
| Production build and separate fixture build | PASS                                                                |
| Full Chrome journeys                        | 29 passed: F01 11, F02 5, F03 6, F04 7                              |
| Selected accessibility and visual checks    | PASS in tested assistant/mobile states; actual screenshots retained |
| Local Docker frontend                       | Rebuilt and running at `http://127.0.0.1:5173`                      |

F04 implements exactly four assistant intents, strict contextual bodies, no-body thread creation and durable history, robust UTF-8/CRLF/multiline keyed POST SSE, frame validation/deduplication, immutable same-key explicit replay, header-only/EOF/timeout/abort recovery through actual receipt GET, bounded visible polling, identity cleanup, safe structured results and saved-operation inspection. It adds notification cursors/unread filtering, intentional no-body acknowledgment, observed-unread bell, verified allowlisted targets, and platform-admin-plus-permission global control with confirmation and fresh-state handling after stale conflicts. Settings retain local/host semantics. No guessed chatbot tools, token animation, audit/alert APIs or optimistic global toggles were added.

An earlier full-suite run under concurrent build/browser load timed out an existing F02 selector wait; the unchanged full-suite rerun passed 188/188. New F04 checks passed. No assertion was weakened or production gate reopened. Runtime remains Node 22.22.1 / pinned npm 10.9.4 / installed Chrome. F04 adds no dependency. Production `dist` and fixture `dist-harness` have separate entries; never deploy the latter.

## Current local live integrations: partially PASS

The [actual browser receipt](verification/f04-local-browser-checks.json) records normal Docker frontend/backend requests without route interception or seeded campaigns. It used a privately obtained short-lived local CLI bearer and session-only host adapter, not the real platform login. There were no browser page errors.

| Integration                                        | Evidence/result                                                                                        |
| -------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| Exact local browser Origin admission               | PASS; actual authenticated routes returned 200                                                         |
| Assistant thread create and authorized load/reload | PASS; POST 201 and known-thread GET 200, actual retained thread                                        |
| Empty campaign collection/context blocking         | PASS; GET 200, no invented campaign, send disabled without a resource                                  |
| Actual notifications                               | PASS; GET 200, real feed rendered                                                                      |
| Actual global write-control read                   | PASS; GET 200 for local platform-admin identity; disabled remained disabled, no PUT                    |
| Paid proposal gate                                 | PASS as a readiness restriction; account dependency returned 503, no billed request                    |
| Known-campaign explain/metrics SSE                 | BLOCKED: no actual authorized campaign available                                                       |
| Populated analytics/advice                         | BLOCKED: no campaign observations or saved advisory runs                                               |
| Provider-backed proposal generation                | BLOCKED: services/credentials/selectors/tariff and accepted cost controls missing; shipped gate closed |
| Real platform session lifecycle                    | BLOCKED: only the local demonstration host was exercised                                               |

No actual admin toggle, ad action or paid model call occurred. Local frontend/backend are left running. The existing backend global write switch and frontend paid/write gates remain closed. Successfully testing error framing for a nonexistent campaign cannot establish successful campaign SSE.

## Current production readiness: BLOCKED

F04 does not fill G04/G05 canonical full-review/approval reads. An assistant proposal is not inserted into F02 review memory and authorizes no publication. Existing backend financial/cost/stock/recovery acceptance defects were neither repaired nor waived. Real host/catalog/Meta/OpenAI composition and observations, relevant acceptance evidence, and F05 remain required. See [gap ownership](backend-gaps.md) and [the 24-section F04 guide](../../docs/learning/F04-assistant-notifications-admin.md).

Current screenshots: [desktop assistant fixture](screenshots/f04-desktop-assistant-fixture.png), [mobile assistant fixture](screenshots/f04-mobile-assistant-fixture.png), [real local empty assistant](screenshots/f04-local-empty-assistant.png). The fixture images establish design/render behavior, not live financial correctness.

---

## Historical F03 checkpoint — 2026-10-11

Verified on 2026-10-11. Scope: the Atlas Studio frontend and learning/contract documentation. F03 extends F01/F02 without changing backend services, migrations, business policy, protected configuration, provider composition or existing acceptance gates. The repository already contained substantial unrelated work.

### Historical engineering: PASS

| Executed command/check         | Result                                                                                                      |
| ------------------------------ | ----------------------------------------------------------------------------------------------------------- |
| `npm run lint`                 | PASS                                                                                                        |
| `npm run format:check`         | PASS                                                                                                        |
| `npm run typecheck`            | PASS                                                                                                        |
| `npm run test:run`             | 122 unit/UI checks across 9 files; includes F01/F02 regressions                                             |
| `npm run contracts:check`      | Existing source/public OpenAPI snapshots and generated types match; no backend snapshot changed             |
| `npm run build`                | PASS; route chunks split, entry approximately 293 kB before gzip                                            |
| `npm run test:e2e`             | 22 Chrome checks: 11 production-foundation, 5 isolated F02, 6 isolated F03                                  |
| Selected axe / screenshots     | No violations in checked desktop/mobile report states; actual rendered fixture screenshots retained         |
| Production artifact inspection | No known identity/proposal/report fixture markers in shipped JS; ordinary entry has closed paid/write gates |
| Local Docker frontend          | Rebuild, health and Chrome setup/gate checks passed on port 5173; stack subsequently stopped                |

The final container filesystem check confirms `tests/harness` and `dist-harness` are absent. The containers are currently stopped; use the documented frontend launch command to start them again. This does not change the recorded successful rebuild and browser checks.

Runtime: Node 22.22.1, pinned npm 10.9.4, installed Google Chrome through Playwright's `chrome` channel. F03 adds no dependency; its small sourced charts use native SVG. The prior F01 dependency audit is historical evidence, not a fresh F03 audit. Prior F02 receipt was 73 unit/UI and 16 browser checks; current counts include those regressions.

Implemented F03: authorized supported campaign filters persisted in URL, cursor reset, separate business/external status and failure/uncertainty, explicit gated bodyless keyed pause/resume, actual analytics collection/summary/daily APIs, inclusive picker → exclusive UTC end, exact per-metric units/ratios/availability, provisional/completeness/provenance, cohort counts/denominators, accessible sourced daily charts/tables with gaps, scoped recommendations and explicit gated metered diagnosis. No seller aggregate, financial formula, missing-value substitution, optimistic status or Apply action.

Checks cover filters/UUID/date cursors and malformed-cursor first-page recovery; UTC calendar/DST/year/leap boundaries; zero/null/estimated/reason/denominator behavior; fractional centimes/decimal ratios/already-percent values; unsafe integers/MAD/unit rejection; missing-day gaps; stale/provisional/alignment metadata; page-only counts; permission/403; late former-seller reads; 200/no-change versus 202 and unknown 500/network/malformed responses; reconciliation with matching external PAUSED; stable analysis keys across explicit periods; completed/insufficient/failed/run states; executable:false and no invented poll/evidence/Apply endpoint.

Production paid generation/diagnosis, publication and pause/resume stay disabled in code. Test-only construction enables them in `tests/harness`, built separately to `dist-harness`; Playwright injects synthetic host data and intercepts all seller API routes with unknown routes returning 404. No actual Meta write, paid LLM request or seeded backend snapshot is used. Production `dist` excludes that entry/data, and the Docker context excludes its source/build. Never deploy `dist-harness`.

Actual screenshots: `docs/screenshots/f03-desktop-report-fixture.png` and `f03-mobile-report-fixture.png`. The affected F03 checks were rerun after chart labels were made legible within mobile scroll regions and shared color/divider tokens applied. Screenshots document renderer behavior, not a live financial ledger. Axe covers selected states; manual zoom/screen-reader review remains appropriate.

### Historical local real-backend empty-data evidence: PASS, narrowly scoped

The portable [read-only evidence](verification/f03-local-read-checks.json) records the actual local Docker backend, not an intercepted API:

| Check                                                                            | Observed result                                        |
| -------------------------------------------------------------------------------- | ------------------------------------------------------ |
| Local CLI `/health/ready`                                                        | HTTP 200                                               |
| Authorized local CLI campaign collection                                         | HTTP 200, zero rows for the local demonstration tenant |
| Authorized local CLI analytics collection, UTC 2026-10-11 → 2026-10-12 exclusive | HTTP 200, zero rows                                    |
| Global local `campaign_performance_snapshots` SQL count                          | Zero                                                   |
| Global local `campaign_commerce_snapshots` SQL count                             | Zero                                                   |
| Exact browser-Origin health/campaign/analytics requests                          | HTTP 403, no allowed-origin header                     |

The CLI identity was short-lived/local-only and signed inside the existing container; its bearer/key never entered the frontend, logs or this receipt. No server state was seeded or mutated. CLI success without Origin is not browser admission. With no authorized campaign/observations, populated individual/daily/recommendation paths remain BLOCKED rather than manufactured. The fixture data is a renderer input, not an arithmetic acceptance oracle.

### Historical live integration: BLOCKED

| Workflow                                                | Prerequisite / evidence                                                                                                                                    |
| ------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Real platform identity, refresh/logout, session binding | Genuine documented host bridge absent; platform team owns it                                                                                               |
| Browser API admission                                   | Exact `http://127.0.0.1:5173` Origin receives 403; backend owner must configure the precise allowed origin through existing typed CORS settings            |
| Real seller catalog/account/media                       | Seller-authorized host metadata and protected Meta vault/gateway required; no arbitrary IDs/names fabricated                                               |
| Populated reporting                                     | No real performance/commerce observations; unknown metrics/empty pages cannot establish delivered arithmetic or provider sync                              |
| Real diagnosis                                          | Provider/context composition, mature grounded observations and verified admission/accounting needed; paid gate closed                                      |
| Real pause/resume/publication                           | Relevant backend financial/stock/recovery acceptance unresolved; write gates closed; uncertain local state cannot be overridden by external-looking status |
| Independent approval/full review after reload           | G04/G05 still lack canonical durable AI/approval snapshot reads; F02 same-session limitations remain                                                       |
| Rich execution/aggregate workflows                      | G07 has no browser execution/reconcile history; G08 has no seller-wide financial aggregate                                                                 |

Saved recommendation reads are implemented, but no genuine populated local campaign was available to establish their live success. RUNNING missing from a visible page has unavailable current status there; only the exposed per-campaign collection can be observed. Available campaign reads never manufacture reconciliation success.

### Historical production readiness: BLOCKED

The existing backend validation report remains REJECTED for D01–D06; F03 did not repair or rerun those acceptance cases. Required work includes real identity/catalog/provider/vault/context/CORS integration, canonical full-review reads, corrected financial/cost/stock/recovery behavior with executed evidence, actual populated reporting/diagnosis acceptance, later frontend phases and F05 hosting/security/CI acceptance.

This engineering receipt and fixture runtime cannot authorize paid/write enablement. A reviewed change backed by the relevant contracts and backend acceptance evidence is required. See [gap ownership](backend-gaps.md), [manual verification](manual-verification.md), [F02 learning](../../docs/learning/F02-proposals-approvals-publication.md) and the [24-section F03 guide](../../docs/learning/F03-campaigns-analytics-diagnosis.md).

### Backend curl follow-up — 2026-10-11

The later user-authorized backend setup repaired local CORS and restarted the normal Docker stack. Actual browser-Origin health and campaign reads now return 200, superseding the earlier 403 checkpoint above. The backend now has configuration-driven commerce/OpenAI/protected Meta composition; external services, credentials, tariff, KMS/OAuth handoff and business observations remain missing. Frontend paid/write gates remain closed; the backend global write switch was explicitly disabled through the approved curl check. See [current curl guide](../../docs/manual-backend-curl.md) and its actual read/write receipts. The earlier F03 engineering/fixture evidence remains a phase checkpoint, not a claim of complete live integration.
