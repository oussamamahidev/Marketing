# What you must supply manually

For an ordered setup checklist, follow [complete real backend setup, step by step](manual-live-setup.md).

The one-command Docker setup is complete for **local infrastructure**. You manually provide external accounts/contracts and production operating decisions. Docker cannot create your Maroc Affiliate identity credentials, Meta authorization, commerce services, protected token storage or billed LLM account.

There is also remaining **application composition work**. The normal `main:create_app` currently composes database, Redis admission, identity verification, health and telemetry. The normal app now installs the authoritative proposal context loader when all four commerce adapters are configured, an optional concrete OpenAI provider when explicitly enabled with complete configuration, and the Meta gateway/protected vault from configured installed factories. Real credentials, reachable services and deployment KMS/OAuth handoff remain necessary. See [the current curl setup](manual-backend-curl.md). The QA simulator composition is an isolated test harness and must not be used as live production composition.

## Local infrastructure: no manual passwords or host services

Run `./scripts/dev-up.sh`. It generates local PostgreSQL/Redis credentials, network URLs, isolated JWT/OAuth signing keys and missing local operating settings, then applies migrations and starts API/worker/Beat. Business defaults retain the owner's approved MAD configuration. Keep `.env` and `.docker-local/` private; edit `.env`, never the derived files. Rerun the launcher after edits.

You do not manually install or start PostgreSQL, Redis, Python, uv, Uvicorn or Celery. No real Meta account is seeded, no fake published campaign is created, and no default LLM response is fabricated.

## Identity: existing active settings

Ask the Maroc Affiliate identity owner for the exact values:

```dotenv
IDENTITY_JWT_ISSUER=<exact trusted issuer>
IDENTITY_JWT_AUDIENCE=<exact audience for marketing-ai>
IDENTITY_JWT_HS256_SECRET=<protected shared HS256 signing key>
```

These are **existing consumed settings**. The current verifier supports fixed HS256; a JWKS/RS256 issuer needs an explicitly implemented verifier adapter, not another environment string. Arrange key rotation/distribution with the identity service owner.

Valid tokens carry `iss`, `aud`, `sub` as a UUID, `seller_id` as a UUID, valid expiry and the approved roles/permissions. Roles: `ads_viewer`, `ads_manager`, `ads_approver`, `ads_admin`. Permissions: `ads.read`, `ads.manage`, `ads.approve`, `ads.admin`. The backend verifies ownership and permissions; the browser must not create or sign tokens. A frontend login/refresh service and the F01 host-session bridge must be supplied by the existing platform. Optional `SMOKE_AUTH_TOKEN` is a short-lived authorized token for manual smoke checks, not an authentication bypass.

## Commerce: existing active settings, plus composition

Ask the corresponding service owners for real network-reachable origins, service credentials, contract-compatible responses and media host allowlists:

```dotenv
CATALOG_SERVICE_BASE_URL=<trusted Catalog origin>
INVENTORY_SERVICE_BASE_URL=<trusted Inventory origin>
ORDERS_SERVICE_BASE_URL=<trusted Orders origin>
CONTENT_HUB_SERVICE_BASE_URL=<trusted Content Hub origin>
INTERNAL_SERVICE_IDENTITY=<protected service-to-service identity>
INTERNAL_READ_TIMEOUT_SECONDS=<owner-approved positive deadline>
INTERNAL_READ_MAX_RETRIES=<owner-approved nonnegative safe-read retry count>
CONTENT_HUB_APPROVED_STORAGE_HOSTS=["<approved media hostname>"]
```

Uncomment/add only when supplying complete real values. Do not paste angle-bracket examples verbatim. Origins must be HTTP(S), without embedded credentials, arbitrary paths, queries or fragments. `localhost` refers to the calling container: use DNS reachable from Docker. If these services run on your machine, plan a supported host-gateway route; they are separate Maroc Affiliate services, not included or invented by this stack.

Catalog must expose the authorized product and margin; Inventory must expose current available stock; Orders must supply attributed, aggregate delivered/returned/cancelled outcomes; Content Hub must supply approved creative metadata and allowed media origins. Samples need enough orders to support confidence statements. Real profitability requires attributed commerce data; Meta conversion numbers do not replace delivered-order results.

For proposal generation/publication, compose `ProductAdvertisingContextService` with all four read adapters and expose a loader with `load(...)` at `app.state.ai_context_loader`. Diagnosis already constructs its normal SQL/Catalog/Inventory reader where settings permit; an optional custom `analysis_context_reader` must still honor seller scope. No commerce adapter may be used for writes by the AI.

## Meta: accounts, OAuth and protected token vault

You must arrange:

- A Meta developer app, Business verification and the applicable review/permissions for `ads_read` and `ads_management`.
- Real app credentials and registered OAuth redirect/callback origin, owned by the OAuth/provider integration.
- Authorized seller business, ad account and the page/creative resources required by the actual adapter contract.
- A real MCP/API service that implements the repository's allowlisted gateway contract. `META_MCP_BASE_URL` is an MCP origin, not an arbitrary substitute for `graph.facebook.com`.
- A protected envelope-encryption/secret-manager implementation and credential resolver. Access tokens must stay in this vault, never in browser state, campaign payloads or a global plaintext Meta token environment variable.

Existing active configuration:

```dotenv
META_MCP_BASE_URL=<credential-free trusted MCP origin>
META_CREDENTIAL_RESOLVER_FACTORY=<trusted installed module:callable>
META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE=<actual owner/provider-approved capacity>
```

`META_CREDENTIAL_RESOLVER_FACTORY` must resolve a callable that accepts Settings and returns the protected-vault credential resolver. It must be installed in the image; a string does not implement a resolver. The worker uses this factory for real campaign reads. Local capacity is only a demonstration value and must be replaced before enabling real account synchronization. Existing OAuth state secret/TTL are generated for local use; production supplies protected values and an approved lifetime.

Current composition consumes `META_TOKEN_VAULT_FACTORY` and the existing MCP/resolver settings. The factory must supply `EnvelopeTokenVault`; a configured gateway exposes reads by default, with mutations additionally requiring `META_LIVE_WRITES_ENABLED` and SQL admission. Remaining code: deployment-specific KMS/secret-manager factory and external OAuth code exchange/callback/account-linking handoff through the existing connection completion use case. The current routes expose start/list/disconnect and account/insight reads, but no browser OAuth code-exchange callback route. Meta App ID/secret/redirect settings are **not currently defined as consumed Settings keys** in this backend. Do not assume adding guessed app-ID or global access-token keys enables OAuth.

Publication must retain deterministic policy, approval of the exact payload, stock/budget revalidation, protected SQL kill-switch enforcement, idempotency and unknown-outcome reconciliation. No real campaign was published as part of Docker verification.

**Your USD-denominated Meta account cannot publish under the approved MAD-only policy.** Supply an eligible MAD account or obtain a separate approved design for currency/FX support. Changing `PLATFORM_CURRENCY` to USD or disabling mismatch validation is not supported. Advertising FX remains explicitly outside the MVP.

## LLM recommendation and what is still missing

A practical starting choice is **OpenAI `gpt-5.4-mini`**, preferably the documented snapshot `gpt-5.4-mini-2026-03-17` for repeatable evaluations. This is a project recommendation, not measured Maroc Affiliate quality. Official documentation confirms Responses support, Structured Outputs and a no-reasoning mode suitable for a bounded structured task. Standard text pricing checked on 2026-10-11 is **$0.75 / 1M input tokens** and **$4.50 / 1M output tokens**, before applicable regional/tool charges. See the [official model page](https://developers.openai.com/api/docs/models/gpt-5.4-mini) and [Structured Outputs guide](https://developers.openai.com/api/docs/guides/structured-outputs). Model access and request limits depend on your API project; verify them in that project.

Manually create/use a billed OpenAI API project, enable access to the selected model, obtain a project API key and choose provider spending/rate controls. A ChatGPT login is not an API credential. Keep the provider key on the backend only. Docker will call a hosted model; no local GPU or model download is needed for this choice.

**Current implementation status:** a concrete `OpenAiTransport` now calls the Responses API over the existing HTTP client. Typed `OPENAI_ENABLED`, `OPENAI_API_KEY`, `OPENAI_MODEL`, optional effort and explicit MAD-centime tariff settings are consumed. Enablement defaults false; no model/tariff/credential is fabricated. Existing graph validation remains authoritative. This connection has not been verified against a billed real model; daily-cost D02/D03 findings still block acceptance. See [manual curl setup](manual-backend-curl.md).

The following setup/acceptance work must accompany your key (the HTTP transport/composition now exist):

1. Fill the new typed provider entries in `.env` with the real key/model and approved integer MAD-centime input/output tariffs plus an effective tariff version.
2. Verify the concrete transport's `complete_json(...)` contract using the selected provider. Use the concrete JSON mode with application schema validation and preserve the existing Pydantic validation, configured retry ceiling, timeouts and token limits. Handle refusals, incomplete output and provider errors explicitly. Do not expose executable write tools.
3. Compute and return actual token usage, selected model version and **integer MAD centimes** for cost accounting. Obtain owner-approved model pricing/cost tariff in MAD and its effective version; no invented USD→MAD rate. This operational AI cost calculation does not introduce advertising FX support.
4. The normal lifespan composes `LlmClient(OpenAiTransport)` and the authoritative proposal loader when their complete settings enable them; verify real seller inputs, cleanup and error behavior. URLs/keys do not create business resources or complete OAuth.
5. Evaluate French/Arabic/Darija ad copy, grounded diagnosis, instruction injection, malformed JSON, token/deadline and daily cost boundaries with real inputs. Evaluate within the existing 20,000 input / 2,000 output token and 60-second per-request limits; do not silently raise approved limits to fit a provider.

The 10 MAD daily seller cost ceiling and cost admission/reservation must remain authoritative. A model recommendation cannot certify those controls. The earlier [P00–P21 validation report](qa/P00_P21_BACKEND_VALIDATION_REPORT.md) recorded unresolved publication/reconciliation and AI cost control defects; Docker startup does not close those findings. Repair and rerun the affected lifecycle checks before real ad spend.

## Browser, monitoring and production settings

| Group                     | What you supply                                                                                                                                                                                                                          |
| ------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Browser access            | Exact `CORS_ALLOW_ORIGINS` JSON array; public frontend API origin; host login/session bridge. Never expose backend signing/provider keys as `VITE_*`.                                                                                    |
| Real identity smoke       | Optional `SMOKE_AUTH_TOKEN` issued by the configured identity service.                                                                                                                                                                   |
| Traces                    | OTLP destination, sampling, queue/batch/deadline settings for the existing P21 integration.                                                                                                                                              |
| Error tracking            | Protected `SENTRY_DSN` and approved sample rate, if used.                                                                                                                                                                                |
| Protected metrics         | `METRICS_ENABLED`, protected `METRICS_BEARER_TOKEN`, collection interval/deadline and scraper configuration, if used.                                                                                                                    |
| Alerts                    | Owner-approved windows/hold duration/minimum events and publish/reconciliation/Meta/DB/worker/AI/cost thresholds; runbook URL and alert delivery destination. No automatic policy values have been invented.                             |
| Production database/Redis | Protected TLS endpoints/ACL credentials, separate DB runtime/migration roles, measured connection/worker capacity and deadlines. The local stack is not a production capacity prescription.                                              |
| Deployment                | Existing Docker-host deployment/protected GitHub environments, registry/SSH/runtime secret injection, staging checks and manual promotion of the tested immutable digest after reviewer approval.                                        |
| Backup/recovery           | Real protected storage and encryption provider, PostgreSQL backup/PITR/WAL arrangement meeting approved RTO/RPO, restore authority/network isolation, safe real backup and measured restore drills. Named volumes alone are not backups. |

The full consumed settings inventory is `core/config.py` and `.env.example`; business numeric policy is `BUSINESS_CONSTANTS.md`. Feature groups can require complete configuration when enabled. Leave optional features disabled until their settings, code dependencies and external services are ready. Production request/body/pool/worker/health/backup settings require their owner's measured decisions; automatically selected local operating values must be revisited before launch.

## Order for making live workflows work

1. Start and validate the local Docker stack.
2. Connect real identity and verify an authorized tenant-scoped read, then frontend session/CORS.
3. Supply commerce contracts and compose authoritative context loading.
4. Implement/configure the real LLM transport, explicit MAD cost accounting and real-model evaluations.
5. Provision protected Meta token storage, resolver and OAuth handoff; compose the gateway with SQL write controls.
6. Resolve the USD/MAD account mismatch through an eligible account or separately approved financial design.
7. Repair the outstanding backend validation findings and prove proposal → exact approval → controlled publication → reconciliation → analytics in the actual configured environment.
8. Complete production security, monitoring, backups and approved staged deployment.

Infrastructure acceptance is not evidence that live publication, real-model quality, profitability data or disaster recovery is production-ready.
