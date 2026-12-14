# Live validation of the backend curl guide

Verified at 2026-10-11T21:27:23.178177+00:00. **Local checks pass; the full campaign business workflow remains blocked.**

This run sent **104 actual curl requests** to the normal Docker backend. All 31 registered operations were exercised at the HTTP boundary: both health operations and missing-bearer denial on all 29 protected operations. Route coverage includes negative cases and does not establish 31 successful business workflows. No pytest, provider simulator, dependency overrides or seeded campaigns/snapshots were used.

The complete [request/response receipt](BACKEND_CURL_GUIDE_VALIDATION.json) records expected statuses, safe response bodies, headers where inspected, existing-resource checks and limitations. Bearer tokens, keys and private environment values are excluded.

## What worked

| Check                      | Actual result                                                                                               |
| -------------------------- | ----------------------------------------------------------------------------------------------------------- |
| One-command Docker startup | PostgreSQL, Redis, API, worker and Beat healthy; migrations at `0011_audit_notifications`                   |
| Health/OpenAPI             | 200; readiness returned `ready`/`background: available` after restoration                                   |
| Local browser CORS         | Exact allowed Origin and Authorization preflight succeed; unapproved Origin is rejected                     |
| Authentication             | All 29 protected operations reject missing bearer with 401; tampered signature also rejected                |
| SQL collections            | Connections, proposals, campaigns and analytics return 200 with empty collections                           |
| Existing seller isolation  | Foreign bearer receives 404 for the actual thread, operation and notification                               |
| Permissions                | Seller ads_admin cannot access platform controls; ads_viewer can read campaigns and cannot create proposals |
| Thread persistence         | Real thread creation 201, read/history 200                                                                  |
| Assistant SSE              | Explain, metrics and recommendations missing-resource paths open SSE, emit an explicit error and end FAILED |
| Logical message replay     | Same key reuses the original operation; changed payload with that key returns 409                           |
| Invalid assistant inputs   | Malformed JSON and missing campaign field return canonical 422                                              |
| Admin control              | Disabled remains true; repeated disable is a no-op; conflicting future version returns 409                  |
| Notifications              | An actual notification can be acknowledged and remains acknowledged after restart                           |
| API restart                | Existing thread/messages/operation, write-disable control and acknowledgment survive                        |
| Actual queued task         | Redis → Celery prefork worker → ephemeral consumed receipt verified before and after outage recovery        |
| Empty proposal guard       | Documented Bash blocks parse; missing inputs stop before a request is sent                                  |

## Actual outage and restoration checks

PostgreSQL and Redis were briefly stopped separately with restoration in an EXIT cleanup. Volumes were preserved. Liveness stayed 200 throughout.

With PostgreSQL stopped, both readiness and authenticated campaign GET returned canonical `503 DEPENDENCY_UNAVAILABLE`; no 500 occurred. This adds live evidence for the corrected database error mapping.

With Redis stopped, readiness intentionally returned **HTTP 200 with `{"status":"degraded","background":"unavailable"}`**. Authenticated campaign GET returned canonical `503 DEPENDENCY_UNAVAILABLE`, enforcing the distributed admission dependency. Clients must inspect the readiness body when assessing background availability.

After each restore, readiness and authenticated campaign GET returned 200. All five long-running backend services were healthy, and the worker consumed another real diagnostic task. The backend is left running; Meta writes remain disabled and OpenAI remains disabled.

## Blocked workflows

There are no campaign drafts, executions, performance snapshots or commerce snapshots in the database. Actual product/creative/account IDs are unavailable. Commerce origins/service identity, protected Meta vault/MCP/resolver, and OpenAI key/model/MAD tariff are still missing according to the safe configuration inventory.

The Meta trusted OAuth code-exchange/account-linking handoff also needs implementation/composition. These are real prerequisites; generating UUIDs or creating assistant threads cannot replace them. Missing-resource 404 and dependency 503 are successful denial checks, not completed business journeys.

No paid model, real OAuth completion, successful proposal generation/approval/publication, ad status change or populated profitability/diagnosis journey was exercised. The earlier [backend validation findings](P00_P21_BACKEND_VALIDATION_REPORT.md) require their own resolution and acceptance; this run does not close financial/recovery findings.

## Every registered operation

The observed statuses include missing-bearer requests and outage checks. The final column describes the strongest result supported by this run.

| Operation                                                                                           | Observed HTTP statuses | Feature result                                                                                 |
| --------------------------------------------------------------------------------------------------- | ---------------------- | ---------------------------------------------------------------------------------------------- |
| `GET /health/live`                                                                                  | 200                    | Actual local functionality verified with existing/created records or infrastructure.           |
| `GET /health/ready`                                                                                 | 200, 403, 503          | Actual local functionality verified with existing/created records or infrastructure.           |
| `POST /meta/connections/start`                                                                      | 401                    | Blocked: protected vault/OAuth composition absent.                                             |
| `GET /meta/connections`                                                                             | 200, 401               | SQL collection read verified; currently empty.                                                 |
| `DELETE /meta/connections/{connection_id}`                                                          | 401                    | Blocked: no real connection or protected vault.                                                |
| `GET /meta/connections/ad-accounts`                                                                 | 401, 503               | Blocked: Meta gateway/resolver absent; observed 503.                                           |
| `GET /meta/connections/ad-accounts/{external_account_id}/campaigns/{external_campaign_id}/insights` | 401, 503               | Blocked: Meta gateway/resolver and linked account absent; observed 503.                        |
| `POST /api/v1/campaign-proposals`                                                                   | 401, 403               | Blocked: real product/creative/account references and commerce adapters absent.                |
| `GET /api/v1/campaign-proposals`                                                                    | 200, 401               | SQL collection read verified; currently empty.                                                 |
| `POST /api/v1/campaign-proposals/generate`                                                          | 401                    | Blocked: commerce/Meta references and OpenAI key/model/tariff absent.                          |
| `POST /api/v1/campaign-proposals/{draft_id}/approvals`                                              | 401                    | Blocked: no real draft or authoritative context.                                               |
| `POST /api/v1/campaign-proposals/{draft_id}/approvals/{approval_id}/decision`                       | 401                    | Blocked: no real draft/approval or authoritative context.                                      |
| `POST /api/v1/campaign-proposals/{draft_id}/publish`                                                | 401                    | Blocked: no approved draft, gateway or real account; write gates remain disabled.              |
| `GET /api/v1/campaign-proposals/{draft_id}`                                                         | 401, 404               | Missing-resource denial only; no existing draft.                                               |
| `GET /api/v1/campaigns`                                                                             | 200, 401, 422, 503     | SQL collection read verified; currently empty.                                                 |
| `GET /api/v1/campaigns/{campaign_id}`                                                               | 401, 404               | Missing-resource denial only; no existing campaign.                                            |
| `POST /api/v1/campaigns/{campaign_id}/pause`                                                        | 401                    | Blocked: no real campaign or gateway.                                                          |
| `POST /api/v1/campaigns/{campaign_id}/resume`                                                       | 401                    | Blocked: no real campaign or gateway; ad-spend activation not exercised.                       |
| `GET /api/v1/analytics/campaigns`                                                                   | 200, 401, 422          | SQL collection read verified; currently empty.                                                 |
| `GET /api/v1/analytics/campaigns/{campaign_id}`                                                     | 401, 404               | Missing-resource denial only; campaign and observations absent.                                |
| `GET /api/v1/analytics/campaigns/{campaign_id}/daily`                                               | 401, 404               | Missing-resource denial only; campaign and observations absent.                                |
| `POST /api/v1/campaigns/{campaign_id}/analyze`                                                      | 401                    | Blocked: no real campaign, observations or enabled AI provider.                                |
| `GET /api/v1/campaigns/{campaign_id}/recommendations`                                               | 401, 404               | Missing-resource denial only; no real campaign/advice.                                         |
| `POST /api/v1/assistant/threads`                                                                    | 201, 401               | Actual local functionality verified with existing/created records or infrastructure.           |
| `GET /api/v1/assistant/threads/{thread_id}`                                                         | 200, 401, 404          | Actual local functionality verified with existing/created records or infrastructure.           |
| `GET /api/v1/assistant/threads/{thread_id}/operations/{operation_id}`                               | 200, 401, 404          | Actual local functionality verified with existing/created records or infrastructure.           |
| `POST /api/v1/assistant/threads/{thread_id}/messages`                                               | 200, 401, 409, 422     | SSE/durable failure/replay verified; successful populated explanation/generation not verified. |
| `GET /api/v1/admin/meta-write-control`                                                              | 200, 401, 403          | Actual local functionality verified with existing/created records or infrastructure.           |
| `PUT /api/v1/admin/meta-write-control`                                                              | 200, 401, 403, 409     | Actual local functionality verified with existing/created records or infrastructure.           |
| `GET /api/v1/notifications`                                                                         | 200, 401               | Actual local functionality verified with existing/created records or infrastructure.           |
| `POST /api/v1/notifications/{notification_id}/read`                                                 | 200, 401, 404          | Actual local functionality verified with existing/created records or infrastructure.           |

## Reproduce the supported guide checks

```bash
./scripts/dev-up.sh
./scripts/dev-status.sh
python3 scripts/manual/curl_readonly.py --output /tmp/marketing-ai-curl-readonly.json
python3 scripts/manual/curl_local_writes.py --disable-meta-writes --output /tmp/marketing-ai-curl-local-writes.json
./scripts/dev-check.sh
```

The writes script creates another actual thread/operation and keeps the administrative write switch disabled. The worker check sends a local diagnostic task. External workflows remain conditional on their real prerequisites in the [curl guide](../manual-backend-curl.md).

## Guide correction from this run

Repeatedly submitting `disabled: true` with the current version keeps the version unchanged. The initial supposed stale probe used that same current version and correctly returned 200; the check expectation was corrected and retained in the receipt. A future conflicting version then correctly returned 409. A one-version-behind request matching the current state is also accepted as replay by the repository; the guide now describes this exception precisely.
