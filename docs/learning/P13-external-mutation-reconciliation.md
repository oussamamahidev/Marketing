# P13 — Recovering Uncertain Meta Mutations

Read after [P12 publication](P12-idempotent-campaign-publication.md). Continue with [P14 campaign controls](P14-campaign-management-api.md). The [project guide](PROJECT_GUIDE.md) explains how recovery fits the whole application.

## 1. What We Built

P13 adds a recovery use case for campaign creation when the application cannot prove what happened at Meta. It reads durable execution records, searches Meta using the original operation key, and updates PostgreSQL from the observed result. A retry becomes possible only after an appropriate lookup and renewed validation.

The phase includes callable worker helpers, a stale-execution scanner, failure classification, bounded retry delays, and an operator runbook. The current Celery application schedules performance synchronization; it does **not** register these reconciliation helpers as a periodic job. A helper module and a running scheduled service are different deliverables.

## 2. Objectives of This Phase

Prevent duplicate advertising objects after a timeout or process crash. Preserve partial external identifiers so an operator can recover the original operation. Distinguish a safe read retry from an uncertain write. Recheck approval and policy before any new mutation, and serialize concurrent recovery attempts against the same execution.

## 3. Files Created

Paths below are relative to `src/marketing_ai/` unless they start with `docs/` or `tests/`.

| File | Responsibility |
|---|---|
| `application/campaigns/reconcile.py` | Lookup-first recovery and deterministic outcome classification |
| `infrastructure/database/repositories/reconciliation.py` | Bounded selection of stale durable attempts |
| `workers/reconciliation.py` | Commit each attempt, refresh time, and delay only safe retries |
| `docs/runbooks/meta-ambiguous-write.md` | Operator investigation and recovery sequence |
| `tests/integration/campaigns/test_reconciliation.py` | Real PostgreSQL stale selection and concurrent recovery |
| `tests/resilience/test_meta_timeout_after_create.py` | Lost-response recovery without duplicate creation |
| `tests/resilience/test_double_worker.py` | Concurrent-worker behavior and bounded retries |

## 4. Files Modified

The advertising failure vocabulary, gateway protocol, and Meta adapter gain lookup and classification behavior. Existing draft, approval, and execution repositories support locked recovery updates. P12 publication supplies the original key and durable evidence that P13 needs. No new business endpoint or database revision is introduced by this phase.

File tables describe responsibilities of the implemented phase; they are not a claim that every listed change belongs to the current documentation-only edit.

## 5. Architecture Explanation

PostgreSQL owns the workflow record. Meta owns the external advertising objects. Neither database can atomically commit the other's state. Reconciliation bridges that gap through an observed external outcome, rather than assuming a failed HTTP response means no campaign exists.

```mermaid
flowchart TD
    A[Stale durable execution] --> B[Lock execution and draft]
    B --> C[Resolve active seller connection]
    C --> D[Lookup original operation key]
    D --> E{Observed outcome}
    E -->|Complete and paused| F[Persist IDs and mark published]
    E -->|Partial| G[Preserve IDs and remain uncertain]
    E -->|No match| H[Revalidate exact approval and policy]
    H --> I[One paused create with original key]
    I --> J[Classify and persist outcome]
```

The application decides recovery behavior. The adapter performs a fixed lookup or mutation. The worker decides when to invoke the use case and commits its result. An LLM has no role in this sequence.

## 6. Request / Data Flow

Consider a request whose external create succeeded but whose response was lost. P12 has already committed an execution with the original key. After the stale threshold, the scanner selects it. Recovery locks the execution, reads the matching seller-owned draft, resolves a valid connection, and looks up that key remotely. If the full paused publication is found, it stores the external campaign, ad-set, creative, and ad identifiers and marks the local draft/execution published. It sends no second create.

If a remote read fails, the outcome stays uncertain. If the lookup finds a partial result, known identifiers are retained. If a trustworthy lookup reports no result, a new create remains conditional on current policy, matching payload, valid approval, and the original key.

## 7. Theory You Need to Understand

### Distributed uncertainty

A local transaction can roll back local SQL. It cannot undo a request Meta already accepted. There is a failure window between remote success and local recording, even when the application carefully commits its intent first.

### At-least-once delivery and idempotency

Workers may receive the same task more than once. The execution ID identifies the durable attempt, while its original idempotency key identifies the remote logical operation. Reusing that key and locking local rows controls duplicate work. This is not a claim of universal exactly-once execution; the deployed provider must honor the key and lookup contract.

### Lookup absence and consistency

An eventually consistent provider may temporarily hide a recently created object. A generic search returning no objects is insufficient evidence for a safe retry. Deployment must verify that the original-key lookup provides the guarantees this recovery protocol relies on. Contract tests against a fake demonstrate local behavior, not the live provider's consistency semantics.

### Retry categories

Safe read failures and known pre-write failures differ from a timeout after dispatch. Backoff reduces repeated load; it does not transform an ambiguous write into a safe write. Permanent authentication or validation failures need repair, rather than more requests.

## 8. Practical Implementation Explanation

### Step 1: find candidates

`ReconciliationRepository.list_stale()` selects only `EXECUTING` or `RECONCILIATION_REQUIRED` records whose update time is older than the configured threshold. It orders by update time and execution ID and respects the caller's batch limit. The global scanner is an internal operational capability; it is not a seller-accessible cross-tenant endpoint.

### Step 2: lock and scope

`ReconcileCampaign.execute()` validates UUIDs and an aware timestamp, locks the seller-owned execution, and then locks its draft. Already terminal records return unchanged. Missing or incompatible local records become a controlled permanent failure without discarding external identifiers.

### Step 3: lookup before mutation

Recovery calls `find_paused_campaign()` with the owned account, protected credential reference, and **original** key. A complete paused result is reconciled as success. An account mismatch cannot be accepted as success. Partial results preserve accumulated evidence and remain unresolved.

### Step 4: conditionally retry creation

Only a no-match outcome can reach policy and approval revalidation. If these pass, recovery uses the same fixed paused creation contract as publication. A newly ambiguous outcome stops immediate retries; the next recovery attempt begins with lookup again.

### Step 5: commit and retry safely

`reconcile_execution()` commits each attempt before waiting. It retries only categories whose `should_retry_now` permits it, up to the configured safe-retry bound. Subsequent attempts refresh the clock so an approval that expires during backoff is correctly rejected. Exponential delay with jitter is capped by the configured timeout.

The current use case holds row locks across bounded remote operations. This serializes recovery but can block competing transactions. It is a concrete tradeoff, not evidence that long-running remote work is free of database contention.

## 9. Important Classes, Functions, Interfaces, and Schemas

| Symbol | Input and result | Why it matters |
|---|---|---|
| `ReconcileCampaign` | Seller ID, execution ID, aware time → recovery result | Owns lookup-first decision logic |
| `ReconciliationResult` | Execution plus failure category | Separates durable state from retry advice |
| `should_retry_now` | Category → boolean | Keeps ambiguous writes out of immediate retry loops |
| `ReconciliationRepository.list_stale` | Time, threshold, limit → executions | Bounds recovery scanning |
| `reconcile_execution` | Service, commit callback, limits, clock | Makes transaction timing and retries explicit |
| `reconcile_stale_executions` | Scanner plus recovery dependencies | Drives a bounded batch sequentially |
| `bounded_backoff_seconds` | Attempt, timeout, jitter | Rejects invalid inputs and caps delay |
| `MetaAdsGateway.find_paused_campaign` | Original key and owned account | Observes the original operation |

## 10. Database Changes

No new migration. P13 uses the P12 execution and idempotency tables and the existing draft/approval records. Important investigation fields are execution status, update time, original key, approved hash, failure code, and all external IDs.

Partial evidence is cumulative. A later incomplete response must not erase identifiers already recorded. A row lock prevents two cooperating transactions from simultaneously deciding to recreate the same execution; local correctness also depends on all mutation paths following the locking contract.

## 11. API Changes

P13 introduces no public reconciliation route. Operators inspect durable records and invoke a properly composed recovery service or worker helper. The caller must provide scoped repositories, gateway, policy, session, and commit callback. Starting the current Beat process alone does not add this recovery schedule.

P14 subsequently exposes a safe campaign projection with an uncertainty warning; it does not make the raw execution record public.

## 12. Security Considerations

Every recovery attempt re-enters a seller-scoped execution lookup. The scanner's broad visibility must remain restricted to trusted worker composition. Credentials are resolved only through protected references and must never be placed in task payloads, tickets, logs, or SQL exports.

Discovery of an already-created campaign may complete recovery even after the original approval has expired: it records an existing fact. A **new** mutation requires a still-valid approval and current policy. A partial publication consumes approval, so a later missing lookup does not silently authorize a fresh create.

## 13. Error Handling

| Outcome | Durable meaning | Immediate behavior |
|---|---|---|
| Complete paused publication found | Known success | Store IDs and publish locally |
| Partial publication found | Known partial evidence | Preserve IDs; remain uncertain |
| Safe lookup timeout/dependency failure | Read could not establish outcome | Bounded safe-read retry |
| Rate limiting | Provider unavailable at this time | Bounded classified retry |
| Invalid approval or changed payload | New write unauthorized | Controlled permanent failure |
| Invalid/expired connection | Authentication repair needed | Controlled permanent failure |
| Timeout after retry dispatch | New write outcome unknown | Stop immediate retry; next attempt looks up first |

Failure codes are safe operational vocabulary. Raw provider responses and exception text are not user-facing diagnostics.

## 14. Testing Strategy

Pure/resilience tests control the gateway's sequence: accept-create-then-timeout, lookup-find, lookup-fail, lookup-absent, and partial publication. They verify the number of writes and retained identifiers, not just the final enum.

Real PostgreSQL integration verifies stale filtering, bounded ordering, seller scope, and simultaneous row-lock behavior. Retry tests check commit-before-sleep and a refreshed clock. These tests establish local recovery logic; live staging verification must additionally establish provider key persistence, lookup completeness, and duplicate behavior.

## 15. Commands Used

From the repository root:

```bash
uv run --locked pytest -q tests/resilience/test_meta_timeout_after_create.py tests/resilience/test_double_worker.py
uv run --locked pytest -q -m database tests/integration/campaigns/test_reconciliation.py
```

Use [the manual walkthrough](MANUAL_WALKTHROUGH.md) for Docker startup and scoped SQL inspection. Integration tests manage disposable infrastructure; do not use a production database as their target.

## 16. How to Test It Manually

First complete one approved staging publication through the real HTTP flow. Record the draft, approval, execution, original key, and external IDs. Use a provider/proxy fault mechanism in an isolated staging environment to lose the create response after remote acceptance. This must preserve the original durable attempt; do not simulate recovery by manually changing SQL statuses.

Inspect its scoped execution and confirm uncertainty. Invoke the composed recovery helper once. Verify the provider lookup occurs before any possible create, the original key remains unchanged, and a discovered complete publication results in local `PUBLISHED`. Inspect Meta Ads Manager to confirm exactly the original paused campaign exists.

Repeat with a controlled partial provider result and with temporary lookup failure. Expect retained identifiers and uncertainty. For expired approval, distinguish lookup-discovered success from no-match: the latter must not create. If no production gateway or scheduled recovery composition exists, this live scenario is a prerequisite-driven exercise, not a completed end-to-end verification.

## 17. Design Decisions

| Decision | Benefit | Cost or limit |
|---|---|---|
| Recover from durable execution | Survives HTTP/process loss | Requires reliable database state |
| Lookup original key first | Avoids blind duplicate writes | Depends on provider lookup semantics |
| Preserve partial identifiers | Supports cleanup and investigation | Does not automatically repair arbitrary partial objects |
| Revalidate before new create | Prevents stale approvals authorizing spend | Some old attempts require new approval or operator repair |
| Hold row locks during recovery | Serializes cooperating workers | Remote latency can increase lock contention |
| Explicit retry categories | Prevents retrying ambiguous writes immediately | Needs accurate adapter classification |

## 18. What I Should Learn From This Phase

- [ ] Explain the gap between remote success and local commit.
- [ ] Distinguish an execution ID from a remote idempotency key.
- [ ] Explain why a lookup failure is different from a lookup reporting absence.
- [ ] Trace how partial identifiers survive later attempts.
- [ ] Explain why time must be refreshed after backoff.
- [ ] Identify the recovery helper and the missing periodic registration.
- [ ] Describe the provider guarantees needed before safe creation retry.

## 19. Interview Questions From This Phase

1. **Why not retry every failed create request?** The provider may have accepted it before the response was lost. Retrying without observation can duplicate campaigns.
2. **What makes a retry safe?** Known read-only or known pre-write behavior, or a sufficiently authoritative no-match lookup followed by valid policy and the original operation key.
3. **Can a database rollback undo Meta creation?** No. It changes local state only; recovery must observe the external system.
4. **Why retain partial IDs?** They identify objects already created and prevent losing cleanup or duplicate-detection evidence.
5. **Why does an expired approval not always block successful reconciliation?** Recording an existing remote success creates no new mutation. Creating after no-match still requires valid approval.
6. **Why refresh the retry clock?** A previously valid approval can expire during backoff, and eligibility must use the time of the new attempt.
7. **Does a worker helper imply automatic recovery is deployed?** No. It must be registered, scheduled, composed, and observed in the running deployment.
8. **What is the limit of row locking?** It serializes local cooperating transactions; it does not create a distributed transaction or prove external uniqueness.

## 20. Common Mistakes

Creating a new key during recovery defeats matching the original operation. Treating a failed lookup as no-match invents certainty. Deleting partial IDs removes evidence. Retrying with a frozen timestamp can accept expired approval. Treating a pause/resume timeout as campaign-creation uncertainty sends an existing campaign through the wrong recovery process.

## 21. Debugging Guide

| Symptom | Evidence to inspect | Next step |
|---|---|---|
| Execution never selected | Status, update time, threshold, batch limit | Verify eligibility and actual scheduler wiring |
| Repeated lookup failures | Safe category, retry count, correlation ID | Repair connection/transport without resending create |
| Partial record persists | Known external IDs and provider objects | Follow operator runbook; preserve evidence |
| Approval failure after no-match | Expiry, payload hash, draft version | Repair through authorized approval workflow |
| Concurrent workers block | Lock order and bounded remote latency | Inspect contention; avoid manual competing writes |
| Beat runs but recovery never occurs | Registered task list and schedule | Current schedule covers performance sync only |

See the [ambiguous-write runbook](../runbooks/meta-ambiguous-write.md) for the operational sequence.

## 22. Connection to Previous Phases

P03 supplies transactions and row locking. P04 supplies seller scope. P05 supplies deterministic decisions and explicit uncertainty states. P07/P08 supply protected credentials and a narrow gateway. P11 supplies exact approval evidence. P12 supplies committed intent and original operation identity.

## 23. Preparation for the Next Phase

P14 turns draft/execution facts into a safe seller-facing campaign view and adds explicit pause/resume controls. P15 supplies Celery infrastructure for performance synchronization. Recovery scheduling still needs explicit deployment composition; do not infer it from the presence of Celery dependencies.

## 24. Final Phase Summary

### In one sentence

P13 recovers uncertain campaign creation by observing the original operation before considering another mutation.

### Before this phase

Publication could durably record uncertainty, but had no complete lookup-first recovery driver.

### After this phase

The service can reconcile complete/partial results and conditionally retry safely through callable, bounded helpers.

### Most important engineering lesson

In a distributed write, an unknown response is an unknown outcome; observation and preserved operation identity are essential.
