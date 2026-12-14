# Maroc Affiliate frontend · F01–F05

Atlas Studio implements the actual backend's seller workspace: trusted host identity, authorized reads/selectors, proposal/review adapters, campaign reporting/advice, four-intent assistant, notifications and restricted global control. F05 adds browser acceptance, offline/CSP/usability fixes, exact-artifact static packaging, scoped CI and an honest PFE demo.

**Frontend acceptance: PASS — 189 unit/UI checks and 41 Chrome journeys.** Actual local read/thread/error-SSE/notification/control and isolated role/foreign-thread checks passed. Successful campaign/provider flows and production release remain BLOCKED; the static image scan still rejects three medium BusyBox findings. Paid generation/diagnosis, publication and pause/resume remain closed in the shipped runtime. See [the feature scorecard](docs/frontend-readiness.md).

## Prerequisites and exact install

Use Node **22.22.1** (`.nvmrc`) and npm **10.9.4** (`packageManager`). The current host's ordinary npm is different, so these commands explicitly use the pinned wrapper. Chrome is required for Playwright; Docker is required only for local backend/static probes. Backend source-contract checks need its existing `.venv`.

```bash
cd /home/oussama/Documents/marketing_ai
uv sync --locked
cd frontend
npx --yes npm@10.9.4 ci --ignore-scripts
```

The lockfile is authoritative. No F05 dependency was added. If Chrome is unavailable, install the browser deliberately with `npx --yes npm@10.9.4 exec -- playwright install chrome`; CI installs its browser/system dependencies explicitly. Installation failure is BLOCKED evidence, not a fabricated browser PASS.

## Public configuration and local start

For local Vite development, copy `.env.example` to `.env.local` if you do not already have one, and set only the credential-free public API origin. The example is `http://127.0.0.1:8000`; empty uses the page origin. Restart Vite after changing it. The separate static image is packaged from a tested **same-origin** build.

```bash
# Frontend directory; do not overwrite an existing local configuration.
test -f .env.local || cp .env.example .env.local
npx --yes npm@10.9.4 run dev
```

Open **http://127.0.0.1:5173**. Without `window.marocAffiliateHost`, the app shows a useful setup view; no login/backend/provider is simulated. The real platform must supply the [trusted host/session/selector contract](docs/host-integration.md). Backend exact Origin allowlisting, PostgreSQL and Redis admission must be configured. Provider-dependent surfaces additionally need actual protected integrations/data. No bearer, signing key, Meta token, internal identity or LLM key belongs in VITE variables, browser storage or the static artifact.

For the already prepared local Docker stack, run from the repository root:

```bash
env -u COMPOSE_FILE -u COMPOSE_PROJECT_NAME docker compose   --env-file .docker-local/compose.env -f docker-compose.local.yml   --profile frontend up -d --build --wait frontend
```

This local configuration was prepared in the earlier Docker backend phase. The final frontend is left running; this command does not prove missing real providers or hosted acceptance. It uses the existing development Dockerfile, not the separate production artifact.

## Exact acceptance commands

```bash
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

`contracts:check` constructs actual backend OpenAPI without starting lifespan/providers and checks pinned source hashes/types. Review drift before changing snapshots; never repair Python merely to silence a frontend contract check.

Playwright uses Chrome, previews production `dist` at 4173 and separately built `dist-harness` at 4174. It intercepts fixture APIs for intended paid/write/financial cases and uses synthetic identities clearly confined to tests. Never deploy `dist-harness` or its host adapter. The production entry has closed release gates. Selected axe/keyboard/mobile checks are not a complete accessibility certification.

## Static artifact and prepared delivery

Build/create the manifest and test once as above. Package those exact bytes through a public-only context; do not rebuild for staging/production promotion:

```bash
# Frontend directory; works with this host's legacy Docker builder too.
static_context=$(node scripts/static-context.mjs)
docker build --build-arg SOURCE_SHA="$(git rev-parse HEAD)"   -t marketing-ai-frontend:f05-local "$static_context"
node scripts/static-smoke.mjs --image marketing-ai-frontend:f05-local   --output docs/verification/f05-static-container.json
```

The separate image verifies all raw file hashes/lengths and the source revision. Its unprivileged NGINX serves UI deep links, proxies API/Meta/health unchanged, preserves Origin/bearer and disables SSE buffering/upstream retry. Document headers, caching, explicit runtime inputs, TLS responsibility, immutable pair promotion and rollback are in [static deployment](docs/static-deployment.md).

Frontend CI has no registry/deployment permission and preserves existing backend jobs. It exports a main candidate only after exact-image scans/probes pass. Current medium findings reject export/release. Protected GitHub environments, reviewer approval and manual promotion of a staging-tested **frontend/backend digest pair** remain required; no deployment was performed.

## Real browser verification

The scoped Linux/Docker check deliberately retains a local thread and failed missing-resource read receipt:

```bash
node scripts/browser-live-local.mjs --create-local-thread
```

It privately obtains short-lived local identities from the existing backend CLI, injects a browser-session-only bridge and calls normal Docker routes without interception. It checks actual Origin admission, empty lists, thread persistence, supported error SSE/durable status, notifications/control reads and real viewer/foreign-thread denials. It performs no admin PUT, ad mutation or paid model call. The [receipt](docs/verification/f05-local-browser.json) includes safe status/request-ID evidence, not tokens. This is local integration, not genuine platform login or successful campaign/LLM behavior.

## Source and contract map

| Path                                                        | Responsibility                                                                                        |
| ----------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| `src/app/`                                                  | Router, identity/query/workspace composition, shell, preferences and design tokens                    |
| `src/features/auth/`                                        | Trusted host, epoch isolation and permission/platform-admin distinction                               |
| `src/features/meta/`, `catalog/`                            | Actual connection/account reads and authorized host selectors                                         |
| `src/features/proposals/`                                   | Generate-first input, complete same-session review, approval/publication adapters and uncertainty     |
| `src/features/campaigns/`, `analytics/`, `recommendations/` | Supported filters/actions, exact sourced reports and advisory diagnosis                               |
| `src/features/assistant/`                                   | Four intents, strict inputs, incremental SSE, stable keys, history and durable recovery               |
| `src/features/notifications/`, `admin/`                     | Actual page/acknowledgment and sober versioned global control                                         |
| `src/shared/api/`, `shared/ui/`                             | Typed/CSP-safe validation, bearer/errors, exact money/dates, dialogs/states/visibility/offline notice |
| `docs/*.snapshot.json`, `src/shared/api/generated.ts`       | Frozen source/public contracts and generated types                                                    |
| `scripts/`, `deployment/`, `Dockerfile.production`          | Contract/artifact/proxy/live checks and prepared static/pair delivery                                 |
| `src/test/`, `tests/`, `tests/harness/`                     | Isolated fixtures, unit/UI/browser checks and separate synthetic entry                                |
| `public/fonts/`, `public/licenses/`                         | Self-hosted fonts and notices                                                                         |

## Learning, demo and troubleshooting

Read [F01](docs/learning/F01-foundation.md), [F02](../docs/learning/F02-proposals-approvals-publication.md), [F03](../docs/learning/F03-campaigns-analytics-diagnosis.md), [F04](../docs/learning/F04-assistant-notifications-admin.md) and the [24-section F05 guide](../docs/learning/F05-browser-acceptance-static-deployment.md). The [manual browser checklist](docs/manual-verification.md) covers host/CORS/Redis, missing provider, incomplete review, offline and SSE problems. [PFE_DEMO](docs/PFE_DEMO.md) separates LIVE local evidence, SIMULATED fixture journeys and BLOCKED release prerequisites. [Design system](docs/design-system.md), [contract map](docs/backend-contract-map.md) and [gap ownership](docs/backend-gaps.md) complete the review record.
