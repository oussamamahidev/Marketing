# Request lifecycles and implemented state

## Document responsibility

This guide follows actual HTTP/worker/AI/SQL control flow and records where it differs
from the P00 design contract. It does not authorize a write or assert that all safety
requirements are met. It depends on [context](../../PROJECT_CONTEXT.md),
[constants](../../BUSINESS_CONSTANTS.md), [overview](overview.md),
[API conventions](../api/conventions.md) and linked use cases. Engineers, intern/mentor
reviewers and incident responders use it. [P24 checks](../../tests/test_p24_documentation.py)
compare enums/routes; existing API, domain, DB and resilience tests verify behavior.

## Common HTTP and worker boundary

HTTP enters security/body/Origin/request-ID middleware, verified identity and Redis
admission, typed parsing/dependencies, seller-scoped use case, repository/gateway and
safe response translation. Some adapters are composed in route dependencies; do not
claim routes never import SQLAlchemy/infrastructure. Request validation/dependency
ordering can cause unavailable integration errors before a referenced resource is
looked up. The application invariant is still server-derived seller ownership.

Celery entrypoints receive JSON IDs and derive/check seller context from persisted
campaign records. Queue delivery is not authority; worker limits/leases/provider
quota are explicit settings. PostgreSQL stores observations and operation results;
Celery has no result backend. A retry must consume provider read quota again. Request
and task tracing observe behavior, but metrics/logs must not change authorization.

## Proposal flow

```mermaid
flowchart TD
    H[Authorized manage request and typed references] --> R[Validate product creative and account access]
    R --> M{Manual or generated}
    M -->|manual| D[Persist DRAFT selection]
    M -->|AI| C[Load authorized commerce context and eligibility]
    C --> L[Bounded structured LLM suggestion]
    L --> V[Strict output and fixed-constraint validation]
    V --> A[Mark approval required]
    A --> D
    D --> Q[Request stored exact-payload approval]
    Q --> U[Explicit human APPROVE or REJECT]
    U --> P[Separate guarded publication]
```

Manual creation saves selection/goal/budget/instructions. It does not create complete
AI headline/copy/targeting or automatically become publishable. AI generation checks
references and admission, runs the graph, then saves structured output/version/usage.
`approval_required` is a graph marker, not a human grant. The graph terminates; no
persisted graph checkpoint resumes publication. The
[creation use case](../../src/marketing_ai/application/proposals/generate_ai_proposal.py)
and [graph](../../src/marketing_ai/ai/graphs/campaign_creation.py) show this separation.

## Current lifecycle vocabularies

The runtime enum values below are distinct from the historical P00 planned table
in the overview. API read models also derive business/provider status; never equate
those with a proposal or execution state.

| CampaignState | Meaning |
|---|---|
| `DRAFT` | initial proposal |
| `VALIDATED` | domain validation passed |
| `PENDING_APPROVAL` | awaiting human decision |
| `APPROVED` | matching granted decision |
| `REJECTED` | human rejection |
| `EXECUTING` | publication in progress |
| `PUBLISHED` | complete paused provider objects recorded |
| `FAILED` | known local/remote failure |
| `RECONCILIATION_REQUIRED` | unresolved external effect |

| ApprovalStatus | Meaning |
|---|---|
| `PENDING` | requested, not decided |
| `APPROVED` | explicit grant with decision metadata |
| `REJECTED` | explicit denial with decision metadata |
| `CONSUMED` | used approval evidence, not a second grant |

| ExecutionStatus | Meaning |
|---|---|
| `PENDING` | prepared durable operation |
| `EXECUTING` | claimed for dispatch |
| `PUBLISHED` | intended paused publication observed |
| `FAILED` | known failure |
| `RECONCILIATION_REQUIRED` | ambiguous/partial outcome |

[Domain transition service](../../src/marketing_ai/domain/advertising/services.py)
guards enum transitions; SQL proposal use cases additionally update status/version
by expected version. Not every standalone domain state corresponds to a separate
HTTP step. Expiry is checked against timestamps, not an `EXPIRED` runtime enum.
There is no public cancel/reopen transition or proposal editor route. Approval
version offsets in current request/decision/publication code are implementation
contracts; a client cannot simply equate current draft.version with approved
proposal_version. See [P11](../learning/P11-exact-payload-approvals.md) for those offsets.

## Approval and paused publication sequence

```mermaid
sequenceDiagram
    participant H as Authorized human
    participant API as FastAPI and use cases
    participant DB as PostgreSQL
    participant C as Commerce and account readers
    participant M as MetaAdsGateway
    H->>API: Request approval for stored draft
    API->>C: Validate current authorized context
    API->>DB: Persist hash/revision/expiry and PENDING approval
    H->>API: Explicit APPROVE decision
    API->>DB: Guard decision and commit APPROVED
    H->>API: Publish with retained Idempotency-Key
    API->>C: Revalidate payload and references
    API->>DB: Prepare or replay execution; commit
    API->>DB: Lock/claim PENDING to EXECUTING; commit
    API->>C: Revalidate before dispatch
    API->>DB: Check persisted administrative write barrier
    API->>M: Create PAUSED objects with same operation identity
    alt Complete known result
        M-->>API: Remote object IDs and PAUSED status
        API->>DB: Persist PUBLISHED and consume approval; commit
    else Timeout or partial result
        M-->>API: Ambiguity or partial remote IDs
        API->>DB: Persist RECONCILIATION_REQUIRED; commit
    end
    API-->>H: Execution receipt and transport status
```

This is the implemented intended sequence, not a claim the final commit always
succeeds. The [publication use case](../../src/marketing_ai/application/campaigns/publish.py)
does not create spending ACTIVE campaigns. Each phase commits separately; provider
calls cannot be part of SQL atomicity. An exception after provider success/final
commit failure leaves a sent operation to reconcile. D01 demonstrates approval
consumption loses decision fields and can fail after remote object creation.
Current immediate eligibility does not prove all required stock/budget guards;
D04 and the [readiness ledger](production-readiness.md) remain blocking.

The release requirement includes exact payload review, current permissions,
account/currency/product/creative/stock/budget/approval checks, serialized financial
claims, audit, durable idempotency and reconcilable progress. Neither this diagram
nor the existence of a `require_writes` call certifies all those checks. Do not
advertise a durable outbox or seller reservation table absent from the schema.

## Reconciliation and status actions

[ReconcilePublication](../../src/marketing_ai/application/campaigns/reconcile.py)
and [worker helpers](../../src/marketing_ai/workers/reconciliation.py) scan/lock
stale or ambiguous durable operations, perform scoped remote lookup and classify
known completion, safe pre-write/read retry, permanent failure or unresolved partial
success. Use bounded backoff only for proven safe outcomes. Lookup proves remote
application; a timeout does not prove absence. Keep known remote IDs and approval/
execution evidence; no blind duplicate create or unapproved compensation.

Celery currently registers performance sync and assistant retention only. The
reconciliation interval constant and worker helper are not an actual registered
periodic recovery job. A production scheduler/composition and executed acceptance
are still needed. The publication worker helper is also not a registered generic
publish task in the current Celery app; HTTP publication currently runs the phases.

Pause/resume operate on a published tenant draft/latest execution with account
credential and write barrier, call a typed gateway and persist observed external
status. Observed desired state returns a replay. Unknown action effects retain
last-known status plus failure/upstream warning and return 202; they do not always
change ExecutionStatus to RECONCILIATION_REQUIRED. This differs from publication
ambiguity. There is no separate action receipt/approval/stock revalidation path;
that gap remains a launch blocker. See [action core](../../src/marketing_ai/application/campaigns/pause.py)
and [tool permissions](../ai/tool-permissions.md).

## Analytics and diagnosis flow

```mermaid
flowchart LR
    B[Celery Beat] --> W[Bounded worker dispatch]
    W --> MR[Meta authorized performance read]
    W --> OR[Orders attributed cohort read]
    MR --> PS[(Performance observations)]
    OR --> CS[(Commerce observations and captured policy)]
    PS --> AR[Tenant analytics repository]
    CS --> AR
    AR --> F[Exact profitability and metric availability]
    F --> UI[Analytics API with provenance and caveats]
    F --> DG[Authorized bounded diagnosis graph]
    DG --> RR[(Advisory run and evidence receipt)]
    RR --> UI
```

Choose latest relevant cumulative Meta observations and commerce cohort corrections;
never sum hourly reports of the same daily spend. Orders delivered/returned values,
COGS, captured delivery assumption and spend define true contribution/ROAS. Meta
purchase conversions remain informational. Zero spend makes ROAS undefined; missing
sources do not imply zero revenue. Require named maturity/sample/confidence limits.
Diagnosis references authorized evidence and permitted causes/recommendations, then
persists advice; it cannot mutate ads. Catalog/Inventory/Orders/Content Hub are
external owners, not new microservices created by this repository.

## Assistant, audit and notifications

Thread creation/history/operations use tenant SQL. Message admission fixes a typed
intent/command/digest and durable operation before SSE starts. Exactly one allowed
application action runs; transport frames report status/result/error/done. Lost
transport is not cancellation of durable work; use the operation poll/same-key replay.
Thread expiry/retention is enforced in SQL. A thread ID used as campaign ID yields
scoped not-found; correct streaming of that error is not a successful explanation.

Sensitive SQL changes append allowlisted audit state inside the same transaction.
Notification creation is deduplicated by seller/key; reading/acknowledging a
notification is not consent to its suggested ad action. Global admin control is
optimistically versioned/audited and requires platform authority. A configuration
write switch and SQL administrative control have distinct roles; both matter.

## Failure/edge-case map

| Edge case | Correct client/operator interpretation |
|---|---|
| Missing or foreign resource | safe scoped 404; no data disclosure or fake fixture |
| Invalid IDs/body/range | controlled 422; do not concatenate missing shell variables into JSON |
| Stale proposal/control/version | 409; refresh/review, never force SQL versions |
| Duplicate request | inspect persisted same-key receipt; a new key creates a new intent |
| Timeout after dispatch | unknown outcome; scoped reconciliation before retry |
| Dependency missing/connection failure | canonical unavailable; no Redis replacement for SQL authority |
| Malformed upstream response | reject as invalid; preserve possible write ambiguity |
| Expired identity/credential/approval | deny new work, use authorized renewal/new review |
| Concurrent change | expected-version/SQL guards; real financial races need acceptance |
| Partial remote creation or final commit failure | retain known IDs and investigate; no fictional rollback |
| SSE disconnect/cancellation | poll durable operation; frontend stop does not undo backend work |

For containment use the [incident index](../runbooks/incident-index.md). For tests,
current evidence and intern handoff use [production readiness](production-readiness.md).
