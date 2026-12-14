# P14 — Seller Campaign Views, Pause, and Resume

Read after [P13 recovery](P13-external-mutation-reconciliation.md). Continue with [P15 background performance](P15-background-performance-sync.md). Use [the manual walkthrough](MANUAL_WALKTHROUGH.md) for a running-stack exercise.

## 1. What We Built

P14 exposes a seller-owned campaign list/detail API and explicit pause/resume actions. The read model combines proposal lifecycle with the latest execution and last known provider status. The public response contains selected business fields and an uncertainty warning, rather than raw ORM objects or provider payloads.

Publication still creates paused objects. Resume is the separate action that requests `ACTIVE`, and can enable delivery. The current resume implementation checks ownership, published state, and connection; it does **not** reload inventory or run the full publication approval policy. That is a current implementation limitation to resolve before claiming the full planned production safety contract.

## 2. Objectives of This Phase

Let a seller understand what happened to their proposals and campaigns. Make list order stable and pagination bounded. Prevent cross-seller reads and mutations. Record controlled action outcomes and show uncertain remote state honestly. Keep campaign creation recovery separate from status-change uncertainty.

## 3. Files Created

Paths are relative to `src/marketing_ai/` unless prefixed with `tests/`.

| File | Responsibility |
|---|---|
| `application/campaigns/list_campaigns.py` | Filters, pagination, safe views, business-status projection |
| `application/campaigns/get_campaign.py` | Scoped detail lookup |
| `application/campaigns/pause.py` | Shared deterministic status action and pause behavior |
| `application/campaigns/resume.py` | Resume target using the shared action workflow |
| `infrastructure/database/repositories/campaigns.py` | Seller-scoped read query and latest-execution join |
| `api/schemas/campaigns.py` | Public list/detail/action response contracts |
| `api/v1/campaigns.py` | Authentication, permission, composition, and commit boundary |
| `tests/api/test_campaigns.py` | API shape, filters, and action outcomes |
| `tests/security/test_campaign_idor.py` | Foreign seller access denial |
| `tests/integration/campaigns/test_campaign_read_repository.py` | Real SQL pagination and latest execution |
| `tests/contract/meta/test_meta_campaign_action_contract.py` | Fixed provider status-action mapping |

## 4. Files Modified

The API router registers the campaign routes. The Meta gateway, mutation adapter, and response schemas gain fixed pause/resume operations. Existing repositories gain queries for action locking. No P14 migration is required because the existing draft and execution tables contain these facts.

## 5. Architecture Explanation

The read path projects stored facts. It does not call Meta on every list request. The action path locks durable records, validates ownership/state, performs one fixed gateway mutation, stores the result, and commits before returning.

```mermaid
flowchart LR
    U[Verified seller] --> R[Campaign routes]
    R --> L[List or detail use case]
    L --> Q[Scoped read repository]
    Q --> P[Safe business projection]
    R --> A[Pause or resume use case]
    A --> D[Locked execution and draft]
    A --> G[Fixed gateway action]
    G --> O[Known or uncertain result]
    O --> D
```

There is one modular application with separate responsibilities, not a second campaign service. DTO projection makes the public contract independent of the storage model.

## 6. Request / Data Flow

A list request supplies optional filters and a cursor. Authentication determines seller scope. The use case validates input and asks the repository for one more row than the requested page. The query scopes drafts and their latest executions, orders by creation time plus UUID, and returns a bounded page with `next_cursor`.

A pause request supplies the local campaign UUID and an idempotency header. It locks the latest execution and draft. If the known external status is already paused, it returns a local no-op. Otherwise it resolves an active connection, calls the fixed pause operation once, validates the provider's returned identifiers/status, and saves the outcome. A timeout produces a warning response rather than a false success.

## 7. Theory You Need to Understand

### Read models

A workflow record may contain several low-level states. A read model combines them into the status useful to a seller. It should preserve uncertainty rather than hiding it behind an attractive label. This projection is a code rule over stored facts, not a live provider query.

### Three distinct identifiers

`campaign_id` in this API is the local draft UUID. `execution_id` identifies a durable publication attempt. `external_campaign_id` is a provider string. Passing the external ID to the local UUID route is a contract error, not an alternate lookup mode.

### Keyset pagination

Ordering by creation time alone is ambiguous when timestamps tie. Adding the UUID yields a deterministic pair. The cursor identifies an owned row, and the next page applies a lexicographic after predicate. This avoids offset drift, but does not promise an immutable snapshot across concurrent updates/deletes.

### Idempotence and state uncertainty

Requesting an already-known target state can be a no-op. That differs from having a durable action ledger with exact request replay semantics. The current code forwards the action key upstream and uses locks/local status; it does not persist a separate status-action idempotency record.

## 8. Practical Implementation Explanation

### List and detail

`CampaignFilters` accepts business status, product, account, and creation range. Timestamps must be aware and ordered; page size is taken from centralized settings and bounded. `CampaignReadModelRepository` joins the latest seller-owned execution through a deterministic correlated selection. Drafts without an execution remain visible.

`ListCampaigns` fetches `limit + 1`. It returns the requested rows and a cursor only when an extra row exists. A foreign or missing cursor yields an empty scoped page. `GetCampaign` returns a controlled scoped 404 for foreign or absent IDs.

### Business projection

| Stored evidence | Public status |
|---|---|
| Draft is `DRAFT` | `DRAFT` |
| Draft is validated/pending approval | `PENDING_APPROVAL` |
| Draft is approved | `READY_TO_PUBLISH` |
| Draft/execution is executing | `PUBLISHING` |
| Published execution with paused provider state | `PAUSED` |
| Published execution with active provider state | `ACTIVE` |
| Execution failed | `FAILED` |
| Creation unresolved or action failure prefix | `RECONCILIATION_REQUIRED` with warning |

These names are a projection, not a second set of legal domain transitions. Publication success normally appears as `PAUSED` because creation is paused.

The current public enum has no `REJECTED` member. A rejected draft can fall through to the projection's generic `PUBLISHED` fallback even though it was never published. This is a current read-model gap; inspect draft/approval evidence and do not treat that fallback as proof of external creation.

### Pause and resume

The shared `CampaignStatusAction` validates IDs/key/time, locks the latest execution and then draft, requires a published campaign with an external ID, and uses the owned active connection. Pause requests `PAUSED`; resume requests `ACTIVE`.

Matching known target status returns `changed=false` before credential resolution. This uses last stored status, not a fresh remote observation. A real status mutation occurs once, without a generic write retry. Correct provider identifiers and target status are required before `changed=true` is returned.

### Uncertain status action

An ambiguous action leaves publication records as `PUBLISHED`, retains their IDs and previous provider status, and sets a controlled `PAUSE_...` or `RESUME_...` failure code. The read projection shows uncertainty from that prefix. It must **not** send the campaign to the creation reconciler, which could attempt the wrong logical operation.

## 9. Important Classes, Functions, Interfaces, and Schemas

| Symbol | Role |
|---|---|
| `CampaignBusinessStatus` | Seller-facing vocabulary |
| `CampaignFilters`, `CampaignPagination` | Validated query options and limits |
| `CampaignReadRecord` | Internal stored-fact projection |
| `CampaignView`, `campaign_view` | Selected public business facts |
| `CampaignPage` | Bounded items plus next cursor |
| `ListCampaigns`, `GetCampaign` | Read use cases |
| `CampaignStatusAction`, `PauseCampaign`, `ResumeCampaign` | Shared control workflow and target state |
| `CampaignActionResult` | Action, changed flag, and safe campaign view |
| `CampaignOut`, `CampaignListOut`, `CampaignActionOut` | HTTP response contracts |
| `CampaignActionAuditHook` | Injected action outcome recorder |
| `CampaignActionRateLimitHook` | Injected per-seller limiter |

## 10. Database Changes

No new tables or migration. Read queries use `campaign_drafts` and `campaign_executions`. Actions update the latest execution's known provider status/failure code. Publication identity remains intact.

The latest execution is selected deterministically by update time and execution UUID. Broad model serialization would expose fields the route never intended to publish; the repository returns a small read record instead.

## 11. API Changes

| Endpoint | Permission | Contract |
|---|---|---|
| `GET /api/v1/campaigns` | `ads.read` | `items` and `next_cursor`, with optional filters |
| `GET /api/v1/campaigns/{campaign_id}` | `ads.read` | Safe detail or scoped 404 |
| `POST /api/v1/campaigns/{campaign_id}/pause` | `ads.manage` | Required `Idempotency-Key`; no override body |
| `POST /api/v1/campaigns/{campaign_id}/resume` | `ads.manage` | Required `Idempotency-Key`; no override body |

List query names are `status`, `product_id`, `ad_account_id`, `created_from`, `created_to`, `cursor`, and `limit`. Proposal listing still returns an array; campaign listing returns an envelope. Pause/resume returns 200 for a known result/no-op and 202 when the view carries upstream uncertainty. There is no budget-change route in this phase.

## 12. Security Considerations

Seller scope comes from verified identity, never list/body input. Foreign detail/action IDs produce scoped absence once the required gateway dependency is available. A missing configured gateway may fail dependency composition earlier with 503.

The response excludes raw proposal JSON, seller instructions, tokens, and credential references. Audit and rate-limit hooks exist, but the default audit implementation is structured logging and the default limiter does nothing. Neither proves an immutable audit trail or deployed rate enforcement. Those production features remain later work.

Resume can enable delivery. The current class does not load fresh stock or full publication policy; document and close that gap before presenting resume as a fully guarded production spend action.

## 13. Error Handling

Invalid filters/key/UUIDs produce canonical validation errors. Foreign resources return scoped 404. Nonpublished or unusable workflow state is rejected. Invalid/expired connection and unavailable gateway fail safely. Ambiguous status writes return the safe view with `UPSTREAM_STATE_UNCERTAIN` and 202, rather than inventing a provider state.

The failure prefix distinguishes **status-change** uncertainty from campaign-creation uncertainty. Last known `external_status` can coexist with a warning; the UI must give the warning priority.

## 14. Testing Strategy

API tests cover envelope shape, filters, permission denial, action/no-op/uncertain responses, and safe fields. Security tests try foreign campaign UUIDs and cursors. Real PostgreSQL tests exercise tied timestamps, stable pagination, latest-execution selection, and action serialization. Provider contract tests check fixed tool arguments, returned identifiers, invalid status, and no blind write retry.

The meaningful assertion for an ambiguous pause is retained publication identity and a warning, not a transitioned creation execution. A live staging test additionally verifies the provider actually changed the existing campaign.

## 15. Commands Used

```bash
uv run --locked pytest -q tests/api/test_campaigns.py tests/security/test_campaign_idor.py tests/contract/meta/test_meta_campaign_action_contract.py
uv run --locked pytest -q -m database tests/integration/campaigns/test_campaign_read_repository.py
```

Read-only runtime examples, after setting `TOKEN` as shown in [the walkthrough](MANUAL_WALKTHROUGH.md):

```bash
curl -sS -H "Authorization: Bearer $TOKEN" 'http://127.0.0.1:8000/api/v1/campaigns?limit=1' | uv run --locked python -m json.tool
curl -sS -H "Authorization: Bearer $TOKEN" 'http://127.0.0.1:8000/api/v1/campaigns?status=PAUSED' | uv run --locked python -m json.tool
```

## 16. How to Test It Manually

Start the Docker stack, migrate it, and generate a local development identity using the walkthrough. On a fresh database, listing should return `{"items":[],"next_cursor":null}`. This verifies route/auth/read composition, not publication or Meta connectivity.

With a real staging publication, use its **local draft UUID** for detail. Expect `PAUSED` and the same external ID visible in the provider. Request a pause with a unique operation key: an already-known paused campaign should be a no-op. Resume only in a controlled account where delivery is authorized; inspect provider status, then pause it again.

Repeat listing with `limit=1` when several records exist and follow `next_cursor`. Confirm no repeated row on stable data. A token for another seller must not retrieve or control the original campaign. To verify uncertainty, use an isolated provider fault after a status action, inspect the 202 warning, and confirm creation IDs and publication status remain intact.

Do not infer that live actions are configured from successful health checks. `app.state.meta_ads_gateway` requires deployment composition with both pause and resume capabilities.

## 17. Design Decisions

| Decision | Reason | Limit |
|---|---|---|
| Small public projection | Stable contract and secret exclusion | Not every internal state appears directly |
| Latest execution join | Show current durable attempt | Stored observation is not a live Meta read |
| Keyset pagination | Stable order with bounded query work | Cursor is not a frozen snapshot |
| Local desired-state no-op | Avoid unnecessary writes | Relies on last known state |
| Separate action uncertainty marker | Protect creation workflow | Needs status-specific reconciliation later |
| Injected audit/limit hooks | Keep use cases independent | Default hooks do not enforce full production guarantees |

## 18. What I Should Learn From This Phase

- [ ] Distinguish local campaign, execution, and external campaign IDs.
- [ ] Trace the read query and safe response projection.
- [ ] Explain `limit + 1` and timestamp/UUID ordering.
- [ ] Explain why published creation normally appears paused.
- [ ] Identify an uncertain pause/resume without changing creation state.
- [ ] Explain the difference between a hook and a deployed enforcement system.
- [ ] Identify the current fresh-stock validation gap in resume.

## 19. Interview Questions From This Phase

1. **Why expose a read model instead of an ORM instance?** It deliberately selects safe business fields and avoids coupling the API to secret-bearing storage.
2. **Why use two sort fields?** Timestamps can tie; the UUID makes ordering deterministic.
3. **How is the next cursor detected?** Fetch one extra record; return a cursor only when another page exists.
4. **Why is a published campaign often paused?** Publication creates paused external objects; enabling delivery is a distinct action.
5. **Why does an action timeout not enter creation recovery?** An existing campaign's status changed; retrying campaign creation is the wrong operation.
6. **Is `changed=false` a remote confirmation?** No. It may reflect a local desired-state no-op based on the last stored status.
7. **Does forwarding an idempotency key create a durable action ledger?** No. Local records, request binding, replay semantics, and upstream guarantees are separate concerns.
8. **What remains before production-safe resume?** Fresh relevant policy checks and verified provider behavior, plus the later enforced audit/rate-control systems.

## 20. Common Mistakes

Using external IDs as local UUIDs causes incorrect lookups. Treating the proposal array as the campaign envelope breaks clients. Ignoring an uncertainty warning hides risk. Passing arbitrary tool names or desired states bypasses the fixed operation boundary. Assuming an audit hook or limiter hook enforces production controls overstates current behavior.

## 21. Debugging Guide

| Symptom | Inspect | Explanation |
|---|---|---|
| Health works but actions return 503 | App-state gateway composition | Health does not resolve provider dependencies |
| Own campaign returns 404 | Local UUID and verified seller | Provider ID is not the route identifier |
| Cursor gives no items | Cursor ownership and filters | Foreign/missing cursor is scoped to empty |
| UI says uncertain but SQL says published | Failure prefix and warning projection | Creation succeeded; later status change is uncertain |
| Resume apparently succeeds without an HTTP call | Last stored external status | Desired-state no-op occurs before credential lookup |
| Actions are not throttled | Phase checkpoint / trusted limiter | The original P14 fallback was a no-op; P20 now enforces common Redis admission and asserts it in the action hook |

## 22. Connection to Previous Phases

P04 supplies identity and permissions. P09 supplies local draft identity. P11/P12 supply approval/publication evidence. P13 establishes creation uncertainty. P14 makes those facts visible while keeping subsequent status-action uncertainty distinct.

## 23. Preparation for the Next Phase

P15 periodically reads performance for published campaigns into PostgreSQL snapshots. An `ACTIVE` or `PAUSED` status says nothing by itself about profitability, conversions, delivery success, or available stock. Later analytics combine provider observations with authoritative order outcomes.

## 24. Final Phase Summary

### In one sentence

P14 exposes seller-scoped campaign visibility and fixed pause/resume actions with honest uncertainty.

### Before this phase

The backend stored publication evidence without a dedicated safe seller campaign view/control API.

### After this phase

Sellers can list and inspect local campaigns and request provider status changes through explicit operations.

### Most important engineering lesson

A useful campaign status must distinguish known creation success, last observed provider state, and an unresolved later action.
