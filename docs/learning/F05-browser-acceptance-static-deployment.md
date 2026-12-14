# F05 learning guide — browser acceptance, static delivery and honest PFE evidence

Verified on 2026-10-12. This chapter completes the frontend learning sequence, while preserving the separate backend/host/security release gates. The frontend implements the available contracts; missing contracts and unresolved real acceptance findings do not become implemented capabilities because a fixture demonstrates a screen.

## 1. What F05 delivers

F05 audits every frontend route, corrects observed usability/transport problems, provides a separate static image and frontend CI, and records real browser evidence. It adds a manual browser checklist, an honest PFE presentation, immutable asset/source-contract manifests, protected-promotion/rollback guidance and a feature scorecard.

It preserves backend source, business constants, migrations, approved financial/AI gates, backend Dockerfiles and existing CI/deploy jobs. No registry push, staging release or production promotion occurred. The normal local Docker frontend is running at `http://127.0.0.1:5173`.

## 2. Three tracks explain the result

| Track                          | Result and evidence                                                                                 | Practical limit                                                                                                                        |
| ------------------------------ | --------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Frontend automated acceptance  | PASS: 189 unit/UI checks in 15 files, 41 Chrome journeys, lint/types/contracts/build                | Fixtures establish client behavior, not actual provider outcomes                                                                       |
| Real local browser integration | PASS for admitted reads, threads, error SSE/receipt, notifications/control GET and isolated denials | Genuine host session and successful known-campaign/provider journeys remain BLOCKED                                                    |
| Production readiness           | BLOCKED; static image security scan FAIL                                                            | Three medium BusyBox findings, backend financial/host/provider/delivery/DR acceptance and protected hosted evidence remain outstanding |

See the [scorecard](../../frontend/docs/frontend-readiness.md), [real local receipt](../../frontend/docs/verification/f05-local-browser.json), [actual static-host probe](../../frontend/docs/verification/f05-static-container.json) and [PFE demo](../../frontend/docs/PFE_DEMO.md). A partial live integration PASS is never a claim that the complete seller journey works.

## 3. How F01–F05 fit together

| Phase | Main responsibility                                                                                           | Learning                                                         |
| ----- | ------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------- |
| F01   | Trusted host identity, scoped cache/transport, Atlas Studio shell and read foundation                         | [Foundation](../../frontend/docs/learning/F01-foundation.md)     |
| F02   | Generate-first proposal, complete same-session material review, separate approval/publication and uncertainty | [Proposals and approval](F02-proposals-approvals-publication.md) |
| F03   | Supported campaign filters/actions, truthful UTC/unit/provenance reporting and advisory diagnosis             | [Campaign reports](F03-campaigns-analytics-diagnosis.md)         |
| F04   | Four explicit assistant intents, keyed POST SSE/recovery, notifications and restricted global control         | [Assistant and attention](F04-assistant-notifications-admin.md)  |
| F05   | Cross-route/adverse browser acceptance, deployment integrity, evidence and presentation                       | This chapter                                                     |

Earlier chapters retain their phase-specific checkpoints, with current F05 notes. Their limitations are purposeful: never restore generic chat tools, invented global metrics or an unsupported save-then-generate workflow merely to match an older prompt.

## 4. Why actual contracts changed the original journey

AI generation creates a draft directly; manual draft creation is not a required preliminary save. Returned objective/budget may differ from form input and are material review values. Base proposal GET omits full AI JSON, and approval snapshot/history reads are absent. Same-session review cannot be described as durable independent approval after reload. Actual version offsets and payload association replace guessed equality rules.

Publication confirmation is execution PUBLISHED, distinct from external ACTIVE; normal external objects start PAUSED. HTTP 202 or external-looking PAUSED cannot erase local reconciliation uncertainty. Analytics uses half-open UTC dates, exact units and per-metric unavailable/estimated metadata. Assistant messages choose one of four fixed intents and deliver completed application results; there are no chat-controlled financial tools or token events. Notifications expose pages, not an exact total. Global admin requires a platform-admin flag as well as `ads.admin`.

The [contract map](../../frontend/docs/backend-contract-map.md) links current routes/source, and [gaps](../../frontend/docs/backend-gaps.md) assigns missing capabilities to owners.

## 5. Source map for the final changes

| Code under `frontend/`                               | Purpose                                                                                       |
| ---------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| `src/app/runtime.ts`                                 | Network scheduling, scoped query/mutation defaults, identity cleanup and closed release gates |
| `src/shared/ui/NetworkNotice.tsx`                    | Visible offline state without promising queued actions                                        |
| `src/shared/api/validation-policy.ts`                | CSP-safe Zod configuration/export before schema construction                                  |
| `src/main.tsx`, `tests/harness/main.tsx`             | Separate ordinary and test-only entries, early validation policy                              |
| `src/app/Shell.tsx`, `Settings.tsx`, `styles.css`    | Persistent lazy-route shell, cold Help focus, long labels, textarea/touch polish              |
| `src/features/notifications/Notifications.tsx`       | Synchronous URL-controlled unread toggle, real acknowledgment unchanged                       |
| `tests/acceptance.spec.ts`                           | Every-route/long-label/adverse/offline/identity/keyboard acceptance                           |
| `scripts/artifact.mjs`, `static-context.mjs`         | Verify exact bytes and prepare a public-only packaging context                                |
| `scripts/static-smoke.mjs`, `browser-live-local.mjs` | Separate actual static/proxy fixture and actual local backend checks                          |
| `Dockerfile.production`, `deployment/`               | Exact-artifact nonroot static hosting and prepared paired-release contract                    |
| `../.github/workflows/frontend-ci.yml`               | Frontend-only checks/evidence with no publish permission                                      |

## 6. The browser audit and evidence discipline

The production-built route audit visits dashboard, settings, connections, campaign list/new/detail, proposal list/detail/approval/publication, analytics list/detail, assistant, notifications and admin. It observes headers, labels, empty/error/loading states, authority, allowed API calls, warnings, tables/charts and mobile layouts. All fixture API paths are intercepted; unexpected paths do not silently reach a real financial backend.

Long operational labels and missing full review have actual desktop/mobile screenshots. Existing F02/F03/F04 journeys cover returned material differences, unknown writes, 202/reconciliation, financial unknown/estimated values, UTC dates, nested SSE and approval separation. New F05 tests cover HTTP 401/403/404/409/422/429/non-JSON 502, actual offline scheduling, former-seller in-flight output and cold keyboard Help navigation.

## 7. The offline defect and its correction

TanStack's ordinary online scheduling can pause a request while offline. The audit observed a campaign list left indefinitely loading. More seriously, a mutation using that scheduling could remain queued and execute after reconnection, contradicting the no-offline-write-replay contract.

`runtime.ts` now uses `networkMode: 'always'` for reads and mutations. A user-initiated request runs and fails visibly through the existing transport when disconnected; it does not stay in a reconnect queue. Eligible transient reads still have the existing bounded retry, while mutations keep retry disabled. This does not enable background write retry. The offline notice says reads may be unavailable and no action is queued. Already committed operations still require authoritative status observation before another attempt.

The new identity-store regression executes a failing mutation while offline, verifies it is not paused, reconnects/resumes any paused work and verifies there was no second execution. The browser test changes an actual filter while offline and observes safe error guidance without expiring identity or replaying a financial action.

## 8. Usability fixes that preserve information

The assistant textarea now uses the shared body font and visible keyboard focus. Mobile icon/close controls have usable 44px target dimensions; full account names remain available in the account dialog/title without making the page wider. The shell remains visible while a feature module loads instead of replacing the whole workspace with a lazy fallback.

The Help link waits for lazy settings content, scrolls the support section below the top bar and moves focus. Its observer disconnects after finding the target or on cleanup. The notification checkbox commits URL state synchronously with `flushSync`; otherwise native checked state could briefly reset while the router committed the filter. No notification is automatically marked read, and no financial warning/material field was hidden to achieve symmetry.

## 9. Strict CSP and eager schema construction

The actual static document's CSP forbids `unsafe-eval`. Zod's caught `Function()` capability probe still caused a browser security-policy violation. Setting `jitless` only at runtime startup was too late: eager schema constructors in imported modules could execute first, including across split chunks.

Every production Zod consumer now imports `z` from `validation-policy.ts`, which configures `jitless:true` before exporting the validator. Entry initialization also loads that policy early. The schema dependency therefore establishes the configuration before construction. Runtime input/output validation remains enabled; no unsafe-eval exception was added. The actual image's Chrome probe observed no CSP violations after this change. Unit/contract/UI checks and the full browser suite passed with the runtime parser.

This illustrates why a caught exception does not necessarily mean a clean security boundary, and why module initialization order matters beyond TypeScript correctness.

## 10. Accessibility and visual evidence

Atlas Studio keeps warm paper surfaces, forest navigation/actions, restrained saffron, Fraunces headings, Manrope operational text and original SVG details. Route layouts suit their content: review retains material warnings, reporting retains table/chart alternatives, assistant keeps context/results readable, and global control uses sober impact confirmation.

Selected axe checks passed across the audited desktop routes and mobile assistant/report states. Keyboard checks include navigation dialogs, focus restoration, text inputs and cold Help navigation. Reduced-motion and page-overflow checks passed for selected viewports. These observations do not certify every assistive technology, language, zoom level or browser. Interface copy remains English; host/local number formatting is separate from a full translation catalogue.

Actual [desktop](../../frontend/docs/screenshots/f05-desktop-blocked-review-fixture.png) and [mobile](../../frontend/docs/screenshots/f05-mobile-blocked-review-fixture.png) screenshots include long labels and financial blocks. The [original concept](../frontend/atlas-studio-concept.svg) is a direction, not a screenshot or pixel acceptance template.

## 11. Bundle and browser measurements

The final artifact contains 30 files. All route JavaScript totals 707,970 bytes, or 222,928 gzip bytes; this total includes lazy route chunks and is not the initial transfer. The final build entry is approximately 307 kB raw / 94 kB gzip, with a shared component chunk approximately 256 kB raw / 80 kB gzip. Fonts are self-hosted and licensed. No new dependency was added for F05.

One unthrottled local Chrome fixture sample recorded first contentful paint at 84 ms and navigation duration 46.5 ms. [The sample](../../frontend/docs/verification/f05-browser-performance.json) records viewport, paint and resource transfer observations. It is not a production/load/mobile-network distribution, and no approved SLO or pass threshold exists. Test-worker concurrency was bounded to four to avoid observed host saturation; no assertion/timeout was weakened to manufacture success.

## 12. The exact production artifact

`artifact.mjs` enumerates built files, rejects symlinks/unexpected source/test/maps and known protected/fixture markers, and records SHA-256, byte sizes and gzip sizes. Its manifest contains the reviewed source commit plus backend source-contract/OpenAPI hashes. The file hash check verifies exact paths/raw lengths/SHA-256, not a claim about real provider acceptance. Gzip lengths are measurement metadata: the host/container compressors produced different estimates for identical hashes, so those estimates do not define release integrity.

The audit found that rebuilding inside a container produced different assets from the browser-tested build. F05 now builds once, tests those bytes, and has `Dockerfile.production` verify/package that exact `dist`. The verification stage checks manifest contents and source revision; it never recompiles the UI for promotion. Static-container serving verifies every manifest file's actual bytes. A source HEAD label on local uncommitted work is not authenticated release provenance; trusted CI and staging records are still necessary.

## 13. Public-only packaging and Docker compatibility

`static-context.mjs` runs the artifact check and creates a unique temporary context containing only dist, the artifact checker, the production Dockerfile and proxy/startup files. No source, harness, node_modules, private env or application credentials enter this packaging context. This also works on the installed legacy builder, which does not honor per-Dockerfile ignore files.

A pinned Node 22.22.1 stage verifies assets; the final digest-pinned unprivileged NGINX image serves them as user `101:101`. Filesystem is readonly with `/tmp` tmpfs, capabilities dropped and no new privileges. The development Dockerfile remains the Vite server. The static image is a prepared separate frontend artifact, not a replacement backend image or a production Compose assumption.

## 14. Routing, fallback and cache semantics

Only registered UI route families receive SPA fallback. `/api/v1`, `/meta/connections`, health and `/openapi.json` reach the backend unchanged. Missing assets, `.env` and unknown top-level paths return 404. Backend error statuses/bodies never become an apparently successful index.html response. Static liveness at `/_frontend/health` is distinct from database/provider readiness.

HTML/config-manifest use no-store; hashed assets receive a one-year immutable cache; unhashed fonts/icons/licenses revalidate. Each static location includes document security headers, avoiding cache-header inheritance surprises. Open tabs referencing an old deployment's hashes can need reload or retained asset delivery; immutable caching is not proof that an old UI matches a new backend.

## 15. Origin, TLS and bearer ownership

The target prefers one public HTTPS application origin. A trusted outer TLS proxy forwards to the loopback static container, which forwards API paths to the paired backend. Backend exact Origin allowlisting remains required; the proxy preserves Origin and Authorization and does not introduce credential cookies or wildcard CORS.

TLS, approved HSTS, document CSP, trusted host bridge/session paths and approved media transport are hosting-owner responsibilities. Backend API headers do not automatically secure the frontend document. No token/signing key/provider credential belongs in VITE variables, build arguments or public runtime config. The current genuine host acceptance remains blocked; a local injected adapter is not a production login implementation.

## 16. SSE compatibility through the proxy

The static proxy disables response/request buffering, caching, error interception and upstream retry. The probe holds the synthetic upstream's final frame until the client receives the first frame, proving progressive delivery rather than comparing to an invented latency threshold. It also verifies Origin/bearer/key preservation. This is a hosting fixture, not real campaign/LLM streaming.

Startup requires actual backend stream duration plus an explicit greater proxy timeout. Current server configuration is 300 seconds; the browser transport guard is 360 seconds. The local hosting probe uses a 360-second proxy input, not a production SLO/default. Every outer ingress must be compatible too. NGINX read timeout is between reads; it does not promise total completion. Client close/EOF/timeout still means observe the durable receipt, not cancel committed work or resend a new key.

## 17. Scoped frontend CI and preserved backend gates

`frontend-ci.yml` uses pinned checkout/setup actions, Node/npm/uv, locked install, formatting, lint, types, contract construction, unit/UI acceptance, built-output browser checks, artifact verification, static probes and dependency/image scans. The isolated harness has a separate entry/output and is never shipped. The workflow has read-only repository permissions; no registry login, packages-write permission or deployment step was added.

On a successful trusted main run it exports tested image bytes/metadata without rebuilding. Evidence survives rejection. Current image findings cause the scan step to fail and prevent candidate export. Local actionlint validation passed; no hosted job, branch protection, protected reviewer or attestation setup was executed here. Existing backend jobs/security gates were preserved. Root backend delivery scripts absent in this checkout must be restored/validated by that owner before those workflows can run.

## 18. Security scan results and what they mean

The locked frontend dependency scan found zero reported vulnerabilities. The image scan initially reported one high and five medium findings. Removing unused image/XSLT/geo/njs modules and installing the exact available vendor zlib fix removed the high and TIFF findings.

The final exact image still reports three medium matches for CVE-2025-60876 in BusyBox-related packages, without a reported vendor fix. The existing `--fail-on negligible` policy rejects them; no severity waiver or fake PASS is recorded. The [sanitized security receipt](../../frontend/docs/verification/f05-security.json) records the exact image, scanner/policy and findings. This blocks the release candidate until a corrected runtime and successful fresh evidence exist. No ad spend or hazardous vulnerability reproduction was used.

## 19. Protected manual promotion and digest pairing

The owner's policy is GitHub protected environments with reviewer approval and manual promotion of a staging-tested digest. The frontend introduces another immutable artifact, so staging/production must record the exact frontend/backend **pair**, source/contract/manifest hashes, scan evidence and genuine host/backend acceptance. A separately rebuilt UI or mutable tag cannot replace that tested pair.

```mermaid
flowchart LR
  A[Locked frontend build] --> B[Browser-tested bytes and manifest]
  B --> C[Verify/package exact static image]
  C --> D[Exact image scan and trusted CI evidence]
  D --> E[Joint staging with exact backend digest]
  E --> F[Authenticated staging/host/backend gates]
  F --> G[Protected reviewer and manual production promotion]
  G --> H[Same digests; recorded compatible rollback pair]
```

`release-pair.mjs` is an additional offline completeness check, not an authenticator of a JSON author/reviewer. The prepared example returns BLOCKED. The existing trusted promoter must be extended/reviewed to authenticate both artifacts and their staging record; F05 does not silently wire a new artifact into production. See [the deployment guide](../../frontend/docs/static-deployment.md).

## 20. Rollback and recovery ownership

Retain a previously tested compatible frontend/backend pair plus source/contract/manifest and migration compatibility evidence. Rollback restores that pair and reruns admission/routing/health/read checks. A frontend-only rollback needs explicit compatibility against the current backend. No prior production pair is fabricated.

Do not reset databases, edit approval evidence or replay uncertain external writes to make a rollback appear successful. Existing backend migration, backup/restore, DR and provider reconciliation gates remain authoritative. The browser can show current state and uncertainty, but cannot perform server recovery or waive financial acceptance.

## 21. Actual local browser walkthrough and isolation

The actual Docker check used two short-lived isolated CLI identities through the normal verifier and exact `http://127.0.0.1:5173` CORS. It captured safe HTTP path/status/request-ID evidence, not bearer headers or raw AI payloads. Health, authorized lists, retained thread creation/reload, notifications and disabled global-control GET passed.

A verified missing campaign produced supported explain-intent error SSE and a durable FAILED receipt. A viewer's read of that actual other-seller thread returned 404 after identity switch, and admin GET returned 403. Viewer preparation was restricted. No admin PUT, campaign mutation, provider generation or paid model call occurred. A failed test-driver attempt also retained local verification data; records were not wiped to manufacture a clean result.

Successful known-campaign SSE and populated analytics/advice remain blocked by absent real records. Real host login/refresh/logout is still unverified. The local receipt establishes these limited integrations, not every business function.

## 22. Exact developer and verification commands

Use Node 22.22.1; the host's default npm differs, so run the pinned wrapper:

```bash
cd /home/oussama/Documents/marketing_ai/frontend
npx --yes npm@10.9.4 ci --ignore-scripts
npx --yes npm@10.9.4 run format:check
npx --yes npm@10.9.4 run lint
npx --yes npm@10.9.4 run typecheck
npx --yes npm@10.9.4 run contracts:check
npx --yes npm@10.9.4 run test:run
VITE_API_BASE_URL= npx --yes npm@10.9.4 run build
node scripts/artifact.mjs create --source-sha "$(git rev-parse HEAD)"
node scripts/artifact.mjs check
npx --yes npm@10.9.4 run test:e2e
```

Contracts need the existing backend `.venv` (`uv sync --locked` from the root), without starting providers. Browser checks use installed Chrome; CI explicitly installs it. Follow the [README](../../frontend/README.md) for local public-origin config and Docker startup, and [static delivery](../../frontend/docs/static-deployment.md) for packaging/probes/scanning. Relevant checks were rerun only after demonstrated failures/fixes or packaging changes; assertions and production gates were preserved.

## 23. Manual acceptance and PFE presentation

Use the [browser checklist](../../frontend/docs/manual-verification.md), with expected HTTP/operation outcomes and separate fixture/live labels. Actual permitted local persistence verification is reproducible through:

```bash
node scripts/browser-live-local.mjs --create-local-thread
```

It obtains protected local bearer material privately from the existing backend CLI, injects an adapter for that browser session only and retains local thread/read-operation records. It is not a frontend sign-in UI, provider simulator or production authorization mechanism. Keep credentials/traces off presentation screens.

The [PFE presentation](../../frontend/docs/PFE_DEMO.md) shows LIVE local read/persistence/isolation evidence, SIMULATED proposal/approval/publication/report UI, and BLOCKED external/backend/release prerequisites. Show delivered versus Meta semantics, advisory AI, separate approval, unknown-write handling, identity clearing and paired deployment only to the extent actually supported.

## 24. Debugging and the remaining production gate

| Symptom                                        | Meaning / next check                                                                              |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| Setup instead of seller data                   | Genuine host bridge/session is absent or incompatible                                             |
| Browser fetch fails while curl health succeeds | Check exact Origin, trusted API origin, allowed/exposed headers and Redis admission               |
| 503 account/provider surface                   | Protected gateway/vault/resolver/service/provider composition or credentials missing              |
| Reload has no full proposal review             | G04/G05 canonical durable AI/approval reads are absent; do not regenerate/reconstruct authority   |
| SSE closes or operation stays RUNNING          | Observe the durable operation; stop listening does not cancel work                                |
| Offline loading/error                          | Check connection and scheduling; no write is queued for reconnect                                 |
| Docker COPY dist fails                         | Build/create/verify the artifact first and use public-only context on legacy Docker               |
| Image scan rejects medium findings             | Existing security gate applies; obtain a corrected tested runtime, do not lower the policy        |
| Hosted deployment cannot execute               | Restore missing backend delivery tools and verify protected environment/attestation/pairing setup |

Production is explicitly BLOCKED by current image security, genuine host/selector/provider/OAuth/external approval prerequisites, canonical full review, unresolved backend financial/cost/stock/recovery acceptance, populated observations and protected hosted/DR evidence. F05 does not repair or waive those backend findings. Engineering success permits reviewing the frontend implementation; it does not authorize release.
