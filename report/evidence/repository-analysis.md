# Source analysis, 14 December 2026

Indexed 664 first-party text files (137,841 lines). The tab-separated inspection ledger records each digest, declaration and internal Python import where applicable. Full-text and syntax scans cover the listed files. Manual tracing concentrates on the workflows below. Exclusions include dependencies, private environment files, binaries, caches and generated build directories. Base commit caef04c covers only part of the working tree. The supplied topic PDF, context and 8,217-line v2 plan are external inputs, outside this count.

## Locked packages
alembic 1.20.0, amqp 5.4.0, annotated-doc 0.0.5, annotated-types 0.8.0, anyio 4.15.1, ast-serialize 0.11.2, billiard 4.3.0, boolean-py 5.0, cachecontrol 0.14.4, celery 5.6.3, certifi 2026.7.22, charset-normalizer 3.5.1, click 8.5.0, click-didyoumean 0.3.1, click-plugins 1.1.1.2, click-repl 0.4.0, colorama 0.4.6, cyclonedx-python-lib 11.12.0, defusedxml 0.7.1, detect-secrets 1.5.0, distro 1.9.0, fastapi 0.141.1, filelock 4.0.11, googleapis-common-protos 1.75.5, greenlet 3.5.6, h11 0.16.0, httpcore 1.0.9, httpcore2 2.13.0, httptools 0.8.0, httpx 0.28.1, httpx2 2.13.0, httpx2-jsfetch 1.0, idna 3.20, iniconfig 2.3.0, jsonpatch 1.33, jsonpointer 3.1.1, kombu 5.6.2, langchain-core 1.6.6, langchain-protocol 0.0.19, langgraph 1.2.12, langgraph-checkpoint 4.2.0, langgraph-prebuilt 1.1.0, langgraph-sdk 0.4.5, langsmith 0.14.1, librt 0.15.0, license-expression 30.4.4, mako 1.4.3, markdown-it-py 4.2.0, marketing-ai 0.1.0, markupsafe 3.0.3, mdurl 0.1.2, msgpack 1.2.3, mypy 2.3.1, mypy-extensions 1.1.0, opentelemetry-api 1.45.1, opentelemetry-exporter-http-transport 0.66b1, opentelemetry-exporter-otlp-common 0.66b1, opentelemetry-exporter-otlp-proto-common 1.45.1, opentelemetry-exporter-otlp-proto-http 1.45.1, opentelemetry-proto 1.45.1, opentelemetry-sdk 1.45.1, opentelemetry-semantic-conventions 0.66b1, orjson 3.12.0, ormsgpack 1.12.2, packageurl-python 0.17.6, packaging 26.3, pathspec 1.1.1, pip 26.2.1, pip-api 0.0.35, pip-audit 2.10.1, pip-requirements-parser 32.0.1, platformdirs 4.12.3, pluggy 1.6.0, prometheus-client 0.26.0, prompt-toolkit 3.0.53, protobuf 7.36.2, psycopg 3.3.6, psycopg-binary 3.3.6, py-serializable 2.1.0, pydantic 2.13.5, pydantic-core 2.46.5, pydantic-settings 2.15.0, pygments 2.21.0, pyparsing 3.3.3, pytest 9.1.1, python-dateutil 2.9.0.post0, python-dotenv 1.2.3, pyyaml 6.0.3, redis 6.4.0, requests 2.34.2, requests-toolbelt 1.0.0, rich 15.0.0, ruff 0.16.8, sentry-sdk 2.71.0, six 1.17.0, sniffio 1.3.1, sortedcontainers 2.4.0, sqlalchemy 2.0.54, starlette 1.6.0, tenacity 9.1.4, tomli 2.4.1, tomli-w 1.2.0, truststore 0.10.4, types-pyyaml 6.0.12.20260906, types-requests 2.33.0.20261006, typing-extensions 4.16.0, typing-inspection 0.4.4, tzdata 2026.4, tzlocal 5.4.4, urllib3 2.8.0, uuid-utils 0.17.1, uvicorn 0.53.0, uvloop 0.22.1, vine 5.1.0, watchfiles 1.3.0, wcwidth 0.9.1, websockets 16.1.1, xxhash 4.0.1, zstandard 0.25.0

react 19.3.0, react-dom 19.3.0, react-router-dom 7.18.4, @tanstack/react-query 5.104.1, zod 4.6.5, react-hook-form 7.89.0, @radix-ui/react-dialog 1.2.0, lucide-react 1.55.0, @fontsource-variable/fraunces 5.3.0, @fontsource-variable/manrope 5.3.0, vite 8.3.4, @vitejs/plugin-react 6.1.2, typescript 5.9.3, tailwindcss 4.3.3, @tailwindcss/vite 4.3.3, vitest 5.0.3, jsdom 26.1.0, msw 2.11.6, @testing-library/react 16.3.3, @testing-library/user-event 14.6.7, @testing-library/jest-dom 7.0.1, @playwright/test 1.64.0, @axe-core/playwright 4.13.0, eslint 10.12.0, @eslint/js 10.0.1, typescript-eslint 8.71.1, eslint-plugin-react-hooks 7.1.1, eslint-plugin-react-refresh 0.5.7, globals 17.13.0, prettier 3.9.10, @types/node 22.18.6, @types/react 19.3.0, @types/react-dom 19.3.0, openapi-typescript 7.13.0

## API snapshot

- GET /health/live · live_health_live_get
- GET /health/ready · ready_health_ready_get
- POST /meta/connections/start · start_meta_connections_start_post
- GET /meta/connections · list_connections_meta_connections_get
- DELETE /meta/connections/{connection_id} · disconnect_meta_connections__connection_id__delete
- GET /meta/connections/ad-accounts · list_ad_accounts_meta_connections_ad_accounts_get
- GET /meta/connections/ad-accounts/{external_account_id}/campaigns/{external_campaign_id}/insights · get_campaign_insights_meta_connections_ad_accounts__external_account_id__campaigns__external_campaign_id__insights_get
- POST /api/v1/campaign-proposals · create_api_v1_campaign_proposals_post
- GET /api/v1/campaign-proposals · list_api_v1_campaign_proposals_get
- POST /api/v1/campaign-proposals/generate · generate_api_v1_campaign_proposals_generate_post
- POST /api/v1/campaign-proposals/{draft_id}/approvals · request_approval_api_v1_campaign_proposals__draft_id__approvals_post
- POST /api/v1/campaign-proposals/{draft_id}/approvals/{approval_id}/decision · decide_approval_api_v1_campaign_proposals__draft_id__approvals__approval_id__decision_post
- POST /api/v1/campaign-proposals/{draft_id}/publish · publish_api_v1_campaign_proposals__draft_id__publish_post
- GET /api/v1/campaign-proposals/{draft_id} · get_api_v1_campaign_proposals__draft_id__get
- GET /api/v1/campaigns · list_campaigns_api_v1_campaigns_get
- GET /api/v1/campaigns/{campaign_id} · get_campaign_api_v1_campaigns__campaign_id__get
- POST /api/v1/campaigns/{campaign_id}/pause · pause_campaign_api_v1_campaigns__campaign_id__pause_post
- POST /api/v1/campaigns/{campaign_id}/resume · resume_campaign_api_v1_campaigns__campaign_id__resume_post
- GET /api/v1/analytics/campaigns · list_analytics_api_v1_analytics_campaigns_get
- GET /api/v1/analytics/campaigns/{campaign_id} · get_analytics_api_v1_analytics_campaigns__campaign_id__get
- GET /api/v1/analytics/campaigns/{campaign_id}/daily · get_daily_analytics_api_v1_analytics_campaigns__campaign_id__daily_get
- POST /api/v1/campaigns/{campaign_id}/analyze · analyze_api_v1_campaigns__campaign_id__analyze_post
- GET /api/v1/campaigns/{campaign_id}/recommendations · list_recommendations_api_v1_campaigns__campaign_id__recommendations_get
- POST /api/v1/assistant/threads · create_thread_api_v1_assistant_threads_post
- GET /api/v1/assistant/threads/{thread_id} · get_thread_api_v1_assistant_threads__thread_id__get
- GET /api/v1/assistant/threads/{thread_id}/operations/{operation_id} · get_operation_api_v1_assistant_threads__thread_id__operations__operation_id__get
- POST /api/v1/assistant/threads/{thread_id}/messages · send_message_api_v1_assistant_threads__thread_id__messages_post
- GET /api/v1/admin/meta-write-control · get_control_api_v1_admin_meta_write_control_get
- PUT /api/v1/admin/meta-write-control · set_control_api_v1_admin_meta_write_control_put
- GET /api/v1/notifications · list_notifications_api_v1_notifications_get
- POST /api/v1/notifications/{notification_id}/read · read_notification_api_v1_notifications__notification_id__read_post

## SQL mapping

- src/marketing_ai/infrastructure/database/models/analytics.py · campaign_commerce_snapshots
- src/marketing_ai/infrastructure/database/models/approvals.py · approvals
- src/marketing_ai/infrastructure/database/models/assistant.py · assistant_threads, assistant_operations, assistant_messages
- src/marketing_ai/infrastructure/database/models/audit.py · audit_events, write_controls
- src/marketing_ai/infrastructure/database/models/campaigns.py · campaign_drafts
- src/marketing_ai/infrastructure/database/models/executions.py · campaign_executions
- src/marketing_ai/infrastructure/database/models/idempotency.py · idempotency_records
- src/marketing_ai/infrastructure/database/models/meta.py · meta_connections, meta_ad_account_links
- src/marketing_ai/infrastructure/database/models/notifications.py · seller_notifications
- src/marketing_ai/infrastructure/database/models/performance.py · campaign_performance_snapshots
- src/marketing_ai/infrastructure/database/models/recommendations.py · campaign_recommendations

## Implementation and tests by module

- .github/actionlint.yaml · 1 files
- .github/workflows/ci.yml · 1 files
- .github/workflows/deploy-production.yml · 1 files
- .github/workflows/deploy-staging.yml · 1 files
- .github/workflows/frontend-ci.yml · 1 files
- frontend/src/app · 10 files
- frontend/src/features · 56 files
- frontend/src/main.tsx · 1 files
- frontend/src/shared · 16 files
- frontend/src/test · 7 files
- migrations/env.py · 1 files
- migrations/script.py.mako · 1 files
- migrations/versions/0001_persistence_foundation.py · 1 files
- migrations/versions/0002_create_meta_connections.py · 1 files
- migrations/versions/0003_create_campaign_drafts.py · 1 files
- migrations/versions/0004_add_ai_proposal_fields.py · 1 files
- migrations/versions/0005_create_approvals.py · 1 files
- migrations/versions/0006_create_campaign_executions.py · 1 files
- migrations/versions/0007_create_performance_snapshots.py · 1 files
- migrations/versions/0008_analytics_performance_snapshots.py · 1 files
- migrations/versions/0009_create_recommendations.py · 1 files
- migrations/versions/0010_create_assistant_threads.py · 1 files
- migrations/versions/0011_create_audit_notifications.py · 1 files
- monitoring/alerts.yml · 1 files
- monitoring/grafana/README.md · 1 files
- monitoring/prometheus.yml · 1 files
- src/marketing_ai/__init__.py · 1 files
- src/marketing_ai/ai · 16 files
- src/marketing_ai/api · 22 files
- src/marketing_ai/application · 47 files
- src/marketing_ai/core · 6 files
- src/marketing_ai/domain · 14 files
- src/marketing_ai/infrastructure · 66 files
- src/marketing_ai/main.py · 1 files
- src/marketing_ai/observability · 6 files
- src/marketing_ai/operations · 10 files
- src/marketing_ai/runtime · 2 files
- src/marketing_ai/security · 4 files
- src/marketing_ai/workers · 5 files
- tests/ai_evals/test_assistant_intents.py · 1 files
- tests/ai_evals/test_campaign_analysis_eval.py · 1 files
- tests/ai_evals/test_campaign_proposal_eval.py · 1 files
- tests/api/test_admin_controls.py · 1 files
- tests/api/test_analytics.py · 1 files
- tests/api/test_approvals.py · 1 files
- tests/api/test_assistant_sse.py · 1 files
- tests/api/test_authentication.py · 1 files
- tests/api/test_campaign_proposals.py · 1 files
- tests/api/test_campaigns.py · 1 files
- tests/api/test_error_format.py · 1 files
- tests/api/test_health.py · 1 files
- tests/api/test_meta_ad_accounts.py · 1 files
- tests/api/test_meta_connection_api.py · 1 files
- tests/api/test_notifications.py · 1 files
- tests/api/test_publish_campaign.py · 1 files
- tests/api/test_recommendations.py · 1 files
- tests/conftest.py · 1 files
- tests/contract/internal · 6 files
- tests/contract/meta · 4 files
- tests/dr/test_restore_procedure.py · 1 files
- tests/integration/analytics · 1 files
- tests/integration/approvals · 1 files
- tests/integration/assistant · 1 files
- tests/integration/audit · 1 files
- tests/integration/campaigns · 3 files
- tests/integration/database · 3 files
- tests/integration/deployment · 2 files
- tests/integration/meta · 1 files
- tests/integration/observability · 4 files
- tests/integration/proposals · 1 files
- tests/integration/recommendations · 1 files
- tests/integration/test_container.py · 1 files
- tests/integration/workers · 6 files
- tests/resilience/test_double_worker.py · 1 files
- tests/resilience/test_meta_timeout_after_create.py · 1 files
- tests/resilience/test_redis_unavailable.py · 1 files
- tests/security/ai · 2 files
- tests/security/conftest.py · 1 files
- tests/security/test_approval_tampering.py · 1 files
- tests/security/test_campaign_idor.py · 1 files
- tests/security/test_cors_csrf.py · 1 files
- tests/security/test_headers.py · 1 files
- tests/security/test_rate_limits.py · 1 files
- tests/security/test_scan_gate.py · 1 files
- tests/security/test_secret_redaction.py · 1 files
- tests/security/test_ssrf.py · 1 files
- tests/security/test_tenant_isolation.py · 1 files
- tests/support/analysis.py · 1 files
- tests/support/analytics.py · 1 files
- tests/support/assistant.py · 1 files
- tests/support/controls.py · 1 files
- tests/support/performance.py · 1 files
- tests/support/postgres.py · 1 files
- tests/support/rate_limit.py · 1 files
- tests/test_p00_documentation.py · 1 files
- tests/test_p24_documentation.py · 1 files
- tests/unit/ai · 3 files
- tests/unit/analytics · 2 files
- tests/unit/approvals · 1 files
- tests/unit/campaigns · 2 files
- tests/unit/core · 2 files
- tests/unit/domain · 3 files
- tests/unit/identity · 1 files
- tests/unit/meta · 2 files
- tests/unit/observability · 1 files
- tests/unit/proposals · 1 files
- tests/unit/test_database.py · 1 files
- tests/unit/test_docker_bootstrap.py · 1 files
- tests/unit/test_foundation.py · 1 files
- tests/unit/test_imports.py · 1 files
## Traces and dependency boundaries

- Atlas Studio App.tsx → runtime.ts → memory session, identity-keyed query client and fetch → API dependencies → verified principal → scoped repository. A shared IdentityGate can prevent feature mounting. The demo uses its own entry and dedicated issuer.
- New campaign → host catalog selection → campaign_proposals → GenerateAiProposal use case → CampaignCreationGraph → context loader → four read clients → bounded strategy → validator → approval marker → SQL draft. The model receives a constrained projection. No RAG or vector retrieval was found.
- Review → request_approval → policy and SHA-256 → decide_approval → publish.prepare, claim and dispatch → SQL write barrier → paused composite gateway → execution or reconciliation. The external effect cannot roll back with SQL.
- Account GETs → linked_graph_reads or MCP read services → protected resolver. Direct Graph only reads one bound account. Demo providers are private HTTP fixtures. Host OAuth handoff is outstanding.
- Beat → Redis → campaign_sync → campaign and commerce snapshots → exact ratios → CampaignAnalysisGraph → evidence validation → recommendation. Reconciliation helpers are outside the registered Beat schedule.
- Assistant POST → SQL receipt → typed dispatcher → existing application service → SSE completion → operation GET. Control changes require both administrator conditions. Audit records and notifications have separate purposes.
- Local Docker hosts API, database, Redis, Beat, Celery and Vite. Demo uses dedicated data services and runs sync at startup. GitHub workflows target protected Docker deployment. Monitoring definitions are present. Release and restore evidence require independent acceptance.

## Business configuration
| `MIN_DAILY_BUDGET_MAD`               | `50`   | Below Meta's practical delivery floor, campaigns underdeliver. |
| `MAX_DAILY_BUDGET_MAD`               | `500`  | Hard ceiling for AI-proposed budgets in MVP.                   |
| `MAX_DAILY_BUDGET_PER_SELLER_MAD`    | `2000` | Sum across all that seller's active campaigns.                 |
| `MAX_BUDGET_INCREASE_PCT_PER_ACTION` | `25`   | Caps any single approved increase.                             |
| `MIN_HOURS_BETWEEN_BUDGET_CHANGES`   | `24`   | Prevents thrash and Meta learning-phase reset.                 |
| `MIN_STOCK_UNITS_TO_ADVERTISE`         | `20`  | Below this, refuse to create or resume a campaign.                                                        |
| `STOCK_FLOOR_TO_AUTO_PAUSE`            | `5`   | Recommend pause; never auto-pause without approval in MVP.                                                |
| `MIN_GROSS_MARGIN_PCT`                 | `30`  | Margin after COGS, before ad spend and delivery cost.                                                     |
| `MAX_ACCEPTABLE_CANCELLATION_RATE_PCT` | `35`  | COD confirmation failure. Flag the product as high-risk above this.                                       |
| `MAX_ACCEPTABLE_RETURN_RATE_PCT`       | `15`  | Refused-on-delivery counts as a return.                                                                   |
| `MIN_ORDERS_FOR_RATE_CONFIDENCE`       | `30`  | Below this sample size, the AI must state "insufficient data" instead of quoting a rate.                  |
| `DELIVERY_COST_PER_ORDER_MAD`          | `35`  | Owner-approved initial MVP assumption; replace with the actual average through centralized configuration. |
| `PROFITABILITY_ATTRIBUTION_WINDOW_DAYS` | `14`     | COD delivery lag means Meta's 7-day window understates truth.        |
| `MIN_DAYS_BEFORE_PERFORMANCE_JUDGEMENT` | `3`      | The AI must refuse to diagnose a campaign younger than this.         |
| `MAX_GRAPH_STEPS`                     | `12`    | Hard termination. Exceeding it is a failure, not a retry.                                             |
| `MAX_STRUCTURED_OUTPUT_RETRIES`       | `2`     | Then `INVALID_AI_OUTPUT`.                                                                             |
| `LLM_REQUEST_TIMEOUT_SECONDS`         | `60`    |                                                                                                       |
| `MAX_INPUT_TOKENS_PER_RUN`            | `20000` | Truncate authoritative context deterministically, never randomly.                                     |
| `MAX_OUTPUT_TOKENS_PER_RUN`           | `2000`  |                                                                                                       |
| `MAX_AI_PROPOSALS_PER_SELLER_PER_DAY` | `20`    | Abuse and cost control. Returns 429.                                                                  |
| `MAX_LLM_COST_PER_SELLER_PER_DAY_MAD` | `10`    | Circuit-breaks AI generation for that seller when exceeded; the rest of the product stays functional. |
| `MAX_SELLER_INSTRUCTION_CHARS`        | `1000`  | Rejected above this, not silently truncated.                                                          |
| `IDEMPOTENCY_KEY_TTL_HOURS`            | `72`  |                                                                                            |
| `META_WRITE_TIMEOUT_SECONDS`           | `30`  |                                                                                            |
| `MAX_RETRIES_META_WRITE`               | `3`   | Exponential backoff with jitter. Never retry a write of unknown outcome — reconcile first. |
| `EXECUTING_STATE_STALE_AFTER_MINUTES`  | `10`  | Scanner moves it to `RECONCILIATION_REQUIRED`.                                             |
| `RECONCILIATION_SCAN_INTERVAL_MINUTES` | `5`   |                                                                                            |
| `APPROVAL_PAYLOAD_TTL_MINUTES`         | `30`  | Approval expires; stock and budget are revalidated at publish regardless.                  |
| `PERFORMANCE_SYNC_INTERVAL_MINUTES`   | `60`  |                                             |
| `PERFORMANCE_SNAPSHOT_RETENTION_DAYS` | `400` |                                             |
| `META_API_RATE_LIMIT_BUFFER_PCT`      | `20`  | Stay this far below Meta's published limit. |
| `SYNC_BACKFILL_MAX_DAYS`              | `30`  |                                             |
| `DEFAULT_PAGE_SIZE`                   | `20`  | Must not exceed `MAX_PAGE_SIZE`.     |
| `MAX_PAGE_SIZE`                       | `100` | Hard maximum for paginated requests. |
| `RATE_LIMIT_AUTHENTICATED_PER_MINUTE` | `120` |                                      |
| `RATE_LIMIT_AI_ENDPOINTS_PER_MINUTE`  | `5`   |                                      |
| `SSE_MAX_STREAM_DURATION_SECONDS`     | `300` |                                      |
| `RTO_MINUTES`                 | `60`  | DR01 fails if the measured restore exceeds this. |
| `RPO_MINUTES`                 | `15`  | Drives PITR/WAL retention configuration.         |
| `BACKUP_RETENTION_DAYS`       | `30`  |                                                  |
| `RESTORE_TEST_FREQUENCY_DAYS` | `90`  | An untested backup is not a backup.              |