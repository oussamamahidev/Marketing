# Frontend validation results

The 2026-10-17 recorded run passed contracts, lint, strict typing, 189 unit tests, production build, isolated harness build and 43 Playwright checks. [Combined log](evidence/current/frontend-validation.log), [browser log](evidence/current/frontend-browser.log).

Earlier format and contract-fingerprint checks failed. Formatting was repaired and the source fingerprint was reviewed/refreshed for the publication handler change. API schemas were not extended to fabricate independent approval reads.

2026-10-20 continuation: pinned npm 10.9.4 clean lockfile installation in a separate temporary directory passed ([install log](evidence/current/continuation-clean-install.log)); npm audit reported zero findings. The existing `marketing-ai-frontend:f05-local` image passed the actual Docker/static-proxy/Chrome/SSE smoke ([log](evidence/current/continuation-static-host.log), [image identity and checks](evidence/current/continuation-static-host.json)). This older image proves hosting behavior only; it is not a new source-matched staging release of the current dirty tree.

## Commands

From `frontend/`, use the pinned Node/npm versions declared in `package.json` and install with `npm ci`. Do not rewrite the lockfile to accommodate a different global npm version.

```bash
npm ci
npm run format:check
npm run lint
npm run typecheck
npm run contracts:check
npm run test:run
npm run build
npm run test:e2e
npm audit --json
```

Playwright runs real Chrome against the built production preview and a separate fixture harness. It does not use real platform identities or external providers. Production bundles must exclude harness data. The acceptance suite includes desktop/mobile keyboard and axe checks, identity switching, hidden/denied actions, bounded polling, POST SSE framing/recovery and truthful metric units.

`scripts/static-context.mjs` and `scripts/static-smoke.mjs` can validate a separately built static container, API path forwarding, error preservation, CSP, cache policy and SSE buffering with a synthetic upstream. Do not label that as real business integration. A release manifest must identify the actual source artifact; this dirty working tree is not an immutable release candidate.

Known limitations: no current complete platform-login acceptance; populated real campaign/analytics/diagnosis unavailable; canonical independent approval and paid/mutation controls stay blocked. Accessibility results cover tested states, not a blanket certification. Production performance needs approved workload/SLO and populated staging measurements.
