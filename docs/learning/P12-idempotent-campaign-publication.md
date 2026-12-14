# P12 — Durable execution and idempotent paused publication

[Learning index](README.md) · [Project guide](PROJECT_GUIDE.md) · [Previous: P11](P11-exact-payload-approvals.md) · [Next: P13](P13-external-mutation-reconciliation.md)

## 1. What We Built

P12 is the first campaign creation write to Meta. It translates a currently valid approved proposal into one durable local execution and sends a fixed paused composite publication operation. “Published” means the intended external objects were verified and their IDs recorded; it does not mean the campaign is actively spending.

```text
Exact approved proposal
    -> persist execution/idempotency intent -> commit
    -> claim execution -> commit
    -> revalidate -> create PAUSED objects
    -> persist verified result OR explicit uncertainty -> commit
```

Before P12, approval was only a local human decision. After P12, a configured gateway can create campaign/ad-set/creative/ad objects while retaining evidence for recovery. P14 provides the separate explicit resume action.

## 2. Objectives of This Phase

| Category | Requirement | Implementation and reason |
| --- | --- | --- |
| Functional | Publish approved content paused | One typed fixed composite operation |
| Architecture | Separate durable intent, claim and external dispatch | `prepare`, `claim`, `dispatch` with caller-owned commits |
| Security | Recheck exact authorization and current facts | Owned draft, approval/hash/version/expiry, stock, budget, creative/account and usable connection |
| Reliability | One local execution for repeated intent | Required key, payload comparison, unique record and claim lock |
| Reliability | Preserve partial/unknown outcomes | Store external IDs and `RECONCILIATION_REQUIRED` rather than blind retry |
| Testing | Prove concurrency and failure behavior | Real DB key races, HTTP contracts and pre-write denial tests |

## 3. Files Created

| File | Purpose | Layer | Used By |
| --- | --- | --- | --- |
| `src/marketing_ai/infrastructure/database/models/executions.py` | Durable publication progress | Infrastructure | Execution repository |
| `src/marketing_ai/infrastructure/database/models/idempotency.py` | Seller/key to exact execution binding | Infrastructure | Idempotency repository |
| `src/marketing_ai/infrastructure/database/repositories/executions.py` | Scoped create/claim/progress retrieval | Infrastructure | Publication/recovery/actions |
| `src/marketing_ai/infrastructure/database/repositories/idempotency.py` | Unique key insertion and expiry | Infrastructure | Preparation |
| `src/marketing_ai/application/campaigns/publish.py` | Prepare/claim/revalidate/dispatch/result handling | Application | Route/worker wrapper |
| `src/marketing_ai/infrastructure/integrations/meta/mutations.py` | Fixed attempted-once write transport | Infrastructure | Gateway |
| `src/marketing_ai/workers/publish_campaign.py` | Commit-aware publication runner | Worker composition | Trusted caller |
| `src/marketing_ai/api/schemas/executions.py` | Safe execution output | Presentation | Publish endpoint |
| `migrations/versions/0006_create_campaign_executions.py` | Execution/idempotency schema | Migration | Alembic |
| `tests/unit/campaigns/test_publish_preconditions.py` | Validation/preconditions/results | Tests | Default suite |
| `tests/integration/campaigns/test_publish_idempotency.py` | Real key concurrency/tenancy/progress | Tests | Database selection |
| `tests/contract/meta/test_meta_publish_contract.py` | Fixed write shape, no retry, schema | Tests | Default suite |
| `tests/api/test_publish_campaign.py` | Authenticated HTTP orchestration | Tests | Default suite |

### `publish.py`

**Purpose:** coordinate one approved publication. **Responsibility:** prepare durable intent, atomically claim pending execution, reload facts, dispatch approved payload and classify evidence. **Must NOT do:** commit internally, blindly retry attempted writes or trust HTTP success alone. **Main component:** `PublishCampaign`. **Dependencies:** policy, repository/connection/gateway ports and domain records. **Used by:** HTTP and worker orchestration.

### `mutations.py`

**Purpose:** constrain external write capability. **Responsibility:** resolve credentials, select fixed tools, pass approved fields/key, apply deadline and translate safe failures. **Must NOT do:** accept arbitrary tools or retry a creation after an uncertain result. **Main component:** `MetaMutationClient`. **Dependencies:** trusted config/resolver/HTTP and errors/metrics. **Used by:** `MetaMcpGateway`.

### `publish_campaign.py`

**Purpose:** reuse durable claim/dispatch outside HTTP. **Responsibility:** commit claim before provider call and commit result afterward. **Must NOT do:** choose its own approval or treat a queue result as business authority. **Main component:** `run_publication`. **Dependencies:** service and injected commit callable. **Used by:** trusted composition; it is not a registered Celery publication task in the current P15 application.

## 4. Files Modified

| File | What Changed | Why |
| --- | --- | --- |
| `domain/advertising/meta_gateway.py` | Typed paused request/result and mutation method | Preserve explicit business/provider boundary |
| `infrastructure/integrations/meta/gateway.py` | Validated composite write mapping | Require matching account and complete paused result |
| `infrastructure/integrations/meta/schemas.py` | Paused/partial publication schemas | Reject malformed success claims |
| `api/v1/campaign_proposals.py` | Publish dependency, prepare/claim/dispatch commits, status mapping | Keep HTTP orchestration explicit |
| `migrations/env.py` | Registers execution/idempotency models | Schema/migration agreement |

## 5. Architecture Explanation

```text
HTTP publish + ads.manage + required key
    -> PublishCampaign.prepare -> PostgreSQL -> COMMIT A
    -> PublishCampaign.claim   -> PostgreSQL -> COMMIT B
    -> PublishCampaign.dispatch
         -> current policy + exact approval + active connection
         -> MetaAdsGateway.create_paused_campaign
              -> mutation client -> protected token + fixed provider tool
         -> persist external IDs/status/approval result -> COMMIT C
```

Commit A ensures intent exists before a provider effect. Commit B ensures a second claimant sees `EXECUTING`. Commit C records evidence. PostgreSQL and Meta cannot participate in a single ordinary ACID transaction; splitting phases does not remove uncertainty, but gives recovery something durable to inspect.

## 6. Request / Data Flow

1. HTTP requires verified seller context, `ads.manage` and a nonblank `Idempotency-Key`.
2. `prepare` locks the owned draft and reloads policy facts/material hash.
3. A live existing key must match payload and the same draft execution; return it rather than dispatching again.
4. For new intent, require an approved unexpired exact request with expected version.
5. Create `PENDING` execution and seller/key/hash binding, transition draft to `EXECUTING`, then commit.
6. `claim` locks execution and changes only `PENDING` to `EXECUTING`; commit before provider access.
7. Only the successful claimant calls `dispatch`.
8. `dispatch` reloads draft, validates exact approval/version/hash/current facts and resolves an active unexpired account connection.
9. Construct a typed request containing the approved objective/budget/creative/copy/CTA/locations and original key.
10. Call the fixed composite paused publication once; validate provider result.
11. Complete result records every external ID, sets execution/draft published and consumes approval. Partial/unknown/known-failure handling follows the table below.
12. Commit and return a safe execution projection.

The HTTP endpoint performs this orchestration inline. The worker wrapper is reusable, but the presence of a worker module does not prove asynchronous queue dispatch is wired.

## 7. Theory You Need to Understand

### Durable intent before external effect

**Definition:** record why an operation is allowed before making the remote call. **Why:** a process can disappear after remote acceptance. **Here:** execution/key/hash exist and are committed before mutation. **Without it:** an external campaign could exist with no local evidence tying it to approval.

### Idempotency is scoped intent identity

**Definition:** the same operation identity repeats safely. **Why:** client/network/worker retries are unavoidable. **Here:** seller/key/payload identify one execution; a claim guard prevents ordinary duplicate dispatch. **Without it:** concurrent repeated publication can create multiple operations.

Local idempotency is not a claim of provider-side exactly-once semantics. The adapter passes the key, but real provider/MCP support and lookup behavior must be verified.

### Ambiguous external writes

**Definition:** the caller cannot prove whether a remote effect happened. **Why:** timeout can occur after provider creation but before response delivery. **Here:** execution becomes reconciliation-required. **Without it:** treating timeout as proven failure and resending can duplicate spend-capable objects.

### Claiming and locking

**Definition:** a durable transition identifies one owner of work. **Why:** two callers may reach the same execution. **Here:** row-locked `PENDING -> EXECUTING` has one claimant. **Without it:** each caller could dispatch after checking the same old status.

## 8. Practical Implementation Explanation

### What each phase owns

| Method | Input | Output | Commit responsibility |
| --- | --- | --- | --- |
| `prepare` | Seller, actor, draft, key, aware time | Execution plus `created` | Caller commits before claim/write |
| `claim` | Seller, execution, time | Execution plus `claimed` | Caller commits before dispatch |
| `dispatch` | Seller, execution, time | Stored outcome | Caller commits result |

An existing idempotency record is replayed only while its lookup TTL is valid. Expired records can be deleted, but the draft's current state/approval requirements still prevent expiration from authorizing an arbitrary repeat. Executions retain historical external evidence.

Preparation handles a key-insert race using the winning idempotency record; an unneeded losing provisional execution is deleted within the transaction. Keys are scoped to seller, so separate sellers may reuse the same string.

Current write-time stock policy checks positive stock. Initial P10 product eligibility uses the configured advertising minimum and other risk gates. Do not describe these as the identical policy: publication currently does not rerun the full P10 eligibility composite or require the original advertising-stock minimum.

### Result classification

| Observation | Execution/draft result | Approval handling |
| --- | --- | --- |
| All four external IDs and `PAUSED` | `PUBLISHED` | Consumed |
| Partial IDs / partial result | `RECONCILIATION_REQUIRED`, retain returned IDs | Consumed; no new creation authority from that approval |
| Known pre-write policy/approval denial | `FAILED` | Consume if still approved |
| Attempted write timeout, outage, invalid response or configured ambiguous rate case | `RECONCILIATION_REQUIRED` | Retain approved state for recovery checks |

The same error code can require different treatment before versus after dispatch. A stock validation error happens before provider effect; a timeout from the attempted mutation may mean the campaign already exists.

The route validates current JWT permission at entry. The worker wrapper receives trusted persisted seller/execution IDs; it does not independently re-fetch platform role membership. Documentation must not infer continuous identity revocation checks that are absent from this wrapper.

## 9. Important Classes, Functions, Interfaces, and Schemas

| Name | Type | File | Responsibility |
| --- | --- | --- | --- |
| `PublishCampaign` | Use case | `application/campaigns/publish.py` | Durable publication phases |
| `PublicationPreparation`, `PublicationClaim` | Records | Same | New/replayed and claimant outcomes |
| `CampaignExecution`, `IdempotencyRecord` | Domain records | `domain/advertising/entities.py` | Durable operation identity/evidence |
| `MetaPausedCampaignRequest`, `MetaPausedCampaign` | Gateway records | `domain/advertising/meta_gateway.py` | Approved write and normalized result |
| `ExecutionRepository`, `IdempotencyRepository` | Adapters | Database repositories | Scoped progress/key storage |
| `MetaMutationClient` | Adapter | `infrastructure/integrations/meta/mutations.py` | Attempted-once fixed write |
| `run_publication` | Worker helper | `workers/publish_campaign.py` | Claim/result commit orchestration |

## 10. Database Changes

Migration `0006_create_campaign_executions.py` creates:

| Table | Important structure |
| --- | --- |
| `campaign_executions` | UUID execution PK; indexed seller/draft/status; FK draft and approval; actor/key/hash; local status/times; nullable campaign/ad-set/creative/ad IDs, observed external status and safe failure code |
| `idempotency_records` | UUID record PK; seller/key uniqueness; payload hash; unique execution FK; creation/expiry timestamps |

```text
campaign_drafts -> approvals
       |              |
       +-> campaign_executions <- idempotency_records
```

Execution models and keys enforce specific constraints, not every business policy. Seller scoping remains required in repository predicates. The write preparation, claim and outcome use separate committed phases; a rollback of the final local transaction cannot undo an external Meta creation.

## 11. API Changes

`POST /api/v1/campaign-proposals/{draft_id}/publish` requires `ads.manage`, owned draft and mandatory `Idempotency-Key`. There is no budget/creative override body: the execution derives content from the approved stored proposal.

Response includes execution/draft/approval IDs, status/times, safe external IDs/status and failure code. New verified publication is 201; replay is 200; a nonfinal or nonpublished execution is returned with 202. Inspect the returned status: 202 does not mean verified success, and even a recorded known failure can be represented in that execution response.

Entry/preparation errors use the canonical envelope: 401/403, 404, 409, validation and dependency failures. Post-dispatch uncertainty is durable execution state rather than a misleading generic success message.

## 12. Security Considerations

Only one fixed composite paused write is available. Credentials are resolved in infrastructure and sent in the provider authorization header. Current owned references, usable connection, approval payload/version/expiry, budget and stock are checked before the mutation. A changed exact payload cannot be substituted by the client or AI.

New objects remain paused so the creation operation does not immediately enable delivery. Full immutable audit and admin kill-switch infrastructure are planned separately; existing execution/approval records are durable provenance, not a claim that P19's complete audit system already exists.

## 13. Error Handling

| Failure | Expected Behavior | Why |
| --- | --- | --- |
| Invalid/missing key | Input denial | Publication needs stable identity |
| Key reused for changed content/draft | Conflict | Intent cannot change under one identity |
| Changed stock/approval/connection before write | Failed or preparation denial, no Meta effect | Fail closed on current facts |
| DB failure before committed intent | No mutation may start | Authoritative persistence is required |
| Timeout/malformed result after attempted write | Reconciliation-required | External result is uncertain |
| Partial provider success | Preserve IDs and uncertainty | Evidence must survive recovery |
| Complete paused result | Persist verified published state | Transport success alone is insufficient |

## 14. Testing Strategy

Precondition tests prove changed approval/version/hash, empty stock and missing connection block writes. Contract tests inspect fixed tool shape, header-only credential handling, same key, partial/malformed IDs and no attempted-write retry. API tests prove mandatory key, permissions and commit-aware response handling.

Real PostgreSQL tests prove seller-scoped keys, partial evidence persistence and two concurrent key insertions resolving to one execution. These local proofs do not establish exactly-once remote creation on an unverified deployed provider contract; P13 tests add lookup-based recovery.

## 15. Commands Used

```bash
uv run --locked pytest -q tests/unit/campaigns tests/api/test_publish_campaign.py tests/contract/meta/test_meta_publish_contract.py
uv run --locked pytest -q -m database tests/integration/campaigns/test_publish_idempotency.py
uv run --locked ruff check .
uv run --locked mypy src tests
```

## 16. How to Test It Manually

Use a sandbox/test provider whose contract supports paused creation and original-key lookup. Start with an approved exact draft from the walkthrough; basic Docker health is insufficient to supply those dependencies.

```bash
curl -i -X POST -H "Authorization: Bearer $TOKEN" \
  -H 'Idempotency-Key: learning-publication-1' \
  "$BASE/api/v1/campaign-proposals/$DRAFT_ID/publish"
```

Record execution ID/status and all returned external IDs. A successful result must say `PUBLISHED` and external status `PAUSED`. Inspect the sandbox objects and safe execution/idempotency SQL. Repeat the same request/key: expect the same execution and no new logical provider creation.

Try publishing an unapproved separate draft: expect rejection before provider access. Use an authorized test adapter to simulate timeout after creation; verify reconciliation-required instead of sending a second blind creation. Keep objects paused; activation is a separate user action capable of enabling spend.

## 17. Design Decisions

**Three durable phases:** makes the crash model explicit. One long transaction around provider access would not make the provider atomic and would hide intent until commit.

**Paused composite operation:** simplifies approved payload handling while retaining safety. A real integration could create objects in stages, but must persist stage evidence and preserve the same approved intent.

**No attempted-write automatic retry:** favors uncertainty/recovery over accidental duplication. Reads can be retried; writes of unknown outcome need lookup first.

**Stored execution history:** outlives a broker result and supports support/reconciliation. Redis is not authoritative publication history.

## 18. What I Should Learn From This Phase

- [ ] Explain why prepare and claim are committed before provider access.
- [ ] Distinguish published/paused from active/spending.
- [ ] Explain local idempotency versus verified remote guarantees.
- [ ] Classify pre-write failure, partial success and ambiguous write.
- [ ] Explain why local rollback cannot undo Meta creation.
- [ ] Trace approval consumption versus retention on uncertain outcomes.

## 19. Interview Questions From This Phase

**Q: Why save intent before calling Meta?** A crash after remote acceptance must leave recoverable local evidence.

**Q: What prevents ordinary duplicate dispatch?** Unique key binding and a durably committed row-locked claim.

**Q: Does an expired key make publication safe to repeat?** No; current draft/approval state and exact payload requirements still apply.

**Q: Why is timeout not known failure?** The provider may have committed its side effect before the caller timed out.

**Q: What does `PUBLISHED` mean?** Complete verified external IDs in the intended paused creation state.

**Q: Does the publication helper register a Celery task?** No; it is commit-aware orchestration available to trusted callers.

## 20. Common Mistakes

Dispatching before intent commit creates unrecoverable remote effects. Reusing a new key to “fix” an uncertain write can create a second campaign. Treating 202 as final success hides uncertainty. Passing a caller budget override breaks exact approval. Calling `dispatch` outside its claim/commit orchestration defeats the intended single-claim workflow.

## 21. Debugging Guide

**Problem:** 409 before execution. **Cause:** stale approval/version/hash/key or wrong draft state. **Diagnose:** inspect exact snapshot relationships. **Fix:** obtain a fresh valid proposal/approval, not a different key for unknown remote state.

**Problem:** execution stays `EXECUTING`. **Cause:** caller crashed after claim. **Diagnose:** inspect safe timestamps and provider key evidence. **Fix:** use P13 recovery when stale, not direct dispatch replay.

**Problem:** `RECONCILIATION_REQUIRED`. **Cause:** attempted write outcome unknown/partial. **Diagnose:** retain IDs/key and consult the runbook. **Fix:** lookup external state before deciding any retry.

## 22. Connection to Previous Phases

P11 supplies exact approval/policy. P09 supplies versioned draft intent. P07 supplies usable linked connection/credential reference. P08 supplies gateway/schema/error patterns. P03 supplies commits and locking. P04 supplies caller permission and provenance.

## 23. Preparation for the Next Phase

P13 receives durable keys, timestamps, failure codes and partial IDs for reconciliation. It can inspect known remote results rather than guessing from a network failure. P14 can project verified published objects and provide explicit pause/resume.

## 24. Final Phase Summary

### In one sentence

P12 turns exact approved intent into a durable, claimable paused publication with honest outcome evidence.

### Before this phase

The service could approve proposals but had no external campaign creation path.

### After this phase

Verified creation is recorded, repeated intent converges locally, and unknown results are retained for recovery.

### Most important engineering lesson

Cross-system writes cannot rely on database rollback; they need durable intent, stable identity and explicit reconciliation.
