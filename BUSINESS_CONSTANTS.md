# BUSINESS_CONSTANTS.md — Binding Numeric Limits (single source of truth)

Every prompt phrase such as "configured maximum", "threshold", "limit", "cadence", or "boundary" resolves against this file.

**Rules for the coding agent:**

1. Never invent a value that belongs here. If a constant is unset, fail startup with a clear configuration error.
2. Load these through `core/config.py` with typed validation. No literals scattered in domain or infrastructure code.
3. Any policy in `domain/advertising/policies.py` must reference a named constant, never a magic number.
4. Tests must assert behaviour **at** the boundary, **below** it, and **above** it, using the named constant — not a hard-coded copy.

## Configuration status and ownership

The product owner approved all values below as the finalized initial MVP configuration on 2026-09-20. These are MVP defaults/business assumptions, not measured operating guarantees. Revisit them against actual Maroc Affiliate operational data before production launch. Changes belong in this centralized specification and the typed `core/config.py` configuration mechanism; domain logic and tests reference named constants rather than copied numeric values.

`DELIVERY_COST_PER_ORDER_MAD` is an initial business assumption. Replace it with the actual Maroc Affiliate average delivery cost when available through configuration, without changing domain logic. Record the applicable configuration version in profitability snapshots so later changes do not silently rewrite historical results.

Every P00 numeric business limit below is resolved. P03 additionally requires the operational database settings in section 11, whose deployment values are pending an owner decision. `BREAKEVEN_DELIVERED_ROAS` remains intentionally computed per product, not an unset configuration value. Missing or invalid required settings must fail startup; approval requirements cannot be disabled.

---

## 1. Currency and money

| Constant                       | Value                | Notes                                                                                                                        |
| ------------------------------ | -------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| `PLATFORM_CURRENCY`            | `MAD`                | Moroccan dirham. All internal amounts stored as integer minor units (centimes).                                              |
| `MONEY_STORAGE`                | integer centimes     | Never float. Never `Decimal` at the DB boundary.                                                                             |
| `META_ACCOUNT_CURRENCY_POLICY` | reject mismatch      | If the seller's Meta ad account currency is not `MAD`, block publication and surface a clear error. Do not silently convert. |
| `FX_CONVERSION`                | not supported in MVP | Explicitly out of scope.                                                                                                     |

## 2. Budget policy (enforced deterministically in P05, revalidated in P12)

| Constant                             | Value  | Notes                                                          |
| ------------------------------------ | ------ | -------------------------------------------------------------- |
| `MIN_DAILY_BUDGET_MAD`               | `50`   | Below Meta's practical delivery floor, campaigns underdeliver. |
| `MAX_DAILY_BUDGET_MAD`               | `500`  | Hard ceiling for AI-proposed budgets in MVP.                   |
| `MAX_DAILY_BUDGET_PER_SELLER_MAD`    | `2000` | Sum across all that seller's active campaigns.                 |
| `MAX_BUDGET_INCREASE_PCT_PER_ACTION` | `25`   | Caps any single approved increase.                             |
| `MIN_HOURS_BETWEEN_BUDGET_CHANGES`   | `24`   | Prevents thrash and Meta learning-phase reset.                 |
| `BUDGET_CHANGE_REQUIRES_APPROVAL`    | `true` | Non-negotiable. No configuration may disable this.             |

## 3. Product eligibility (COD-specific — this is the differentiator)

| Constant                               | Value | Notes                                                                                                     |
| -------------------------------------- | ----- | --------------------------------------------------------------------------------------------------------- |
| `MIN_STOCK_UNITS_TO_ADVERTISE`         | `20`  | Below this, refuse to create or resume a campaign.                                                        |
| `STOCK_FLOOR_TO_AUTO_PAUSE`            | `5`   | Recommend pause; never auto-pause without approval in MVP.                                                |
| `MIN_GROSS_MARGIN_PCT`                 | `30`  | Margin after COGS, before ad spend and delivery cost.                                                     |
| `MAX_ACCEPTABLE_CANCELLATION_RATE_PCT` | `35`  | COD confirmation failure. Flag the product as high-risk above this.                                       |
| `MAX_ACCEPTABLE_RETURN_RATE_PCT`       | `15`  | Refused-on-delivery counts as a return.                                                                   |
| `MIN_ORDERS_FOR_RATE_CONFIDENCE`       | `30`  | Below this sample size, the AI must state "insufficient data" instead of quoting a rate.                  |
| `DELIVERY_COST_PER_ORDER_MAD`          | `35`  | Owner-approved initial MVP assumption; replace with the actual average through centralized configuration. |

## 4. Profitability definition (P16)

Delivered-order ROAS is the authoritative metric. Meta's reported conversions are informational only.

```
net_revenue      = sum(delivered_order_value) - sum(returned_order_value)
true_cost        = ad_spend + (delivered_orders * DELIVERY_COST_PER_ORDER_MAD) + cogs
delivered_roas   = net_revenue / ad_spend
contribution     = net_revenue - true_cost
```

| Constant                                | Value    | Notes                                                                |
| --------------------------------------- | -------- | -------------------------------------------------------------------- |
| `PROFITABILITY_ATTRIBUTION_WINDOW_DAYS` | `14`     | COD delivery lag means Meta's 7-day window understates truth.        |
| `BREAKEVEN_DELIVERED_ROAS`              | computed | Derived per product from margin and delivery cost. Never hard-coded. |
| `MIN_DAYS_BEFORE_PERFORMANCE_JUDGEMENT` | `3`      | The AI must refuse to diagnose a campaign younger than this.         |

## 5. AI limits (P10, P17, P18)

| Constant                              | Value   | Notes                                                                                                 |
| ------------------------------------- | ------- | ----------------------------------------------------------------------------------------------------- |
| `MAX_GRAPH_STEPS`                     | `12`    | Hard termination. Exceeding it is a failure, not a retry.                                             |
| `MAX_STRUCTURED_OUTPUT_RETRIES`       | `2`     | Then `INVALID_AI_OUTPUT`.                                                                             |
| `LLM_REQUEST_TIMEOUT_SECONDS`         | `60`    |                                                                                                       |
| `MAX_INPUT_TOKENS_PER_RUN`            | `20000` | Truncate authoritative context deterministically, never randomly.                                     |
| `MAX_OUTPUT_TOKENS_PER_RUN`           | `2000`  |                                                                                                       |
| `MAX_AI_PROPOSALS_PER_SELLER_PER_DAY` | `20`    | Abuse and cost control. Returns 429.                                                                  |
| `MAX_LLM_COST_PER_SELLER_PER_DAY_MAD` | `10`    | Circuit-breaks AI generation for that seller when exceeded; the rest of the product stays functional. |
| `MAX_SELLER_INSTRUCTION_CHARS`        | `1000`  | Rejected above this, not silently truncated.                                                          |

## 6. Reliability and reconciliation (P12, P13)

| Constant                               | Value | Notes                                                                                      |
| -------------------------------------- | ----- | ------------------------------------------------------------------------------------------ |
| `IDEMPOTENCY_KEY_TTL_HOURS`            | `72`  |                                                                                            |
| `META_WRITE_TIMEOUT_SECONDS`           | `30`  |                                                                                            |
| `MAX_RETRIES_META_WRITE`               | `3`   | Exponential backoff with jitter. Never retry a write of unknown outcome — reconcile first. |
| `EXECUTING_STATE_STALE_AFTER_MINUTES`  | `10`  | Scanner moves it to `RECONCILIATION_REQUIRED`.                                             |
| `RECONCILIATION_SCAN_INTERVAL_MINUTES` | `5`   |                                                                                            |
| `APPROVAL_PAYLOAD_TTL_MINUTES`         | `30`  | Approval expires; stock and budget are revalidated at publish regardless.                  |

## 7. Synchronisation cadence (P15, P16)

| Constant                              | Value | Notes                                       |
| ------------------------------------- | ----- | ------------------------------------------- |
| `PERFORMANCE_SYNC_INTERVAL_MINUTES`   | `60`  |                                             |
| `PERFORMANCE_SNAPSHOT_RETENTION_DAYS` | `400` |                                             |
| `META_API_RATE_LIMIT_BUFFER_PCT`      | `20`  | Stay this far below Meta's published limit. |
| `SYNC_BACKFILL_MAX_DAYS`              | `30`  |                                             |

## 8. API limits (P14, P20)

| Constant                              | Value | Notes                                |
| ------------------------------------- | ----- | ------------------------------------ |
| `DEFAULT_PAGE_SIZE`                   | `20`  | Must not exceed `MAX_PAGE_SIZE`.     |
| `MAX_PAGE_SIZE`                       | `100` | Hard maximum for paginated requests. |
| `RATE_LIMIT_AUTHENTICATED_PER_MINUTE` | `120` |                                      |
| `RATE_LIMIT_AI_ENDPOINTS_PER_MINUTE`  | `5`   |                                      |
| `SSE_MAX_STREAM_DURATION_SECONDS`     | `300` |                                      |

## 9. Recovery objectives (P23, DR01)

| Constant                      | Value | Notes                                            |
| ----------------------------- | ----- | ------------------------------------------------ |
| `RTO_MINUTES`                 | `60`  | DR01 fails if the measured restore exceeds this. |
| `RPO_MINUTES`                 | `15`  | Drives PITR/WAL retention configuration.         |
| `BACKUP_RETENTION_DAYS`       | `30`  |                                                  |
| `RESTORE_TEST_FREQUENCY_DAYS` | `90`  | An untested backup is not a backup.              |

## 10. External dependency lead times (schedule risk — not code)

These are not configuration. They are calendar risks that block launch regardless of code readiness.

| Item                                                           | Owner         | Lead time                            | Blocks                 |
| -------------------------------------------------------------- | ------------- | ------------------------------------ | ---------------------- |
| Meta Business verification                                     | Product owner | 1-3 weeks                            | P07                    |
| Meta App Review for `ads_management` + `ads_read` scopes       | Product owner | 2-6 weeks, may require re-submission | P08 real accounts, P12 |
| Meta advertising policy review of generated ad copy categories | Product owner | Ongoing                              | P10 acceptance         |
| Managed PostgreSQL + Redis provisioning                        | Engineering   | Days                                 | P03, P15               |

**Start Meta verification and app review at P00, in parallel with P01.** It is the single most likely cause of a finished system that cannot launch.

## 11. Database operational configuration (P03)

The following required settings are owned by the centralized configuration mechanism. Their initial deployment values have not been approved. They intentionally have no runtime defaults; `.env.example` leaves them empty and application startup rejects missing/empty values.

- `DATABASE_URL`: required protected PostgreSQL psycopg connection URL; host tools and deployment secret injection supply the appropriate network address.
- `DATABASE_POOL_SIZE`: positive retained connection count per engine/process.
- `DATABASE_MAX_OVERFLOW`: non-negative additional connection count; unlimited overflow is forbidden.
- `DATABASE_POOL_TIMEOUT_SECONDS`: positive wait limit when the pool is exhausted.
- `DATABASE_CONNECT_TIMEOUT_SECONDS`: positive driver connection timeout.
- `DATABASE_READINESS_TIMEOUT_SECONDS`: positive deadline for the entire database readiness check.

Maximum concurrent pooled connections per process equal pool size plus maximum overflow; multiple app/worker processes multiply that total. Size against PostgreSQL capacity, migration/admin headroom and measured workloads before production. The proposed initial values remain a pending conversation decision, not active configuration. Synthetic values in test fixtures are isolated harness inputs and are not deployment defaults.

## 12. Background worker operational configuration (P15)

The approved synchronization cadence/retention/buffer/backfill values remain in section 7. The following deployment settings have no runtime defaults: configure them explicitly before starting a worker. Empty optional fields disable background composition in the HTTP-only service; worker startup fails clearly if they are unset. Development overlay values are isolated local demonstration settings, not production business assumptions or approved operating guarantees.

- `REDIS_URL`: protected Redis broker/ephemeral coordination URL; use verified `rediss` TLS and ACL credentials in shared environments. No result backend.
- `REDIS_SOCKET_TIMEOUT_SECONDS`: positive bounded connect/socket/readiness deadline.
- `REDIS_LOCK_TTL_SECONDS`: positive lease duration, strictly greater than task hard limit.
- `CELERY_WORKER_CONCURRENCY`: positive process count; configure per environment against database/provider capacity.
- `CELERY_TASK_SOFT_TIME_LIMIT_SECONDS`: positive soft deadline.
- `CELERY_TASK_TIME_LIMIT_SECONDS`: positive hard deadline, greater than soft deadline.
- `CELERY_VISIBILITY_TIMEOUT_SECONDS`: positive broker redelivery timeout, greater than hard deadline and maximum retry countdown (one minute for quota replenishment or the configured Meta timeout, whichever is longer).
- `PERFORMANCE_SYNC_BATCH_SIZE`: positive number of campaign IDs dispatched per page.
- `META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE`: positive provider-approved request capacity per seller/account; apply section 7's buffer before use. Do not infer a real Meta quota from the local demonstration value.
- `META_MCP_BASE_URL`: existing P08 credential-free MCP origin; required for real performance reads.
- `META_CREDENTIAL_RESOLVER_FACTORY`: trusted deployment `module:callable` returning the P08 credential resolver backed by the P07 protected vault. Required when synchronizing real campaigns, together with `META_MCP_BASE_URL`; no plaintext/test vault fallback.

Retries use `MAX_RETRIES_META_WRITE` as the existing bounded integration retry ceiling and `META_WRITE_TIMEOUT_SECONDS` as the existing provider read deadline; each sync attempt makes at most one HTTP request so all retries consume the distributed rate budget. These existing names are retained for compatibility. Sync observations use UTC cadence buckets and record provider reporting dates explicitly; daily cumulative Meta metrics must not be summed across observation buckets.

## 13. Existing identity and integration configuration (P04–P08)

These names are already implemented in the centralized typed `Settings` model. This section documents their responsibilities for the learning guides; it selects no new values, changes no approved business limit, and creates no configuration outside `core/config.py`. Required identity values must be supplied at startup. Optional integration configuration enables adapter construction only when all required dependencies for the feature are supplied; environment values alone do not compose a production vault, gateway or AI provider.

- `IDENTITY_JWT_ISSUER`: required trusted platform issuer, compared exactly during verification.
- `IDENTITY_JWT_AUDIENCE`: required intended audience for this service.
- `IDENTITY_JWT_HS256_SECRET`: required protected key for the current fixed HS256 verifier; production distribution/rotation belongs to the identity integration.
- `META_OAUTH_STATE_SIGNING_SECRET`: optional protected state-signing key; configure together with the state lifetime before enabling connection start.
- `META_OAUTH_STATE_TTL_SECONDS`: optional positive OAuth state lifetime, paired with the signing key; not the campaign approval lifetime.
- `CATALOG_SERVICE_BASE_URL`: optional trusted credential-free Catalog origin.
- `INVENTORY_SERVICE_BASE_URL`: optional trusted credential-free Inventory origin.
- `ORDERS_SERVICE_BASE_URL`: optional trusted credential-free Orders origin.
- `CONTENT_HUB_SERVICE_BASE_URL`: optional trusted credential-free Content Hub origin.
- `INTERNAL_SERVICE_IDENTITY`: protected service identity shared by the read-only commerce adapters.
- `INTERNAL_READ_TIMEOUT_SECONDS`: optional positive deadline required to construct internal read adapters.
- `INTERNAL_READ_MAX_RETRIES`: optional nonnegative bounded safe-read retry count required to construct adapters.
- `CONTENT_HUB_APPROVED_STORAGE_HOSTS`: tuple of approved media hosts for Content Hub metadata validation; configure through the typed settings mechanism.

The existing `META_MCP_BASE_URL` is documented in section 12 and is also the P08 Meta gateway origin. Internal service origins are validated as HTTP(S) origins without embedded credentials, query strings or arbitrary paths. Protected identity values are excluded from settings representations and safe error output. Local demonstration values remain confined to the development configuration; real deployment values must follow the service-owner contract.

## 14. HTTP security configuration (P20)

- `MAX_REQUEST_BODY_BYTES`: required positive maximum encoded HTTP body size before JSON parsing; no runtime default. Initial value awaits an owner decision. Synthetic test values are harness inputs, not deployment policy. Media uploads do not pass through this JSON API.
- `CORS_ALLOW_ORIGINS`: JSON array of exact HTTP(S) frontend origins, empty by default. Wildcards, credentials, paths, queries and fragments are rejected. Staging/production origins require HTTPS. Empty denies all browser Origin requests; CLI/service requests without Origin still require bearer authorization.
- The existing authenticated request limit applies to both seller and seller/principal buckets, shared across routes. AI message, generation and diagnosis requests also consume the existing AI per-minute limit in both scopes. Redis UTC minutes define the window; rejected admissions consume neither bucket. Redis failure/unset integration denies authenticated requests with canonical dependency-unavailable errors. Health and OAuth callback routes retain their existing authentication contracts.

The window is a fixed calendar minute, not a sliding minute; requests at either side of a minute boundary can burst. Redis restart loses ephemeral counters, but PostgreSQL AI cost and approval controls remain authoritative. Protect Redis from eviction and untrusted access; supply explicit Redis URL/socket configuration before using authenticated API routes. No in-process production fallback.

## 15. Observability operational configuration (P21)

The P21 reply supplied the existing business constants again; it did not approve
new alert thresholds, sample rates, exporter queue bounds or collection cadences.
These deployment values remain unset, with no numeric defaults. Typed Settings
requires a complete configuration when its capability is enabled; monitoring
rule generation refuses disabled/incomplete policy. All earlier approved values
remain unchanged. Synthetic values in tests are harness inputs only.

- `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT`: optional explicit OTLP/HTTP traces URL;
  HTTPS in shared environments, no userinfo/query/fragment. Empty disables export.
- `OTEL_TRACES_SAMPLE_RATE`: required sampling probability in [0, 1] with traces;
  locally controlled ratio sampling, remote sampled flags do not bypass policy.
- `TELEMETRY_MAX_QUEUE_SIZE`, `TELEMETRY_MAX_EXPORT_BATCH_SIZE`: positive bounded
  export queue/batch counts; batch cannot exceed queue. Sentry also requires queue size.
- `TELEMETRY_SCHEDULE_DELAY_SECONDS`, `TELEMETRY_EXPORT_TIMEOUT_SECONDS`: positive
  batch cadence and export deadline; Sentry also requires the latter for shutdown.
- `SENTRY_DSN`: optional protected HTTPS DSN; empty disables error export.
  `SENTRY_SAMPLE_RATE`: explicit error sampling probability in [0, 1] when enabled.
- `METRICS_ENABLED`: defaults false; enables a protected internal scrape endpoint.
  `METRICS_BEARER_TOKEN`: independent protected scrape credential, never a seller token.
- `OBSERVABILITY_COLLECTION_INTERVAL_SECONDS`, `OBSERVABILITY_COLLECTION_TIMEOUT_SECONDS`:
  explicit positive background observation cadence/deadline when metrics is enabled;
  Redis URL/socket configuration is also required. Queries only observe SQL/Redis state.
- `ALERTS_ENABLED`: defaults false. True requires all following policy fields.
- `ALERT_WINDOW_SECONDS`, `ALERT_FOR_SECONDS`: positive rolling observation window
  and persistence period; these are operational alerts, not business retry cadences.
- `ALERT_MIN_EVENTS`: positive evidence count for publish/AI failure ratios.
- `ALERT_PUBLISH_FAILURE_RATIO`, `ALERT_AI_FAILURE_RATIO`, `ALERT_DB_SATURATION_RATIO`:
  ratios in [0, 1]; alert when observed ratio is strictly above policy.
- `ALERT_RECONCILIATION_BACKLOG`, `ALERT_META_RATE_LIMIT_EVENTS`, `ALERT_WORKER_BACKLOG`:
  nonnegative counts; alert when observed count is strictly above policy.
- `ALERT_LLM_COST_SPIKE_MAD`: positive exact MAD amount over the observation window;
  aggregate reported provider cost, distinct from the seller SQL spending ceiling.
- `PROMETHEUS_SCRAPE_INTERVAL_SECONDS`, `PROMETHEUS_SCRAPE_TIMEOUT_SECONDS`: explicit
  positive cadence/deadline; timeout cannot exceed interval.
- `PROMETHEUS_METRICS_TARGET`: explicit private host:port served through HTTPS;
  renderer outputs no inline credential. Mount a separate scrape-token file.
- `MONITORING_RUNBOOK_BASE_URL`: explicit documentation URL pointing to the deployed
  alert-response runbook; alert annotations append its named incident anchor.

Protocol conversions (MAD to centimes, seconds to milliseconds), fixed label
vocabularies and boolean switches do not select new traffic/spending limits.
Alerts are operational evidence and must never trigger an unapproved Meta write.

Individual configuration declarations for validation/documentation references:

- `TELEMETRY_MAX_QUEUE_SIZE`: positive bounded exporter queue size; required by enabled tracing/Sentry.
- `TELEMETRY_MAX_EXPORT_BATCH_SIZE`: positive export batch count not exceeding queue size; required by traces.
- `TELEMETRY_SCHEDULE_DELAY_SECONDS`: positive batch export cadence; required by traces.
- `TELEMETRY_EXPORT_TIMEOUT_SECONDS`: positive export/shutdown deadline; required by tracing/Sentry.
- `SENTRY_SAMPLE_RATE`: explicit error sampling probability in [0, 1]; required by Sentry.
- `METRICS_BEARER_TOKEN`: protected independent scrape credential; required by metrics.
- `OBSERVABILITY_COLLECTION_INTERVAL_SECONDS`: positive background observation cadence; required by metrics.
- `OBSERVABILITY_COLLECTION_TIMEOUT_SECONDS`: positive whole-observation deadline; required by metrics.
- `ALERT_WINDOW_SECONDS`: positive alert observation window; required by enabled alerts.
- `ALERT_FOR_SECONDS`: positive persistence period before firing; required by enabled alerts.
- `ALERT_MIN_EVENTS`: positive minimum evidence for publish/AI ratios; required by alerts.
- `ALERT_PUBLISH_FAILURE_RATIO`: failure ratio in [0, 1]; required by alerts.
- `ALERT_AI_FAILURE_RATIO`: provider failure ratio in [0, 1]; required by alerts.
- `ALERT_DB_SATURATION_RATIO`: pool usage ratio in [0, 1]; required by alerts.
- `ALERT_RECONCILIATION_BACKLOG`: nonnegative recovery count; required by alerts.
- `ALERT_META_RATE_LIMIT_EVENTS`: nonnegative throttling count; required by alerts.
- `ALERT_WORKER_BACKLOG`: nonnegative ready-message count; required by alerts.
- `ALERT_LLM_COST_SPIKE_MAD`: positive exact aggregate estimated cost over the alert window; required by alerts.
- `PROMETHEUS_SCRAPE_INTERVAL_SECONDS`: positive scrape/evaluation cadence; required by alerts.
- `PROMETHEUS_SCRAPE_TIMEOUT_SECONDS`: positive scrape deadline no greater than cadence; required by alerts.
- `PROMETHEUS_MULTIPROC_DIR`: optional existing private absolute directory exported before Python imports; SDK-required IPC configuration, not a selected numeric policy. API/worker processes share it within one deployment instance only.

## 16. Delivery operations configuration (P22)

Owner-approved strategy on 2026-10-10: Docker host, GitHub protected environments,
manual promotion of the exact staging-tested image digest after reviewer approval.
This selects no cloud, host credentials or new business limits. Production
environment protection/reviewers must be configured in GitHub before use.

The following Settings fields have no numeric runtime defaults. Operators must
supply environment-specific values before enabling image/deployment probes.
Development/CI values are explicitly synthetic watchdogs, not production policy.

- `SMOKE_BASE_URL`: trusted API origin; HTTPS except literal loopback HTTP. No credentials, path, query or fragment.
- `SMOKE_AUTH_TOKEN`: protected short-lived existing-identity bearer fixture with `ads.read`; never included in logs or the image.
- `SMOKE_TIMEOUT_SECONDS`: positive deadline per read-only smoke request.
- `CONTAINER_HEALTHCHECK_TIMEOUT_SECONDS`: positive timeout per API/worker health probe.
- `CONTAINER_HEALTHCHECK_INTERVAL_SECONDS`: positive Docker probe cadence.
- `CONTAINER_HEALTHCHECK_START_PERIOD_SECONDS`: positive initialization grace period.
- `CONTAINER_HEALTHCHECK_RETRIES`: positive unhealthy-probe count.
- `DEPLOY_VERIFICATION_TIMEOUT_SECONDS`: positive watchdog for protected GitHub run/attestation verification commands; unset blocks verification.
- `DEPLOY_HEALTH_TIMEOUT_SECONDS`: positive whole rollout health watchdog.
- `DEPLOY_MONITOR_WINDOW_SECONDS`: positive post-smoke observation period.
- `DEPLOY_MONITOR_INTERVAL_SECONDS`: positive observation cadence no longer than its window. Any failed observation rejects promotion; no failure allowance is invented.

Deployment image digests, host paths, project/port allocation and migration
compatibility manifests are release metadata, not business constants. Migration
and rollback compatibility must be reviewed for each release; no deployment
command automatically downgrades PostgreSQL.

### Delivery release metadata

These are typed per-release `operations/releases.py::HostInputs`, not numeric
business/runtime policy. GitHub supplies the reviewed host variables and verified
candidate paths; the controller rejects missing or malformed input before migration.
They are deliberately separate from the `Settings` watchdogs above.

| Release input             | Responsibility                                                 |
| ------------------------- | -------------------------------------------------------------- |
| DEPLOY_IMAGE              | Verified immutable GHCR candidate digest                       |
| DEPLOY_ENVIRONMENT        | Protected staging or production target                         |
| DEPLOY_PROJECT            | Dedicated validated Compose project                            |
| DEPLOY_BIND_PORT          | Allocated loopback TCP port, constrained to the protocol range |
| DEPLOY_RUNTIME_ENV_FILE   | Runner-private runtime configuration path                      |
| DEPLOY_SMOKE_ENV_FILE     | Runner-private smoke fixture path                              |
| DEPLOY_STATE_DIR          | Runner-private existing lock/receipt directory                 |
| DEPLOY_COMPATIBILITY_FILE | Exact reviewed migration/rollback metadata path                |
| DEPLOY_RELEASE_FILE       | Verified public candidate-record path                          |
| DEPLOY_SANDBOX_EXECUTABLE | Private critical executor path, required for staging           |

`GITHUB_REPOSITORY` supplies the trusted repository identity from GitHub's own
job context and is also validated by `HostInputs`; it is not an owner-selected
business limit. No production port, path, timeout or image default is selected here.

## 17. Recovery operations configuration (P23)

Section 9 remains binding: RTO_MINUTES, RPO_MINUTES, BACKUP_RETENTION_DAYS
and RESTORE_TEST_FREQUENCY_DAYS. These stricter owner-approved targets replace
the generic P23 suggested objectives. No new numerical production default is chosen.

- `RESTORE_COMMAND_TIMEOUT_SECONDS`: optional positive watchdog for each GPG/Docker/backup command; required when invoking backup or restore automation. Each restore operation is also bounded by its remaining RTO budget. Missing or invalid configuration stops the command before backup access.

Backup paths, private GPG keyring directories, reviewed signing/encryption
fingerprints, immutable PostgreSQL image digest, incident UTC timestamp and
tenant-scoped smoke references are typed command metadata, not numerical policy.
Restore automation creates its own network-disabled disposable database; it accepts
no target database URL and never connects to the configured live DATABASE_URL.
Logical export and restore verification are supplementary to managed PITR; neither
selects an archive cadence nor proves the provider's continuous WAL retention.

## 15. Concrete integration composition (local curl setup)

The normal app now composes the configured commerce context loader and protected Meta read gateway. These settings select capabilities, not new business limits. Defaults keep billed/model and external-write capabilities disabled.

- `META_TOKEN_VAULT_FACTORY`: optional trusted installed `module:callable` returning the protected `EnvelopeTokenVault`. No test vault fallback.
- `META_LIVE_WRITES_ENABLED`: false until explicitly enabled after relevant domain/recovery acceptance; SQL administrative control remains authoritative.
- `OPENAI_ENABLED`: false until the complete provider configuration and cost-control acceptance are available.
- `OPENAI_API_KEY`: optional protected hosted-provider key; excluded from representations and safe errors.
- `OPENAI_MODEL`: explicit owner-selected model; no default.
- `OPENAI_REASONING_EFFORT`: optional supported model effort; no inferred override of token/deadline limits.
- `LLM_INPUT_COST_CENTIMES_PER_MILLION_TOKENS`, `LLM_OUTPUT_COST_CENTIMES_PER_MILLION_TOKENS`: required positive owner-approved integer MAD-centime tariffs when OpenAI is enabled. Values await owner decision; no USD/MAD conversion assumption.
- `LLM_COST_TARIFF_VERSION`: required effective tariff identifier when OpenAI is enabled.

Provider costs are estimated from actual returned input/output token usage and the configured tariff, rounded up once to integer centimes. This does not certify historical daily-cost race/failed-attempt-accounting findings or authorize publication. No existing approved budget, stock, cost ceiling or cadence changes. See `docs/manual-backend-curl.md` for actual curl verification and remaining prerequisites.

### Optional direct Graph transport for authenticated account and insights reads

Leave these four settings empty for ordinary startup, MCP, the isolated demonstration and the interactive operator command. For direct API reads configure all four together with the existing protected resolver and a trusted host identity. This mode excludes the MCP transport and live writes. It requires an active, unexpired account link with the read scope. No business thresholds change.

- `META_GRAPH_VERSION`: Graph version selected by the Meta application owner, in vNN.0 format.
- `META_GRAPH_ACCOUNT_ID`: permitted ad account, with the act_ prefix and numeric ID.
- `META_GRAPH_SELLER_ID`: authorized platform seller UUID.
- `META_GRAPH_USER_ID`: authorized platform user UUID within that seller.
