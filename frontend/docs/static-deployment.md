# Static frontend delivery and paired rollback — F05

Prepared for the owner's Docker-host target on 2026-10-12. This is a reviewable deployment supplement. **No staging registry publication, production deployment or promotion was performed.** Existing backend Dockerfiles, production Compose and deployment workflows were preserved.

## Current release gate

Frontend behavior/build acceptance is separate from production acceptance. The current static image scan still rejects three medium findings for CVE-2025-60876 in BusyBox-related packages. The available zlib vendor fix and removal of unused NGINX modules removed the earlier high/TIFF findings. No vulnerability exception or weaker scan threshold was introduced. Genuine host/providers, canonical full review, backend financial/recovery acceptance and protected hosted staging/production evidence remain required. The existing backend workflows also reference root `scripts/` files absent from this checkout; the backend delivery owner must restore/validate those before those jobs can run.

## Separate image and public configuration

`Dockerfile.production` verifies and packages the **already browser-tested** same-origin `dist` bytes and SHA-256 asset/source-contract manifest. A pinned Node 22.22.1 verification stage checks every file path/raw length/SHA-256 and the source revision, then copies the exact bytes into the digest-pinned unprivileged NGINX runtime. The frontend is built beforehand using npm 10.9.4 and its lockfile; it is not rebuilt while packaging or promoting. It removes unused image/XSLT/geo/njs modules and installs the exact available vendor zlib fix. The final user is `101:101`. The development `Dockerfile` remains a Vite development server.

The production packaging context contains only the verified dist artifact, its checker and static-host configuration. Local environment/secret files, application/test source, Node dependencies and harness are excluded from this image context and runtime. Production artifact checks reject known fixture/protected markers and unexpected source maps/files. This marker check is useful evidence, not a complete secret scanner or proof of genuine host integration.

```bash
# Frontend directory; build once, then test these bytes.
VITE_API_BASE_URL= npx --yes npm@10.9.4 run build
node scripts/artifact.mjs create --source-sha "$(git rev-parse HEAD)"
npx --yes npm@10.9.4 run test:e2e

# Repository root; package the tested artifact, not a release publication.
cd ..
static_context=$(node frontend/scripts/static-context.mjs)
docker build   --build-arg SOURCE_SHA="$(git rev-parse HEAD)"   -t marketing-ai-frontend:f05-local "$static_context"

# Frontend directory; isolated Linux/Docker static/proxy probe.
cd frontend
node scripts/static-smoke.mjs --image marketing-ai-frontend:f05-local   --output docs/verification/f05-static-container.json
```

The public-only context helper works with this host’s legacy Docker builder, which does not honor per-Dockerfile ignore files. It validates the manifest first and copies only dist/checker/proxy files into a unique temporary directory. BuildKit CI uses the same context. No development ignore rule or backend Dockerfile is changed.

`SOURCE_SHA` is public provenance metadata, not a secret. Local uncommitted work plus a HEAD label is not trusted CI provenance. A release needs a clean reviewed source commit, registry digest and authenticated build/scan/staging records. No Meta, identity signing, service or LLM credential belongs in frontend build arguments, runtime HTML or Vite variables.

## Request routing and document policy

The image serves UI families `/dashboard,/settings,/connections,/campaigns,/proposals,/analytics,/assistant,/notifications,/admin` with SPA deep-link fallback. API `/api/v1`, `/meta/connections`, health paths and `/openapi.json` proxy unchanged to the backend. Unknown top-level paths, `.env` and missing assets return 404; API 404/503/non-success responses never become HTML. `/_frontend/health` proves this static process is alive, not business readiness.

HTML and the public artifact manifest use `Cache-Control: no-store`. Vite's hashed `/assets/` use a one-year immutable cache; missing assets do not receive a success-cache policy. Unhashed fonts/icons/licenses revalidate with `no-cache`. Review asset retention when replacing an image: open tabs with old hashes may need a reload; do not treat a cached old frontend as a new tested contract.

The static server applies CSP, nosniff, frame denial, no-referrer and restricted browser capabilities to the **document**. Each static location includes the security header file because a location's own cache `add_header` can change header inheritance. API response security is separately owned by the backend. This follows the [NGINX header contract](https://nginx.org/en/docs/http/ngx_http_headers_module.html).

CSP permits same-origin script/font/API access, inline styles needed by the existing UI/dialog stack and HTTPS images. Authorized media URL checks still apply in the host selector contract. There is no `unsafe-eval`: all production Zod imports pass through `validation-policy.ts` before constructing schemas, skipping its eval capability probe while keeping validation. A genuine host bridge, its session transport, media origins and any embedding requirement need CSP review in the tested artifact; no fake bridge is shipped.

## TLS, Origin and assistant SSE

A trusted outer TLS proxy binds the public application origin and forwards to the loopback frontend port. TLS certificates, approved HSTS policy, host routing and edge resource limits are deployment-owner inputs. The inner image is HTTP on 8080; it is not an Internet-facing TLS terminator. The backend must explicitly allow the exact HTTPS application Origin. Preserve Origin and bearer, and do not create wildcard credential CORS or strip Origin to evade admission. The host's session API, if additional paths are needed, requires a documented reviewed routing/CSP contract.

`proxy.conf` preserves Origin/bearer, disables response/request buffering, caching, error interception and upstream retry. No lost POST is automatically replayed by this proxy. Every outer ingress/load balancer must also disable SSE buffering/retries and have compatible idle/absolute deadlines. [NGINX read timeout](https://nginx.org/en/docs/http/ngx_http_proxy_module.html) applies between reads; it is not a guarantee of total stream lifetime.

The start script requires the actual backend `SSE_MAX_STREAM_DURATION_SECONDS` and an explicit greater `PROXY_STREAM_TIMEOUT_SECONDS`. The current backend stream configuration is 300 seconds and the frontend transport guard is 360 seconds. The isolated probe uses 360 seconds for the proxy. These test inputs are not an approved production edge SLO; choose compatible deployment values and test them. If the server duration increases beyond the browser deadline, review and test the frontend guard as well. Timeout, EOF or client disconnect still recover by durable operation GET, never proxy resend.

## Docker-host supplement

`deployment/compose.frontend.yml` requires these host deployment inputs; it injects no application secrets:

| Input                                    | Responsibility                                                                                  |
| ---------------------------------------- | ----------------------------------------------------------------------------------------------- |
| `FRONTEND_IMAGE`                         | Exact tested registry `name@sha256:...`; tags are rejected by release preflight                 |
| `FRONTEND_PROJECT`, `FRONTEND_BIND_PORT` | Dedicated project and TLS proxy's loopback port                                                 |
| `BACKEND_NETWORK`, `BACKEND_UPSTREAM`    | Existing trusted paired backend network and hostname:port, not a guessed new backend deployment |
| `SSE_MAX_STREAM_DURATION_SECONDS`        | Actual backend setting                                                                          |
| `PROXY_STREAM_TIMEOUT_SECONDS`           | Explicit compatible proxy timeout                                                               |

The container has readonly filesystem, `/tmp` tmpfs, dropped capabilities and no new privileges. Startup validates required host/port/timeouts and rejects configuration injection or missing values. Image/runtime resource sizing remains a measured deployment-owner decision. The supplement does not provision databases, migrate schemas, bind a public port, replace backend workers or approve any ad action.

## CI and exact candidate evidence

`.github/workflows/frontend-ci.yml` is scoped to frontend/workflow/learning changes and has read-only repository permission. It uses pinned actions/toolchain, clean install, formatting/lint/types/contracts, all unit/UI checks, production build and isolated browser harness. It scans locked dependencies, probes the separate actual image and scans the exact candidate with the existing backend `--fail-on negligible` policy. Scanner/feed failure fails. It exports a tested image tar on successful main push without rebuilding; it never logs in to a registry or deploys. Evidence is preserved on failure. Review path-scoped status requirements in repository branch protection; a skipped workflow must not be mistaken for a completed required check.

Local workflow syntax validation is not an executed hosted job. GitHub protected environments, runner/secrets/registry setup, attestation verification and staging evidence remain BLOCKED. Existing backend/security/deploy jobs were not removed or weakened. Backend-only API changes require reviewing frontend contract drift, even when path-scoped frontend CI does not run automatically.

## Manual protected promotion and pairing

The owner's policy remains GitHub protected environments with reviewer approval and **manual promotion of the staging-tested digest**. [Protected environment jobs](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) enforce configured review; a YAML environment name alone does not prove protections exist.

The new frontend artifact is not silently wired into the existing backend promoter. Before any release, the delivery owner must extend the trusted release verifier to authenticate a **pair** of exact frontend/backend digests, clean source/contract hashes, passed security and actual joint staging evidence. Current backend verifier/deployment prerequisites and acceptance findings still reject release. The local example and offline checker do not grant permission to publish.

1. Obtain successful trusted frontend and backend CI candidates, exact image IDs/registry digests and immutable manifest/contract hashes. Publish/load tested bytes only through the approved protected staging process; no rebuild with different environment flags.
2. Record the exact pair in `release-pair.example.json`'s schema and run joint staging against real host/Origin/backend contracts. Record the authenticated staging run, provider/backend acceptance, exact-image scan and host acceptance.
3. Require the configured production reviewer and existing release gates. Run `node scripts/release-pair.mjs <verified-pair.json>` as an additional **offline completeness check**; it blocks absent/mismatched staging/security/review/rollback fields. It cannot authenticate a JSON author, attestations or a reviewer by itself.
4. Promote the same staging-tested frontend/backend digests manually in the protected production job, retaining the pair and all evidence. Do not use `latest`, source rebuild or separately approved UI bytes as a substitute.

The prepared example intentionally returns BLOCKED/exit 1. Current records cannot pass these steps. No actual production promotion is authorized or attempted here.

## Rollback

Retain the previously tested frontend/backend digest pair, source/contract/manifest hashes and migration compatibility evidence. Rollback restores that compatible **pair** and reruns routing/health/browser admission/read probes, without editing saved approvals, wiping data or replaying uncertain external writes. A frontend-only rollback is permitted only with documented compatibility against the current backend; otherwise restore the tested pair. Keep backend migration/DR gates and reconcile unknown provider outcomes through existing approved server workflows. Do not invent a prior successful production pair where none is recorded.

Compression-size metadata is a measured estimate, not an integrity hash. The local and container Node distributions produced different gzip lengths for identical raw hashes; verification therefore uses the canonical raw bytes/path set and retains the unchanged manifest. Actual manifest hash and served raw asset hashes must match the tested artifact.
