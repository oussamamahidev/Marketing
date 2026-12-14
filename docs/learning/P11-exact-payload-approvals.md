# P11 — Human decisions, payload hashes, and versioned approval

[Learning index](README.md) · [Project guide](PROJECT_GUIDE.md) · [Previous: P10](P10-ai-campaign-proposals.md) · [Next: P12](P12-idempotent-campaign-publication.md)

## 1. What We Built

P11 records an authorized human decision about one exact campaign proposal. The approved intent is not “advertise this product however the system wants.” It is the material payload the user reviewed, identified by seller, draft, proposal version and cryptographic hash.

```text
P10 validated structured DRAFT
    -> current-fact policy validation
    -> persisted PENDING approval snapshot
    -> authorized APPROVE or REJECT decision
    -> P12 may attempt publication after fresh revalidation
```

Approval does not itself call Meta. The graph marks `approval_required` and ends. PostgreSQL plus explicit request/decision endpoints provide the persisted human boundary. There is no LangGraph checkpoint-backed `interrupt()`/`Command(resume=...)` execution in this implementation; the prompt permits an equivalent persisted boundary, which is what the code uses.

## 2. Objectives of This Phase

| Category | Requirement | Implementation and reason |
| --- | --- | --- |
| Functional | Request/decide approval | Separate use cases and HTTP endpoints |
| Architecture | Persist human boundary independently of AI execution | Graph marker ends generation; DB record resumes business intent through explicit APIs |
| Security | Bind decision to exact intent | Canonical material payload, SHA-256, seller scope and actor attribution |
| Security | Approval does not grant permission | `ads.manage` requests and `ads.approve` decides |
| Reliability | Detect stale/double decisions | Expected versions, locked approval and replay checks |
| Testing | Prove changes invalidate approval | Hash, expiry, ownership, repeated decision and tampering tests |

## 3. Files Created

| File | Purpose | Layer | Used By |
| --- | --- | --- | --- |
| `src/marketing_ai/infrastructure/database/models/approvals.py` | Approval row and exact-snapshot uniqueness | Infrastructure | Repository/Alembic |
| `src/marketing_ai/infrastructure/database/repositories/approvals.py` | Scoped requests, locked decisions, entity reconstruction | Infrastructure | Approval/publication/recovery |
| `src/marketing_ai/application/proposals/request_approval.py` | Current policy, material payload, request creation | Application | Request endpoint/P12/P13 |
| `src/marketing_ai/application/proposals/decide_approval.py` | Exact-payload decision and replay semantics | Application | Decision endpoint |
| `src/marketing_ai/ai/nodes/approval.py` | Mark human approval required | AI boundary | Campaign graph |
| `src/marketing_ai/api/schemas/approvals.py` | Decision/output contracts | Presentation | Proposal routes |
| `migrations/versions/0005_create_approvals.py` | Approval persistence | Migration | Alembic |
| `tests/unit/approvals/test_payload_hash.py` | Payload, policy, replay, expiry | Tests | Default suite |
| `tests/integration/approvals/test_approval_repository.py` | Real scoped persistence/uniqueness | Tests | Database selection |
| `tests/api/test_approvals.py` | HTTP request/decision controls | Tests | Default suite |
| `tests/security/test_approval_tampering.py` | Changed intent and foreign resources | Tests | Security selection |

### `request_approval.py`

**Purpose:** prove what can be shown for approval and record its snapshot. **Responsibility:** reload authoritative facts, validate structured proposal consistency, hash material content and create/replay a request. **Must NOT do:** publish or let a model mark itself approved. **Main components:** `ProposalApprovalPolicy`, `material_execution_payload`, `RequestApproval`. **Dependencies:** domain policies/value objects and reader/repository contracts. **Used by:** request, decision, publication and reconciliation.

### `decide_approval.py`

**Purpose:** record one consistent human decision. **Responsibility:** lock the owned request, validate status/version/expiry/hash/current facts, persist decision and draft transition together. **Must NOT do:** infer authority from possession of an approval UUID. **Main component:** `DecideApproval`. **Dependencies:** proposal/approval ports and policy. **Used by:** decision endpoint.

### `approvals.py` repository

**Purpose:** store/reconstruct domain approvals safely. **Responsibility:** scoped lookup, exact-snapshot uniqueness, savepoint replay and locked updates. **Must NOT do:** commit or authorize a route. **Main component:** `ApprovalRepository`. **Dependencies:** SQLAlchemy and domain entity/value types. **Used by:** P11–P13 use cases.

## 4. Files Modified

| File | What Changed | Why |
| --- | --- | --- |
| `ai/graphs/campaign_creation.py` | Valid result reaches approval marker before ending | State explicitly signals human boundary |
| `api/v1/campaign_proposals.py` | Request/decision composition, output mapping, commits and metrics | Expose explicit human actions |
| `domain/advertising/policies.py` | Canonical payload/approval checks are consumed | Keep financial invariants deterministic |
| `database/repositories/campaign_drafts.py` | Reserved-budget aggregation and expected-version status updates | Check current seller commitments and stale state |
| `migrations/env.py` | Registers approvals model | Migration/schema agreement |

## 5. Architecture Explanation

```text
Human API request
    -> verified Principal + required permission + SellerContext
    -> RequestApproval / DecideApproval
        -> ProposalApprovalPolicy
             -> owned references + context loader
             -> stock / budget / CTA / hash domain policies
        -> draft repository + approval repository
    -> one caller-owned transaction -> safe output

AI graph -> approval_required marker -> END
```

A graph state flag is neither an authorization decision nor a durable approval. The database entity contains the human evidence. P12 consumes that entity only after new checks. Repository `flush` exposes SQL effects inside the transaction; the route commits the approval and draft change together.

## 6. Request / Data Flow

### Requesting approval

1. `ads.manage` identity selects an owned draft UUID.
2. Draft status must be `DRAFT` or a matching existing `PENDING_APPROVAL` replay.
3. `ProposalApprovalPolicy` parses stored structured AI data.
4. Objective, budget and creative in that data must agree with draft fields; CTA must match the supported objective.
5. Re-read product/creative/account references and loader facts; compare resource/seller identities.
6. Creative must be active/approved, stock must be positive, and current-plus-reserved budgets must pass limits.
7. Compute material payload hash and configured approval expiry.
8. Create a request snapshot and increment draft version/status to pending within the same transaction.
9. Commit; return 201 new, or 200 for a matching pending request replay.

### Deciding

Identity must grant `ads.approve`. The service loads the owned draft and locks the owned approval, verifies the approval belongs to the path draft, checks expected draft version, request expiry and current payload/policy, then records the decision actor/time. It increments draft version and sets `APPROVED` or `REJECTED`. A repeated same decision returns the old result only after version/hash/policy checks; changing the decision conflicts.

## 7. Theory You Need to Understand

### Canonicalization

**Definition:** encode equivalent structured values in one deterministic representation. **Why:** different dictionary insertion orders should not invalidate equivalent intent. **Here:** sorted string keys, explicit UUID conversion, compact UTF-8 JSON and supported primitive types. **Without it:** equivalent data can hash differently, or unsupported floating-point values can make intent ambiguous.

### Cryptographic payload hash

**Definition:** a digest commits to payload bytes. **Why:** detect changes between display/decision/execution. **Here:** SHA-256 identifies the material execution payload. **Without it:** approval might be reused after budget, copy, targeting or creative changes. A hash is not encryption and does not prove who approved; actor, status and authorization checks are separate.

### Optimistic concurrency and versioning

**Definition:** updates succeed only when the observed version still matches. **Why:** concurrent edits/state changes must not silently overwrite each other. **Here:** draft updates include `expected_version` and increment the version. **Without it:** one decision can approve data changed by another operation.

### Time-of-check versus time-of-use

**Definition:** a fact can change after validation and before action. **Why:** stock, account usability and permissions are not static. **Here:** checks run at request, first decision and publication. **Without it:** yesterday's approval could publish out-of-stock content today. Approval expiry supplements revalidation; it cannot replace it.

## 8. Practical Implementation Explanation

Material payload fields are: payload format version, draft ID, product ID, creative ID, ad account ID, objective, budget centimes, instructions and the complete stored AI proposal. Including the AI proposal also binds copy, targeting and version metadata. The draft's lifecycle `status` and row `version` are not payload fields; they are checked separately.

```python
payload_hash = execution_payload_hash(material_execution_payload(draft))
```

The generic domain canonicalizer supports null, strings, booleans, integers, UUIDs, sequences and mappings with string keys. Unsupported types are rejected. It does not hash raw Pydantic/SQLAlchemy objects or floating-point money.

### Version arithmetic you should be able to trace

| Event | Draft version relative to captured version `v` | Draft status | Approval |
| --- | --- | --- | --- |
| Snapshot request from draft | `v` | `DRAFT` | Request stores `proposal_version=v` |
| Request transaction finishes | `v+1` | `PENDING_APPROVAL` | `PENDING` |
| Human decision finishes | `v+2` | `APPROVED` or `REJECTED` | Corresponding decision |
| P12 prepares execution | `v+3` | `EXECUTING` | Approved until result handling |

These are lifecycle version increments, not money or configurable limits. They explain why a pending replay looks up `draft.version - 1`, a decision expects `request.proposal_version + 1`, and publication expects later relationships. Arbitrary edits must invalidate the binding rather than preserving old version/hash checks.

`reserved_budget_centimes` includes this seller's pending/approved/executing/published drafts, excluding the current draft to avoid double counting. This is a query-based policy input, not a distinct reservation ledger or a guarantee of seller-wide atomic quota claims across separate campaigns.

The current approval policy requires a valid stored AI proposal. A manual-only P09 draft therefore cannot pass this approval path. The stock API also does not provide a general edit/new-cycle endpoint for repairing a rejected draft; create a new valid proposal through supported APIs.

## 9. Important Classes, Functions, Interfaces, and Schemas

| Name | Type | File | Responsibility |
| --- | --- | --- | --- |
| `material_execution_payload` | Function | `application/proposals/request_approval.py` | Select complete material intent |
| `ProposalApprovalPolicy` | Service | Same | Current facts and deterministic hash/policy |
| `RequestApproval`, `DecideApproval` | Use cases | Request/decision modules | Persist human boundary |
| `ApprovalRequest` | Domain entity | `domain/advertising/entities.py` | Actor/version/hash/status/expiry |
| `canonical_execution_payload`, `execution_payload_hash` | Functions | `domain/advertising/policies.py` | Canonical bytes/digest |
| `ApprovalRepository`, `ApprovalModel` | Adapter/model | Database approval modules | Scoped persistence |
| `ApprovalDecisionBody`, `ApprovalOut` | Schemas | `api/schemas/approvals.py` | Safe transport |
| `approval_boundary` | Graph node function | `ai/nodes/approval.py` | Marker only |

## 10. Database Changes

`approvals` has UUID approval primary key, seller UUID, draft foreign key, requesting actor UUID, captured proposal version, hash text, status, request/expiry times, deciding actor and decision time. Version must be positive. Unique `(seller_id, draft_id, proposal_version, payload_hash)` prevents duplicate exact requests.

The FK references draft ID. Seller scope is additionally enforced in application/repository queries; it is not a composite seller/draft FK here. Request and decision metadata omit credentials and raw provider responses. Approval and draft status updates are committed together, with savepoints containing duplicate insert conflicts and row locks serializing decisions.

## 11. API Changes

| Endpoint | Permission | Body | Success |
| --- | --- | --- | --- |
| `POST /api/v1/campaign-proposals/{draft_id}/approvals` | `ads.manage` | None | 201 new / 200 matching pending replay |
| `POST /api/v1/campaign-proposals/{draft_id}/approvals/{approval_id}/decision` | `ads.approve` | `{"decision":"APPROVE"}` or `REJECT` | 200 recorded/replayed decision |

Output contains approval/draft IDs, captured version/hash, status, request actor/time/expiry and nullable deciding actor/time. No public endpoint allows a caller to submit a replacement hash as approval authority. Common errors are 401/403, scoped 404, 409 stale/state/hash/expiry conflict, 422 policy/shape rejection and dependency failures.

## 12. Security Considerations

Permission, ownership and approval are separate. An `ads.manager` can request without approving; an `ads.approver` can decide without managing. An ads-admin role has explicitly mapped permissions, but the platform-admin flag alone does not bypass seller scope.

Actor ID comes from verified `Principal.user_id`, not the body. The response exposes a hash for integrity/provenance; possession of that hash does not grant action permission. The API currently uses bearer headers rather than cookie authentication, so a cookie-based CSRF token mechanism is not introduced by this phase.

The graph cannot decide on behalf of a human. Revalidation prevents changed stock/creative/account/payload from being approved merely because the original generation succeeded. Later immutable audit infrastructure is planned in P19; the actor-attributed approval record is already durable.

## 13. Error Handling

| Failure | Expected Behavior | Why |
| --- | --- | --- |
| Missing/foreign draft or approval | `RESOURCE_NOT_FOUND` | Scoped absence |
| Manual-only draft lacks AI proposal | `VALIDATION_FAILED` | Required executable structure is absent |
| Stock empty/inactive creative/budget invalid | Policy validation denial | Human decision cannot waive rules |
| Changed stored protected fields/hash/version | `STATE_CONFLICT` | Decision no longer identifies displayed intent |
| Expired pending approval | `STATE_CONFLICT` | Old authorization cannot become a new decision |
| Same decision on unchanged snapshot | Existing result | Safe double click |
| Opposite decision | `STATE_CONFLICT` | Terminal decision is not silently rewritten |

A validation/dependency failure rolls back the transaction; it must not leave an approval recorded while the corresponding draft update failed.

## 14. Testing Strategy

Hash tests prove key-order independence and changes to material fields alter the digest. Policy tests exercise empty stock, inactive/missing creative status, reference failures, seller ceiling and invalid direct input. Decision tests exercise expiry, altered content, repeated matching decisions and rejection-to-approval conflict.

Security tests attempt foreign draft/approval access and tampering. API tests verify requester/approver permissions, safe output and replay responses. Disposable PostgreSQL tests exercise exact request uniqueness and real persistence; these complement application doubles rather than replacing them.

## 15. Commands Used

```bash
uv run --locked pytest -q tests/unit/approvals tests/api/test_approvals.py tests/security/test_approval_tampering.py
uv run --locked pytest -q -m database tests/integration/approvals/test_approval_repository.py
uv run --locked ruff check .
uv run --locked mypy src tests
```

## 16. How to Test It Manually

Using a valid generated draft and composed current-fact readers from [the walkthrough](MANUAL_WALKTHROUGH.md):

```bash
curl -i -X POST -H "Authorization: Bearer $TOKEN" \
  "$BASE/api/v1/campaign-proposals/$DRAFT_ID/approvals"
```

Record the returned `approval_id` in `proposal_approval_id`. Review the actual generated proposal through the generation response; the normal draft GET projection does not expose all AI fields. Approve only what was reviewed:

```bash
curl -i -X POST -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"decision":"APPROVE"}' \
  "$BASE/api/v1/campaign-proposals/$DRAFT_ID/approvals/$proposal_approval_id/decision"
```

Repeat the decision and compare results. Inspect draft version/status and approval actor/hash through safe SQL. There should still be no publication execution. Test rejection on a separate proposal. Tampering and expiry simulations belong in authorized disposable fixtures; the API has no PATCH route for this purpose. Do not alter a real approved row merely to demonstrate invalidation.

## 17. Design Decisions

**Persisted business boundary rather than graph checkpoint:** approval survives process lifetime and remains explicit to APIs/DB. LangGraph interrupt/resume could be introduced with a durable checkpointer, but this implementation uses a simple marker plus database decisions.

**Exact full material hash:** more reliable than binding only product/budget. Copy and targeting changes affect the action too.

**Separate request and decision permissions:** supports actual approval roles. Combining them would reduce deliberate human control.

**Repeated decision revalidation:** protects against treating a stale request as currently valid just because it was approved earlier. A replay is a read of a consistent previous decision, not an invitation to override changed facts.

## 18. What I Should Learn From This Phase

- [ ] Explain the difference between a graph marker and durable authorization.
- [ ] Canonicalize equivalent mappings and compare their hashes.
- [ ] Trace `v`, `v+1`, `v+2`, `v+3` lifecycle versions.
- [ ] Explain permission versus ownership versus exact approval.
- [ ] Identify every policy fact that is reloaded.
- [ ] Explain why an approval expires and why expiry does not replace stock checks.

## 19. Interview Questions From This Phase

**Q: Does SHA-256 encrypt the proposal?** No; it identifies bytes for integrity comparison.

**Q: Why omit lifecycle status from material content?** State is checked separately; ordinary approval transitions should not change the approved action contents.

**Q: Can a graph checkpoint authorize spending?** No; a persisted human approval and permission checks are required.

**Q: Why reload facts at decision time?** Data can change after request creation.

**Q: Can the requester approve without `ads.approve`?** No; requesting permission does not imply deciding permission.

**Q: What proves double-click safety?** Exact request uniqueness plus locked decision/status/version/hash checks.

**Q: Does the implementation use native LangGraph interrupt/resume?** No; the persisted approval API is the equivalent boundary.

## 20. Common Mistakes

Hashing only budget misses creative/copy/targeting tampering. Reusing an approval after arbitrary row updates bypasses reviewed intent. Treating `approval_required=True` as `approved=True` hands authority to the graph. Omitting the outer commit can create inconsistent debugging observations; adding a repository commit breaks atomic draft/approval handling.

## 21. Debugging Guide

**Problem:** approval request rejected on manual draft. **Cause:** no valid structured AI proposal. **Diagnose:** inspect safe presence of AI fields. **Fix:** use a valid generated proposal through supported workflow.

**Problem:** decision returns 409. **Cause:** expiry, stale version, changed material hash or opposite terminal decision. **Diagnose:** compare captured version/status/expiry against the current draft. **Fix:** create a fresh valid proposal/request rather than forcing the old decision.

**Problem:** request returns 503. **Cause:** context loader/internal reader missing. **Diagnose:** inspect deployment composition. **Fix:** supply authoritative fact readers, not guessed stock.

## 22. Connection to Previous Phases

P10 supplies strict proposal data. P09 supplies durable versioned drafts. P06 supplies current product/inventory/creative facts. P05 supplies budget/stock/CTA/hash rules. P04 supplies requester/approver identity and permissions. P03 makes approval and status changes transactional.

## 23. Preparation for the Next Phase

P12 receives an exact approved payload, actor/version/expiry evidence and reusable policy validator. It must recheck those facts and persist a durable execution before calling Meta. The human decision alone is insufficient to dispatch.

## 24. Final Phase Summary

### In one sentence

P11 turns a proposal into an exact, actor-attributed, versioned human decision.

### Before this phase

Validated AI strategy existed without a durable approval record.

### After this phase

An authorized user can request, approve or reject one consistent snapshot without publishing it.

### Most important engineering lesson

Approval is a binding between a human, current authority and exact material intent, not a reusable Boolean flag.
