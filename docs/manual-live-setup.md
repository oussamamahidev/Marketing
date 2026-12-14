# Set up the complete real backend, step by step

Checked against the current source and safe local configuration inventory on 2026-10-11.

PostgreSQL, Redis, migrations, API, worker and Beat already run through Docker. The remaining work has two owners: you/platform service owners supply accounts, credentials and actual business data; engineering completes the missing integrations and closes application findings. Filling `.env` alone cannot implement a service, an OAuth callback or a protected vault.

## 1. Open the existing configuration

```bash
cd /home/oussama/Documents/marketing_ai
chmod 600 .env
nano .env
```

Edit existing entries rather than adding duplicate keys. Keep the generated local database/Redis passwords, URLs, identity keys and approved business constants. Do not replace `.env` with `.env.example` or source it as shell code. Put secrets directly in this ignored local file or the deployment secret manager; do not send them in chat or put them in frontend `VITE_*` variables.

While prerequisites are being collected, keep:

```dotenv
OPENAI_ENABLED=false
META_LIVE_WRITES_ENABLED=false
```

The separately persisted administrative Meta-write control is also currently disabled. These are two separate write gates.

## 2. Obtain the actual Maroc Affiliate service contracts

Ask your platform supervisor/service owners for this integration pack:

| Required item                            | Who supplies it              | Why it is needed                                                              |
| ---------------------------------------- | ---------------------------- | ----------------------------------------------------------------------------- |
| Catalog origin and response contract     | Product/Catalog owner        | Authorized product, price and gross margin                                    |
| Inventory origin and response contract   | Inventory owner              | Current available units and warehouse count                                   |
| Orders origin and response contract      | Orders owner                 | Product outcome samples and campaign-attributed delivered/returned aggregates |
| Content Hub origin and response contract | Content Hub owner            | Seller-owned approved creative and media metadata                             |
| Service-to-service identity              | Platform integration owner   | Authenticate internal reads                                                   |
| Exact allowed media hostnames            | Content Hub/storage owner    | Validate approved creative media origins                                      |
| Read deadline and retry allowance        | Integration/operations owner | Explicit positive timeout and nonnegative retry count                         |
| Actual seller/product/creative IDs       | The same platform owners     | Select real resources owned by the authorized seller                          |
| JWT contract and real seller bearer      | Identity owner               | Authenticate the same seller whose resources are read                         |

A copy-ready request, containing no secret values:

> Please provide the Docker-reachable origins and API contracts for Catalog, Inventory, Orders and Content Hub; a service identity through our approved secret channel; approved media hostnames; read timeout/retry values; the platform JWT issuer/audience/algorithm; and a real seller with an eligible product, approved creative and attributed order data. The current advertising adapters use seller-scoped `/v1/sellers/...` read routes.

If these services do not exist yet, they must be implemented or the adapters must be updated to the actual platform contracts. A URL pointing at a nonexistent service cannot enable the workflow. Real services can run in containers on a reachable Docker network; they are not automatically created by this repository's backend launcher.

## 3. Configure commerce with the supplied real values

The keys below already exist. Their blank values are intentional while the integrations are unavailable. Fill them with the actual values from step 2; this is an inventory, not a block to paste over populated configuration:

```dotenv
CATALOG_SERVICE_BASE_URL=
INVENTORY_SERVICE_BASE_URL=
ORDERS_SERVICE_BASE_URL=
CONTENT_HUB_SERVICE_BASE_URL=
INTERNAL_SERVICE_IDENTITY=
INTERNAL_READ_TIMEOUT_SECONDS=
INTERNAL_READ_MAX_RETRIES=
CONTENT_HUB_APPROVED_STORAGE_HOSTS=[]
```

Origins contain only scheme, host and optional port, for example a real `https://catalog.your-company-domain` origin. Do not append `/v1`, product paths, query strings or credentials. `localhost` from inside the app container points at the app container. Choose addresses reachable from the app and worker. A host-based service requires an explicitly configured host-gateway route; a sibling Compose project needs an explicitly shared/reachable network.

The media setting is a JSON array of hostnames, such as the actual host portion of the creative's `media_url`, without `https://` or a URL path. Read timeout must be a positive integer; retry allowance must be a nonnegative integer. Their deployment values must come from the integration owner, not a guessed business default.

These are the current source contracts. A 200 response with a different JSON shape is not sufficient:

| Adapter         | Actual GET path appended to its origin                              | Required facts                                                                              |
| --------------- | ------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| Catalog         | `/v1/sellers/{seller_id}/products/{product_id}`                     | Matching IDs, `name`, integer `price_centimes`, non-float `gross_margin_pct`                |
| Inventory       | `/v1/sellers/{seller_id}/products/{product_id}/inventory-summary`   | Matching IDs, integer `available_units`, `warehouse_count`                                  |
| Orders/product  | `/v1/sellers/{seller_id}/products/{product_id}/order-outcomes`      | Matching IDs, `orders_in_sample`, cancellation/return rates                                 |
| Content Hub     | `/v1/sellers/{seller_id}/creatives/{creative_id}`                   | Matching IDs, `name`, approved `media_url`, `media_type`, `status`                          |
| Orders/campaign | `/v1/sellers/{seller_id}/campaigns/{campaign_id}/commerce-outcomes` | Reporting dates, attribution and delivered/returned order aggregates under the P16 contract |

The backend sends `X-Service-Identity` and `X-Seller-ID` on these reads. Compare exact response validation in the [P06 integration guide](learning/P06-read-only-core-adapters.md) and [P16 Orders contract](architecture/p16-orders-analytics-contract.md). Engineering adapts mismatched platform contracts; do not substitute fake responses and call them real integration.

When all four adapters are fully configured, the normal API composes the product advertising context loader. An origin alone does not establish that its service is reachable or authorized.

## 4. Integrate real platform identity

For local infrastructure verification, retain the generated local identity. It is not a real platform login and its synthetic seller UUID must not be used to access another seller's real data.

When connecting real platform resources, obtain the exact values from the identity owner and replace these existing keys:

```dotenv
IDENTITY_JWT_ISSUER=
IDENTITY_JWT_AUDIENCE=
IDENTITY_JWT_HS256_SECRET=
```

The current verifier accepts HS256. If the platform issues RS256/JWKS or another algorithm, engineering must implement that verifier integration before switching identity. There is no consumed `JWKS_URL` setting that makes it work automatically.

Use a platform-issued bearer with matching seller UUID, valid expiry and the required roles/permissions. A manager needs `ads.manage`, an approver needs `ads.approve`, and platform admin additionally needs its trusted claim. The local token helper deliberately refuses a real identity deployment. Switching identity also requires adapting manual scripts that currently mint local tokens; an optional `SMOKE_AUTH_TOKEN` supports the Docker smoke helper with real identity.

## 5. Obtain the Meta accounts and app configuration

Arrange a Meta developer app with Marketing API access and an authorized seller business/ad account. Meta's [official Business SDK setup](https://github.com/facebook/facebook-python-business-sdk#pre-requisites) documents app registration and Marketing API access authorization. Follow the current app dashboard's applicable permission, verification and review requirements.

This project's connection contract uses `ads_read` and `ads_management`. Obtain the actual app ID, app secret, exact approved OAuth redirect and the page/creative/conversion assets required by the selected campaign setup. App credentials belong to the OAuth integration's protected configuration. This backend does not currently consume app-ID or app-secret Settings keys; the trusted OAuth implementation owns those credentials.

The authorized ad account must report `MAD` under the binding MVP policy. Confirm its actual currency before attempting publication; a non-MAD account is blocked. Do not change the platform currency or disable the currency check to make an incompatible account pass.

## 6. Complete the Meta bridge, protected vault and OAuth handoff

Engineering/integration work must supply:

| Component                  | Required behavior                                                                                                                                                  |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Compatible Meta bridge     | Serve the repository's actual `/tools/call` HTTP contract and allowlisted account, insights, create-paused, status and reconciliation operations                   |
| Protected credential vault | Construct `EnvelopeTokenVault` backed by durable secret storage and a real encryption/key-management implementation                                                |
| Credential resolver        | Resolve an authorized protected reference to its credential for both API and worker, without exposing tokens in responses/logs                                     |
| Trusted OAuth handoff      | Verify the bound state/session, exchange the code, store credentials securely, retrieve authorized accounts and invoke the existing connection completion use case |

The bridge is a separately implemented/provisioned service. `META_MCP_BASE_URL` is its credential-free origin; setting it to `https://graph.facebook.com` does not translate the custom tool protocol into Meta Graph API calls. A generic MCP server is not automatically compatible with this repository's `/tools/call` request/response contract.

There is currently no public OAuth code-exchange callback/account-linking route. Starting a state through `/meta/connections/start` does not finish connecting an account. The protected vault and resolver must share durable credential references across API and worker containers.

After the implementations are installed in the Docker image, engineering supplies the actual values for:

```dotenv
META_MCP_BASE_URL=
META_TOKEN_VAULT_FACTORY=
META_CREDENTIAL_RESOLVER_FACTORY=
META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE=
META_LIVE_WRITES_ENABLED=false
```

The two factories are Python `module:callable` paths to installed code, not API keys or arbitrary names. The vault factory accepts Settings and returns `EnvelopeTokenVault`; the resolver factory accepts Settings and returns an object implementing `resolve(reference)`. Leave these keys empty until the implementations exist. Select the read capacity from the real provider/bridge agreement; the generated local demo capacity is not a measured Meta quota.

The launcher already creates local `META_OAUTH_STATE_SIGNING_SECRET` and `META_OAUTH_STATE_TTL_SECONDS`. Real deployment supplies protected signing material and an approved lifetime. Meta access tokens belong in the vault, not a global plaintext `.env` access-token entry.

This step is complete only when an actual authorized connection/account can be read for the actual seller and its MAD currency confirmed.

## 7. Prepare OpenAI without making a paid call

Create/use an OpenAI API project, configure API billing/credits and create a project key through the [official quickstart](https://developers.openai.com/api/docs/quickstart). Save it directly in local `.env`. The existing backend has the HTTP transport; no host SDK install or model download is required for it.

For an initial evaluated candidate, use `gpt-5.4-mini-2026-03-17` with reasoning effort `none`. The [official model page](https://developers.openai.com/api/docs/models/gpt-5.4-mini) lists Responses support, that snapshot and `none` support. Standard text rates checked on 2026-10-11 are $0.75 per million input tokens and $4.50 per million output tokens, excluding applicable uplifts. This is a starting recommendation, not a measured guarantee of Darija/French/Arabic quality or successful project-specific output.

Update the existing model/key entries, keeping enablement false until tariff and application acceptance are ready:

```dotenv
OPENAI_ENABLED=false
OPENAI_API_KEY=
OPENAI_MODEL=gpt-5.4-mini-2026-03-17
OPENAI_REASONING_EFFORT=none
LLM_INPUT_COST_CENTIMES_PER_MILLION_TOKENS=
LLM_OUTPUT_COST_CENTIMES_PER_MILLION_TOKENS=
LLM_COST_TARIFF_VERSION=
```

This document does not change your actual `.env` or choose a business tariff. The two tariff values must be approved positive integers in **MAD centimes per million tokens**. They are not dollar amounts, per-token costs or ad budgets. Record an effective tariff version chosen by the owner.

For an owner-approved USD-to-MAD rate `R` and the standard text rates above, the input estimate is `ceil(75 × R)` and output estimate is `ceil(450 × R)` centimes per million tokens, before owner-approved uplifts. Do not invent `R`; obtain/approve the operating tariff. The existing transport rounds the final token-cost sum up to centimes. This estimates operating AI cost and does not add advertising currency conversion.

The existing seller ceiling remains controlled by `MAX_LLM_COST_PER_SELLER_PER_DAY_MAD`. Atomic reservation and failed-attempt accounting findings must be fixed/validated before relying on that ceiling for billed generation. Once those conditions and real inputs are ready, explicitly switch `OPENAI_ENABLED=true` and restart. No billed provider request is authorized or executed by merely reading this guide.

## 8. Close the remaining backend implementation findings

These are engineering tasks, not values you should invent for `.env`. The earlier [backend validation report](qa/P00_P21_BACKEND_VALIDATION_REPORT.md) recorded:

| Finding/work                                                | Required acceptance                                                                                                   |
| ----------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| D01: consumed approval loses decision metadata              | Preserve decision actor/time; complete normal, partial and ambiguous publication persistence/recovery                 |
| D02: concurrent AI cost admission                           | Atomic seller reservation/settlement shared by proposal, diagnosis and assistant paths                                |
| D03: failed structured-output attempts miss cost accounting | Persist all attempt usage/cost and cumulative retries, including runs with no draft                                   |
| D04: weaker stock validation at dispatch                    | Apply the full fresh advertising eligibility policy before publication/resume                                         |
| D06: publication failure metric                             | Record failed/uncertain outcomes accurately without double counting                                                   |
| Scheduled reconciliation absent                             | Register and compose the real stale-execution recovery task in Celery/Beat with protected gateway and existing limits |
| Real Meta OAuth/vault/bridge                                | Complete the integrations from step 6 and prove tenant/account authorization                                          |

This is the outstanding acceptance list from the historical report, not a new claim that those defects were reproduced in this setup session. D05 database connectivity mapping now has real outage/recovery evidence in the [104-call guide validation](qa/BACKEND_CURL_GUIDE_VALIDATION.md). Infrastructure verification does not close the other application findings.

## 9. Restart Docker after complete configuration changes

```bash
./scripts/dev-up.sh
./scripts/dev-status.sh
./scripts/dev-check.sh
```

The launcher preserves volumes and regenerates protected runtime files from `.env`; edit `.env` rather than `.docker-local/runtime.env`. Required enabled configuration errors must be corrected, not bypassed by disabling validation. The status command lists missing configuration names without printing secrets; it is not a provider connectivity or successful business-flow certificate.

For real identity, use the correct platform token before authenticated checks; the local curl inventory scripts deliberately reject real identity minting. A valid OpenAI key alone cannot create product records, a connected Meta account or a campaign.

## 10. Run one actual complete seller journey

After the integrations and application fixes pass their acceptance, use the [real curl guide](manual-backend-curl.md) with real owned resource IDs and an authorized bearer. Keep separate proposal, approval, campaign, thread and operation IDs.

1. Authenticate the actual seller and retrieve its authorized MAD ad account.
2. Read an actual eligible product and approved creative through the four authoritative services.
3. Generate one unpublished proposal; inspect the full payload and actual token/cost receipt.
4. Request approval and approve the exact reviewed payload with an authorized approver.
5. Only after all write prerequisites are accepted and the operation is deliberately authorized, enable the configured Meta mutation capability and release the administrative write barrier through its versioned admin API.
6. Publish once with a retained idempotency key; confirm a completed execution with real external IDs and initially PAUSED objects. An EXECUTING or RECONCILIATION_REQUIRED state is pending work, not success.
7. Deliberately exercise approved pause/resume with the same key on retry. Resume can start actual ad spend.
8. Observe the real Meta performance and attributed Orders synchronization, then reconcile persisted snapshots against known real data.
9. Read analytics and diagnosis with a valid reporting period and sufficient campaign history. Missing/insufficient data must stay explicit.
10. Use the actual returned campaign ID for assistant explanation, metrics and advice; confirm successful terminal operations, not merely HTTP 200 SSE.

Do not enable live writes merely to remove a 503 during setup. Enabling `.env` capability and releasing the SQL administrative barrier are separate actions; both still require policy, account authorization and exact approval. This guide performs neither action.

## 11. Complete deployment operations before production launch

The local Docker stack can remain the development environment. Production additionally needs its approved database/Redis capacity and protected access, real identity/key rotation, exact frontend CORS, provider quota, rate/body settings, metrics/exporters/alert thresholds, and protected backup/PITR plus measured restore drills. Use [manual integration operations](manual-integrations.md), [deployment guide](deployment/deployment.md) and the P22/P23 documentation for those deployment-specific decisions. A local named volume is not a backup plan.

## What to do first with the resources you have now

You previously confirmed that the real commerce URLs, Meta connection and OpenAI key are not available. Start by obtaining the platform integration pack in step 2 and preparing the OpenAI project/key in step 7. Arrange the Meta app/account assets in parallel with the platform work. Leave missing inputs blank and integrations disabled until their real prerequisites exist. The code work in steps 6 and 8 must accompany those manual inputs before the full seller journey can be accepted.
