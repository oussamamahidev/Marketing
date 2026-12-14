# Backend contract map — F01–F05

F04 assistant/notification/admin sources rechecked on 2026-10-12; prior sections audited on 2026-10-11 against the registered source. Shared source paths are under `../../src/marketing_ai/`. All seller routes consume existing bearer identity; no host session API exists. This map records runtime behavior beyond the OpenAPI snapshot.

This is a reviewed starting map, not a substitute for re-reading current code. R = `ads.read`, M = `ads.manage`, A = `ads.approve`. Every seller resource is scoped by the verified bearer identity; do not send a body `seller_id` to select another tenant. All protected routes depend on configured Redis admission. API paths below are distinct from frontend navigation URLs.

### Health and Meta connections

| Method | API path                                                                                        | Permission | Contract                                                                                                                                                                                          |
| ------ | ----------------------------------------------------------------------------------------------- | ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| GET    | `/health/live`                                                                                  | anonymous  | `{"status":"alive"}`; proves liveness only.                                                                                                                                                       |
| GET    | `/health/ready`                                                                                 | anonymous  | `{"status":"ready"}` on successful DB readiness; not proof of every provider/worker.                                                                                                              |
| GET    | `/meta/connections`                                                                             | R          | Plain array of connection summaries: `connection_id,status,scopes,expires_at,created_at`.                                                                                                         |
| POST   | `/meta/connections/start`                                                                       | M          | Body `{session_id: UUID, scopes: string[]}` with nonempty scopes. 201 `{connection_id,state}`. No redirect URL. Host must supply authentic session binding and complete its documented lifecycle. |
| DELETE | `/meta/connections/{connection_id}`                                                             | M          | No JSON body; 204, no response JSON. Local revocation can be committed before a later vault failure; refetch on uncertainty.                                                                      |
| GET    | `/meta/connections/ad-accounts`                                                                 | R          | Plain account array: `external_account_id,name,currency,is_active`. No connection ID in each account. Gateway composition required.                                                               |
| GET    | `/meta/connections/ad-accounts/{external_account_id}/campaigns/{external_campaign_id}/insights` | R          | Required `date_start,date_end`; provider insight shape from the gateway contract. Meta-only informational view, not commerce profitability.                                                       |

Meta routes do **not** have the `/api/v1` prefix. Do not infer account-to-connection mapping or an OAuth callback route. Do not display signed state to the user or put it in diagnostic logs.

### Proposals, approvals and publication

| Method | API path                                                                 | Permission | Contract                                                                                                                                                                                                                                                                     |
| ------ | ------------------------------------------------------------------------ | ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| POST   | `/api/v1/campaign-proposals`                                             | M          | Manual input: `product_id,creative_id,ad_account_id,goal,budget_centimes,instructions`. Optional key. 201 create / 200 replay; base proposal only.                                                                                                                           |
| POST   | `/api/v1/campaign-proposals/generate`                                    | M          | Full AI input: `product_id,creative_id,ad_account_id,objective,daily_budget_centimes,locations,instructions`. Objectives `SALES`, `TRAFFIC`, `LEADS`. Optional key; frontend supplies one. 201 create / 200 replay; **new draft**, plus full AI result. No `draft_id` input. |
| GET    | `/api/v1/campaign-proposals`                                             | R          | Optional `after: UUID,limit`; plain array, no `next_cursor`. Use last ID as `after`; an empty next page establishes exhaustion.                                                                                                                                              |
| GET    | `/api/v1/campaign-proposals/{draft_id}`                                  | R          | Base proposal only; no persisted AI JSON in this response.                                                                                                                                                                                                                   |
| POST   | `/api/v1/campaign-proposals/{draft_id}/approvals`                        | M          | No JSON body or key contract. 201 create / 200 replay; `ApprovalOut`. Requires an AI proposal.                                                                                                                                                                               |
| POST   | `/api/v1/campaign-proposals/{draft_id}/approvals/{approval_id}/decision` | A          | JSON `decision` is APPROVE or REJECT; 200 `ApprovalOut`. No key header contract.                                                                                                                                                                                             |
| POST   | `/api/v1/campaign-proposals/{draft_id}/publish`                          | M          | Required key, no JSON body. 201 / 200 replay / 202 pending or uncertain; inspect `CampaignExecutionOut.status`.                                                                                                                                                              |

Base proposal: `draft_id,product_id,creative_id,ad_account_id,goal,budget_centimes,instructions,status,version,created_at,updated_at`.

AI generation adds `ai_proposal,ai_prompt_version,ai_model_version,ai_input_tokens,ai_output_tokens,ai_estimated_cost_centimes`. Validate AI JSON against current `ai/schemas.py`: objective, daily budget, currency MAD, targeting locations, creative ID, headline, primary text, call to action, explanation, evidence, prompt/model versions. The outer response identifies the product/account; do not invent those inside the AI object.

Approval: `approval_id,draft_id,proposal_version,payload_hash,status,requested_by,requested_at,expires_at,decided_by,decided_at`. It contains **no full approval snapshot**. Requesting approval increments draft version; the stored approval version precedes that increment. Decision increments it again. Do not implement naive `draft.version === approval.proposal_version` or guess ETags.

Execution: `execution_id,draft_id,approval_id,status,requested_at,updated_at` and nullable external campaign/ad-set/creative/ad IDs, `external_status,failure_code`. No execution GET endpoint exists. Campaign and draft GETs provide only their own published read fields; they are not a full execution history.

### Campaigns, analytics and recommendations

| Method | API path                                          | Permission | Contract                                                                                                                                                                     |
| ------ | ------------------------------------------------- | ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| GET    | `/api/v1/campaigns`                               | R          | Optional `status,product_id,ad_account_id,created_from,created_to,cursor:UUID,limit`; `{items,next_cursor}`. Created timestamps must be timezone-aware. No search parameter. |
| GET    | `/api/v1/campaigns/{campaign_id}`                 | R          | `CampaignOut`; the current campaign ID is the draft ID.                                                                                                                      |
| POST   | `/api/v1/campaigns/{campaign_id}/pause`           | M          | Required key, no JSON body; 200/202 `{action:"PAUSE",changed,campaign}`.                                                                                                     |
| POST   | `/api/v1/campaigns/{campaign_id}/resume`          | M          | Same contract with `RESUME`; may cause spend.                                                                                                                                |
| GET    | `/api/v1/analytics/campaigns`                     | R          | Required `date_start,date_end`; optional UUID cursor/limit; `{items,next_cursor}`. No account/product/status filter.                                                         |
| GET    | `/api/v1/analytics/campaigns/{campaign_id}`       | R          | Required dates; `AnalyticsOut`.                                                                                                                                              |
| GET    | `/api/v1/analytics/campaigns/{campaign_id}/daily` | R          | Required dates; optional **date** cursor/limit; `{items,next_cursor}`.                                                                                                       |
| POST   | `/api/v1/campaigns/{campaign_id}/analyze`         | R + M      | Required key; `{date_start,date_end}`; 201 / 200 replay / 202 RUNNING, `AnalysisRunOut`.                                                                                     |
| GET    | `/api/v1/campaigns/{campaign_id}/recommendations` | R          | Optional UUID cursor/limit; `{items,next_cursor}`. No global recommendation list or by-run GET.                                                                              |

`CampaignOut`: `campaign_id,product_id,ad_account_id,status,created_at,updated_at,external_campaign_id,external_status,failure_code,upstream_state_warning`. There is no budget, creative, approval history, execution history or last-sync timestamp in this shape. Obtain any enrichment through a separately confirmed authorized resource; do not add assumed fields.

Keep these three status types separate:

- Draft: `DRAFT, VALIDATED, PENDING_APPROVAL, APPROVED, REJECTED, EXECUTING, PUBLISHED, FAILED, RECONCILIATION_REQUIRED`.
- Execution: `PENDING, EXECUTING, PUBLISHED, FAILED, RECONCILIATION_REQUIRED`.
- Campaign business: `DRAFT, PENDING_APPROVAL, READY_TO_PUBLISH, PUBLISHING, PUBLISHED, PAUSED, ACTIVE, RECONCILIATION_REQUIRED, FAILED`.

`AnalyticsOut` has campaign/product IDs, date bounds, MAD currency, reporting/cohort/formula provenance, nullable spend/impressions/clicks/Meta purchases, commerce counts, `metrics`, day coverage, completeness/provisional flags, observation times and source/configuration/attribution versions, reporting timezones and period-alignment availability. Inspect `api/schemas/analytics.py` for all exact fields.

Each `MetricOut` is `{value:int|string|null,unit,status,reason,numerator?,denominator?}`. Status is `AVAILABLE`, `ESTIMATED` or `UNAVAILABLE`. Metrics are `meta_roas`, `delivered_order_roas`, `cost_per_delivered_order`, `cancellation_rate_pct`, `return_rate_pct`, `net_revenue_centimes`, `delivery_cost_centimes`, `cogs_centimes`, `estimated_contribution_centimes`, `breakeven_delivered_roas`. Commerce counts include placed, confirmed, shipped, delivered, cancelled, returned, pending, confirmation-eligible and delivery-attempted. A cumulative funnel is not automatically a mutually exclusive pie chart.

Provider reporting-day observations are authoritative; do not sum hourly cumulative snapshots. The range maximum resolves through `SYNC_BACKFILL_MAX_DAYS`, and retention through its named setting; there is no public policy endpoint. Explain rejected ranges through real server responses, not copied policy literals.

`AnalysisRunOut`: `run_id,campaign_id,status,requested_at,prompt_version,model_versions,evidence_digest,evidence_snapshot,diagnosis,executable:false`. Run statuses: `RUNNING,COMPLETED,INSUFFICIENT_DATA,FAILED`. Diagnosis schema in `ai/analysis_schemas.py` includes signal, summary, supporting evidence, likely causes, recommendations, confidence and caveats. Recommendations are advice, never executable browser instructions.

### Assistant, notifications and admin

| Method | API path                                                          | Permission                   | Contract                                                                                                                                  |
| ------ | ----------------------------------------------------------------- | ---------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| POST   | `/api/v1/assistant/threads`                                       | R                            | No JSON body; 201 `{thread_id,created_at,expires_at}`.                                                                                    |
| GET    | `/api/v1/assistant/threads/{thread_id}`                           | R                            | `{thread,messages}`. Message: `message_id,role,text,created_at,operation_id`.                                                             |
| GET    | `/api/v1/assistant/threads/{thread_id}/operations/{operation_id}` | R                            | Durable operation: `operation_id,thread_id,status,intent,result,failure_code,cost_allowance_centimes`.                                    |
| POST   | `/api/v1/assistant/threads/{thread_id}/messages`                  | R; start proposal also M     | Required key; JSON intent input; POST SSE. See F04.                                                                                       |
| GET    | `/api/v1/notifications`                                           | R                            | Optional UUID cursor/limit/`unread_only`; `{items,next_cursor}`.                                                                          |
| POST   | `/api/v1/notifications/{notification_id}/read`                    | R                            | No JSON body; returned notification.                                                                                                      |
| GET    | `/api/v1/admin/meta-write-control`                                | platform admin + `ads.admin` | `{disabled,version,updated_at}`.                                                                                                          |
| PUT    | `/api/v1/admin/meta-write-control`                                | platform admin + `ads.admin` | `{disabled:boolean,expected_version:integer}`; authoritative control response, stale version may return 409. No idempotency-key contract. |

Notification: `notification_id,kind,object_id,created_at,read_at,message`. Kinds: `CONNECTION_EXPIRED,PUBLICATION_SUCCEEDED,PUBLICATION_FAILED,STOCK_RISK,RECOMMENDATION_AVAILABLE,ADMIN_DISABLED_WRITES`. There is no exact unread total, notification detail GET, browser push or WebSocket feed.

See [host integration](host-integration.md) and [gaps](backend-gaps.md).

### F02 implemented behavior beyond the public schemas

- Generation sends the full AI input directly, with a stable UUID key. HTTP 201/200 returns a new saved AI draft; no manual POST precedes it. Returned objective and budget may differ from input and become displayed material values.
- Full result consistency checks require matching inner/outer objective, budget, creative and prompt/model versions, matching requested outer references, MAD currency and safe integer counts/money. Base GET is never converted into full AI content.
- Request approval has no body/key. The generated draft version is `v`; approval `proposal_version` is `v`, while the transitioned base is PENDING_APPROVAL `v+1`. Decision requires matching fresh base, full AI result and actual same-session request metadata; base becomes APPROVED/REJECTED `v+2` while the approval version remains `v`. No direct-version equality rule.
- The request and decision APIs do not expose a complete canonical approval snapshot. Same-session review is labelled and lost on reload/identity change. IDs supplied through query text do not provide authority.
- Publication has no body, one stable key and validates HTTP 201/200/202 plus execution draft/approval association. Only execution PUBLISHED confirms publication. PAUSED is a separate external status; no activation follows automatically.
- Unexpected 5xx, timeout, abort, network loss and malformed responses after send are unknown. Observation uses only the exposed base GET and campaign GET at `/api/v1/campaigns/{draft_id}`. The actual campaign ID is the draft UUID; no execution GET or browser reconcile endpoint is invented.
- Mutations have no automatic retry. Same-session publication retains one logical operation reference; after reload, absent exact review disables publication rather than issuing a new key.
- Paid generation and publication remain disabled in the production runtime. These adapters are exercised only with synthetic controlled fixtures until G11 and canonical review prerequisites have executed evidence.

Sources re-read for F02 include proposal API/schemas, AI schema/graph, request/decision services, material payload construction, `application/campaigns/publish.py`, execution enums and idempotency persistence. The contract drift check matches the existing source/public snapshots; no backend contract was changed by F02.

### F03 campaign reporting and advisory diagnosis mapping

Campaign filters use the actual status/product/account/created-from/created-to contract. Creation bounds are timezone-aware inclusive instants (`>=`, `<=`), unlike analytics half-open UTC dates. UI fields use authorized host product choices and Meta account reads. URL filter changes remove the campaign UUID cursor; no search parameter is sent.

Analytics collection receives only `date_start,date_end,cursor` (UUID) and lets the server choose its configured page size. Individual summary receives dates only. Daily receives dates and an independent **date cursor**. Responses retain MAD, campaign/product references, reporting/cohort dates and bases, metric status/reason/units, completeness/provisional flags, performance/commerce observation times, attribution/source/configuration versions and period-alignment metadata.

| Metric                             | Exact server unit                          | F03 presentation                                               |
| ---------------------------------- | ------------------------------------------ | -------------------------------------------------------------- |
| Spend and financial amount metrics | integer `centimes`                         | Exact MAD, unknown preserved                                   |
| ROAS and breakeven                 | decimal string `ratio` plus exact metadata | `×` and numerator/denominator disclosure                       |
| Cost per delivered order           | decimal string `centimes_per_order`        | Exact shifted MAD per delivered order                          |
| Cancellation / return rate         | decimal string `percent`, already scaled   | `%` without multiplication; supplied cohort denominator/reason |
| Raw provider/commerce counts       | nullable safe integers                     | Actual units/cohorts; no mutually exclusive funnel claim       |

Daily plots use only the daily page; unavailable or missing calendar days break lines. No period ratio averages, cumulative-provider sums, page-derived seller aggregate or missing-COGS/revenue inference. Estimated contribution is explicitly an estimate; Meta purchases/ROAS remain informational.

Pause/resume adapters require a stable UUID key and no body, accept only 200/202 and validate action/campaign association. `changed` alone cannot confirm status. Returned/local reconciliation uncertainty wins over an external-looking PAUSED/ACTIVE value. Post-send 5xx/timeout/abort/network/invalid responses block another write and refresh only actual campaign GETs. Production action gates remain closed.

Analysis POST sends explicit dates and a stable key, requires R+M, validates 201/200/202 and never runs on page load/date changes. Recommendations GET has only per-campaign UUID paging; no date/global/by-run endpoint. RUNNING absent from the visible page has unavailable current status there. Diagnosis/snapshot evidence and safe integer values are validated; `executable:false` is required. Suggestions create no Meta mutation and no Apply endpoint is invented. Production paid-analysis gate remains closed.

Sources reviewed: campaign/analytics/recommendation routes and schemas, `application/campaigns/list_campaigns.py`, pause/resume services, campaign SQL filter predicates, `application/analytics/metrics.py`, `domain/advertising/analytics.py`, diagnosis schema/context/evidence serialization and metered-analysis application service. [F03 learning guide](../../docs/learning/F03-campaigns-analytics-diagnosis.md) includes exact manual GET commands.

### F04 assistant, notification and admin behavior beyond OpenAPI

Exactly four strict assistant bodies are implemented: campaign explanation (`text,campaign_id`), persisted metrics (also ordered dates), saved advice (`text,campaign_id`), and unpublished proposal (`text,proposal` with product/creative/account/objective/daily centimes/locations). Proposal additionally requires M and shipped generation readiness; no inner instructions or financial chat action. No-body thread creation and known-ID/history reads are implemented; tab-memory recents are not a server thread list.

The fetch POST uses bearer/JSON/Accept plus one immutable UUID key. Headers capture the operation ID before incremental UTF-8/comment/multiline/CRLF framing. Complete frames must match envelope type, operation, ID/sequence and identity epoch; duplicates use ID plus signature. Actual event kinds are status/text/proposal_ready/recommendation_ready/error/done, never token. Result `data` is `{event,display,data,executable:false,approval_required}`; its nested `data` is validated by known intent. Safe result links never execute model text.

RUNNING done (`status,poll_required`), EOF, abort/timeout and malformed transport use the exposed durable GET, not another POST. Missing operation ID keeps outcome unknown; only deliberate replay of the original immutable body/key is available. Existing backend receipt reservation precedes dispatch; a same-key RUNNING replay does not redispatch work. The frontend bounds automatic visible receipt GETs and suppresses former-identity output. Reload reads persisted message operation IDs; absent original advice campaign context causes no guessed link. Assistant proposals do not fill F02 G04/G05 review state.

Notification targets were verified in migration `0011_create_audit_notifications.py` and `NotificationRepository`: publication uses draft UUID (campaign UUID aliases it), stock/recommendation uses campaign UUID, expiry uses connection UUID, global-disable may be null. Failed publication opens `/proposals/{id}`, successful publication/stock/advice `/campaigns/{id}`, expiry `/connections`, global disable no target. Deliberate no-body acknowledgment validates returned ID/read time and refetches; page counts and bell dot never claim an exact total. Refresh is visibility-aware.

Admin requires platform-admin host flag AND `ads.admin`. PUT captures `{disabled,expected_version}` in explicit confirmation; no optimistic update/retry. Stale 409 causes GET and fresh confirmation. Unknown outcomes observe current global state without claiming an action receipt. Sellers make no admin query for a banner; there are no audit/alert listing calls. Settings remain local/host context only.

See [F04 learning, exact requests and recovery diagram](../../docs/learning/F04-assistant-notifications-admin.md) and [actual local browser evidence](verification/f04-local-browser-checks.json). No backend snapshot was changed by F04.

### F05 transport and hosting acceptance

All production Zod consumers now import the centralized CSP-safe validation policy before constructing schemas. Validation stays enabled without unsafe-eval. Shared query/mutation networkMode always makes offline reads fail visibly and prevents mutation pause/reconnection queues; supported writes still have no automatic retry. Notification unread toggles commit URL-controlled state synchronously. Help fragment navigation waits for lazy content and restores meaningful keyboard focus; shell layout remains visible while feature chunks load. No API, business constants or backend hashes were changed.

The separate static host forwards API/Meta/health paths and errors unchanged, preserves Origin/bearer, disables proxy buffering/upstream retries and only supplies SPA fallback to actual UI families. Document headers/cache and paired release requirements are described in [static deployment](static-deployment.md). These hosting probes are distinct from actual backend business integration.
