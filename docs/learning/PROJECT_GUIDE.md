# Understanding the Maroc Affiliate AI Marketing Assistant

Start here, then use [the chapter index](README.md) and [the real manual walkthrough](MANUAL_WALKTHROUGH.md). This guide explains the project implemented through P23 and the complete P00–P28 prompt roadmap. Future prompts are specifications to understand, not evidence that their features already exist.

## The product and the business problem

A seller has products, inventory, creative assets, orders, and a Meta advertising account. The assistant helps turn those facts into a campaign proposal, obtain human approval, publish safely, and observe performance. Its intended advantage is commerce context: advertising can look successful while cash-on-delivery orders are cancelled, refused, or returned.

The marketing service does not replace Maroc Affiliate's commerce modules. Catalog owns product facts. Inventory owns stock. Orders owns order outcomes. Content Hub owns creative metadata. Identity supplies authenticated users and seller membership. Meta owns the actual advertising objects and reported advertising metrics. The marketing service owns proposals, approvals, durable mutation attempts, and performance observations.

AI helps draft and explain. Deterministic code protects ownership, money, policy, approval, and execution. The current proposal graph has read-only capabilities; it cannot publish campaigns.

## How to read the prompt system

Each phase has implementation instructions, test instructions, and a validation gate. Implementation states the desired behavior. Testing challenges it with malformed input, tenant attacks, dependency failure, and concurrency. Validation asks whether the behavior and evidence satisfy the contract.

The library also includes whole-system security, load, resilience, AI evaluation, deployment, disaster-recovery, end-to-end, and production-readiness exercises. Passing a focused phase test is not equivalent to passing all those operational gates.

The learning chapters describe **actual repository behavior**, explain the relevant theory, and name gaps where a prompt's intended contract exceeds current implementation. P01–P03 and P15 retain their substantial existing explanations with current navigation; P00/P13 are added, and P04–P14 are expanded. Historical test counts describe their original checkpoints, not a new verification of live services.

## Sources of truth

| Question | Read |
|---|---|
| What does this service own? | [PROJECT_CONTEXT.md](../../PROJECT_CONTEXT.md) |
| Which numeric limits are approved? | [BUSINESS_CONSTANTS.md](../../BUSINESS_CONSTANTS.md) |
| Why these architecture choices? | [Architecture overview](../architecture/overview.md) and [ADRs](../adr/ADR-001-modular-monolith.md) |
| What does a business term mean? | [Domain glossary](../architecture/domain-glossary.md) |
| Which campaign states are legal? | [State-machine design](../architecture/campaign-state-machine.md), runtime enums, and [P05](P05-advertising-domain.md) |
| How are HTTP requests validated? | Route schemas and generated `/openapi.json` |
| How does a current operation behave? | Its application use case and relevant learning chapter |
| How do I run the project? | [Root README](../../README.md) and [manual walkthrough](MANUAL_WALKTHROUGH.md) |

The product owner approved the business constants as initial MVP assumptions. Delivery cost is configurable and must later reflect real operational data. Do not copy thresholds into domain logic or invent new production pool/worker values. A required but blank setting is unresolved configuration, not a request to guess.

Some prompt examples differ from approved constants, including recovery objectives in later backup material. The centralized owner-approved recovery objectives take precedence. Design documentation can also contain planned lifecycle vocabulary; runtime code currently uses `PUBLISHED` for successful creation, not the design label `SUCCEEDED`.

## The architecture in one view

```mermaid
flowchart TD
    Seller[Seller HTTP request] --> API[FastAPI authentication and schemas]
    API --> App[Application use cases]
    App --> Domain[Pure advertising policies and values]
    App --> DB[(PostgreSQL)]
    App --> Core[Read-only commerce adapters]
    App --> AI[Bounded LangGraph proposal workflow]
    AI --> LLM[Injected structured LLM provider]
    App --> Gateway[Typed Meta gateway]
    Gateway --> Resolver[Protected credential resolver]
    Gateway --> Meta[Trusted MCP or API adapter]
    Beat[Celery Beat performance schedule] --> Redis[(Redis broker and ephemeral coordination)]
    Redis --> Worker[Celery performance worker]
    Worker --> App
```

The application is a modular monolith. HTTP and worker processes share the same business/application modules. They do not share a live SQLAlchemy session or connection pool instance. Redis coordinates transient delivery and leases; PostgreSQL remains the durable authority.

### Directory responsibilities

| Directory | Owns | Must not own |
|---|---|---|
| `src/marketing_ai/domain/` | Values, entities, states, deterministic policies, gateway contracts | HTTP, SQLAlchemy, network calls, settings loading |
| `src/marketing_ai/application/` | Use-case sequence and narrow dependency protocols | Raw HTTP requests, secret storage, arbitrary provider tools |
| `src/marketing_ai/api/` | Schemas, authentication dependencies, routes, commit boundaries | Independent financial policy or tenant IDs from callers |
| `src/marketing_ai/infrastructure/` | SQL repositories, HTTP adapters, crypto/vault and Redis implementations | Final approval decisions made by external responses |
| `src/marketing_ai/workers/` | Task registration, safe ID messages, retries and scheduling | A second authoritative workflow state store |
| `src/marketing_ai/core/` | Typed configuration, safe errors, logging, security utilities | Import-time connections or business execution |
| `migrations/` | Explicit schema evolution | Automatic startup changes to existing data |
| `tests/` | Evidence from pure, API, contract, database, resilience and container checks | Proof of live provider integration by mocks alone |

## Vocabulary you need before reading code

| Term | Meaning here |
|---|---|
| Seller / tenant | The business scope attached to a verified identity |
| Principal | Immutable verified user, seller, roles and permissions |
| Bounded context | A module with its own vocabulary and ownership |
| Value object | Validated immutable value such as money or a payload hash |
| Entity | A fact with identity, such as a draft or connection |
| Aggregate | Related business state changed through controlled rules |
| Policy | Deterministic allow/deny decision with stable reasons |
| Port / protocol | Behavior the application needs, independent of implementation |
| Adapter | SQL, HTTP, vault, or provider implementation of a boundary |
| DTO / schema | Selected typed transport fields, not a database object |
| Unit of work / transaction | Local changes committed or rolled back together |
| Optimistic version | Evidence that the payload/lifecycle has not changed unexpectedly |
| Row lock | Serialization of cooperating database transactions |
| Idempotency key | Identity of a logical request/remote operation across retries |
| Reconciliation | Observe an external outcome and repair local knowledge |
| Snapshot | Timestamped observed metrics with provenance |
| Correlation ID | Trace context; never identity or authorization |
| RTO / RPO | Recovery time target / allowable data-loss window |

## Walk through one campaign from start to observation

### 1. Authenticate and establish seller scope — P04

The entry dependency verifies a signed identity. It produces a `Principal` and `SellerContext`. A route checks an explicit permission such as `ads.manage`. Every owned resource lookup includes that seller ID. A foreign UUID and a missing UUID are equally absent under the scope.

A platform-admin flag alone supplies neither a route permission nor permission to cross seller boundaries. Correlation headers and `X-Seller-ID` from an untrusted user cannot choose ownership.

### 2. Gather commerce facts — P06

Application reader protocols fetch Catalog, Inventory, Orders and Content Hub metadata concurrently. The adapters use protected service identity and seller scope, validate narrow schemas, and reject incorrect ownership or malformed data. Missing stock or outcome information is not replaced with a convenient zero or invented good rate.

These service facts support policy. They do not give AI permission to execute a financial operation.

### 3. Connect Meta — P07/P08

The lifecycle records pending/connected/revoked connection state and an opaque credential reference. Raw OAuth credentials belong in a protected vault. A gateway resolver retrieves credentials at the transport boundary. Postgres is not a plaintext token store.

Signed OAuth state binds seller, session and connection metadata, but the current HTTP surface has no complete callback/code-exchange integration. The server-side completion method needs trusted surrounding integration to check session binding and actual granted scopes. The chapter explains these limits explicitly.

### 4. Create a proposal — P09/P10

P09 can save a manual draft after reference and budget validation. P10 creates a **new** AI draft through a bounded graph: load owned context, propose structured strategy, validate protected values/copy, and mark approval required. The model sees minimal untrusted context separately from authoritative constraints.

The AI route requires a provider and context loader injected into application state. A healthy default Docker app does not compose them. There is no current endpoint to turn an already-created manual draft into an AI draft; the approval policy requires structured AI proposal content.

### 5. Request and decide approval — P11

The policy builds the material execution payload and hashes canonical JSON. A pending approval records the seller, draft, proposal version, hash, requester, and expiry. An approver decides through a separate permission. Protected fields, changed payload, wrong seller, stale version, or expiry invalidate authorization to publish.

The hash identifies the approved bytes; it is not encryption. Lifecycle version increments are checked separately. The graph's approval marker is not a deployed LangGraph durable checkpoint/interrupt-resume system: HTTP use cases and PostgreSQL own the current durable approval workflow.

### 6. Publish paused — P12

The route prepares a durable execution/key, commits it, claims execution, commits again, then performs one fixed external paused publication. It rechecks approved content, budget, stock, account, approval expiry, and connection before dispatch. A complete response must include all required external IDs.

Local `PUBLISHED` means creation succeeded. External `PAUSED` means delivery remains disabled. `RECONCILIATION_REQUIRED` means the remote creation outcome cannot be established. A provider timeout is not proof of failure. The worker publication helper exists but is not currently a registered Celery publication task.

### 7. Recover if needed — P13

Recovery reads the original key remotely before considering another creation. Complete paused results repair local knowledge; partial results preserve identifiers. A trustworthy no-match result permits a retry only after current approval/policy checks. Current callable helpers are not automatically registered in Beat.

### 8. Inspect and control — P14

The campaign view combines the local draft, latest execution, and last known provider state. Pause/resume acts on an existing external campaign. An uncertain status change sets a separate failure marker and UI warning while preserving publication identity. It must not enter creation recovery.

P20 enforces common verified seller/principal Redis admission and replaces the
default action no-op with proof of that admission. Resume still lacks a fresh
inventory/publication-policy check. P19 supplies SQL audit evidence and mandatory
emergency write admission; HTTP quota admission does not close the remaining
resume-policy gap.

### 9. Synchronize observations — P15

Beat dispatches bounded IDs. A Celery worker acquires Redis coordination, consumes the distributed account read budget, reloads seller-owned published/connected records from PostgreSQL, reads Meta once per attempt, and persists an idempotent observation snapshot.

Tasks use JSON IDs and tracing metadata rather than credentials, raw prompts, sessions, or results as authority. The broker has no durable application result backend. Redis loss degrades background capability; PostgreSQL failures remain mandatory readiness failures. Each task uses its own database resources.

### 10. Explain delivered profitability — P16

The worker collects strictly attributed Orders cohorts after committing Meta observations. Analytics selects the latest evidence per reporting/cohort day, calculates exact integer-centime amounts and rational ratios, and exposes seller-scoped list/detail/daily APIs. Captured delivery-cost assumptions and source/configuration versions explain each result. Missing attribution, COGS, date coverage or compatible UTC provider periods remain unavailable; delivery-cost contribution remains estimated. See [P16](P16-commerce-profitability-analytics.md) and [the Orders service extension contract](../architecture/p16-orders-analytics-contract.md).

### 11. Diagnose with grounded evidence — P17

A manager can request a bounded analysis of a published campaign. Deterministic code first checks campaign age, complete P16 measurements and business thresholds. The graph has no tools; its structured output must repeat exact machine evidence and pass action/budget checks. PostgreSQL records idempotency, usage, source snapshot, prompt/model versions and result. Results are advisory and `executable: false`. The production app still needs a trusted provider implementation. See [the P17 learning chapter](P17-campaign-diagnosis-recommendations.md).

### 12. Converse through constrained capabilities — P18

An explicit intent routes a verified seller to one of four existing use cases. PostgreSQL admits an idempotent message under configured rate/cost limits before execution. The SSE observer waits with a shield; disconnect/reconnect reads the durable receipt without duplicate dispatch. Stored text is bounded and expires, old history has no system authority, and a proposal remains unpublished. Celery maintenance removes expired data. See [the P18 learning chapter](P18-assistant-threads-sse.md).

## What is stored, and why

P19 adds an immutable ledger and an authoritative shared/exclusive SQL barrier around Meta writes. Platform control requires both verified platform-admin status and explicit `ads.admin`; sellers use an owned, deduplicated notification feed. See [the P19 chapter](P19-audit-admin-notifications.md) for durable admission versus outcome semantics and manual commands.

| Table | Durable meaning |
|---|---|
| `alembic_version` | Applied migration revision |
| `meta_connections` | Seller connection state, metadata, protected reference |
| `meta_ad_account_links` | Account ownership/currency/active link |
| `campaign_drafts` | Proposal, lifecycle/version, structured AI provenance |
| `approvals` | Human decision bound to exact proposal version/hash |
| `campaign_executions` | Publication attempt, original key, outcome and external IDs |
| `idempotency_records` | Seller/key binding to an execution and expiry |
| `campaign_performance_snapshots` | Timestamped owned provider observations with optional purchase value/count/timezone |
| `campaign_commerce_snapshots` | Attributed Orders cohort revisions and captured financial assumptions |
| `campaign_recommendations` | Seller-scoped AI run, evidence, usage and non-executable advice |
| `assistant_threads`, `assistant_operations`, `assistant_messages` | Expiring seller-owned threads, replay receipts and bounded display history |
| `audit_events` | Retained safe state/dispatch evidence; normal mutation is forbidden |
| `write_controls` | One global SQL authority for new Meta writes |
| `seller_notifications` | Durable owned messages and idempotent read acknowledgements |

Inspect explicit models/migrations for constraints. Some older foreign keys reference only the resource ID with scope enforced in application queries. P15's performance relationship and P16's commerce relationship use composite seller/campaign keys. Do not describe all tenant relationships as database-enforced composite constraints.

## Understanding states without mixing them

| Layer | Example states | Question answered |
|---|---|---|
| Draft lifecycle | `DRAFT`, `PENDING_APPROVAL`, `APPROVED`, `EXECUTING`, `PUBLISHED` | Where is this proposal in the process? |
| Approval | Pending, approved, rejected, consumed | Is this exact payload authorized now? |
| Publication execution | Pending, executing, published, failed, reconciliation required | What happened to this creation attempt? |
| Provider | `PAUSED`, `ACTIVE` | What was the external delivery state? |
| Public campaign view | `READY_TO_PUBLISH`, `PUBLISHING`, `PAUSED`, uncertainty warning | What should the seller understand from stored facts? |

These state vocabularies have different responsibilities. Do not set one field to imitate another. The actual transition table and use cases define legal changes. A paused published campaign is successful creation with disabled delivery, not failed publication.

## Money and profitability

Internal money uses integer centimes, and external decimal input must convert exactly. Binary floats can distort equality and boundaries. `Decimal` alone is also insufficient if permissive rounding accepts fractions of a centime; the money value object rejects them.

Business thresholds live in [BUSINESS_CONSTANTS.md](../../BUSINESS_CONSTANTS.md), are loaded by typed `Settings`, and are passed into domain policy configuration. Examples should derive boundaries from these values. Being configurable does not authorize disabling required approval.

P16 implements this binding model over compatible, fully covered attributed cohorts:

```text
net_revenue    = delivered_order_value - returned_order_value
true_cost      = ad_spend + delivered_orders * configured_delivery_cost + cogs
delivered_roas = net_revenue / ad_spend
contribution   = net_revenue - true_cost
```

Returned-order accounting needs consistent provenance and no duplicate subtraction. Missing delivery/COGS data is unknown profitability, not zero cost. Zero ad spend cannot produce an ordinary finite ROAS. See [the profitability contract](../architecture/profitability.md) for cohorts and edge cases.

P15 observations are daily cumulative provider metrics collected at cadence buckets. Summing all successive buckets double-counts the same day's spend. Keep provider reporting dates, observation time, source, and later configuration version distinct. P16 selects one latest observation per reporting day and checks its timezone before combining it with UTC Orders cohorts. A successful Meta sync alone is not evidence of delivered profitability.

## Configuration and runtime composition

`Settings` loads `.env` plus environment, validates types, and hides secrets from representations/errors. Real process environment takes precedence over the file. Package import deliberately avoids settings loading and network access; construction/lifespan owns these effects.

The local development Compose overlay supplies a password-free, loopback-only demonstration stack with synthetic identity and approved MVP business values. Production uses separately approved secrets, pool sizing, TLS/ACLs, quotas, and operational configuration. Starting Uvicorn on the host requires valid host `.env` settings even if containers have their own configuration.

Current `main.py` composes the database and optional Redis capability. It does not automatically install a real token vault, Meta gateway, LLM provider, or AI context loader. Missing business dependencies fail with safe errors; they are not silently replaced with test doubles. Worker real reads additionally require the trusted credential resolver factory and MCP origin.

## Implemented behavior and remaining gaps

| Topic | Current repository | What still requires work or verification |
|---|---|---|
| OAuth | State signing, server-side completion, references, disconnect | HTTP callback/code exchange, independent session verification, granted-scope integration, real vault |
| Gateway | Typed fixed operations and tested repository MCP contract | Deployment composition and live provider/tool guarantees |
| AI | Bounded structured proposal graph and persisted metadata | Real provider composition; broader multilingual/content evaluation |
| AI daily cost | Checks persisted successful proposals | Atomic concurrent budget reservation and accounting for failed/retried calls |
| Approval | Durable hash/version/expiry checks in HTTP use cases | Native durable graph interrupt/checkpointer if that prompt behavior is required |
| Publication/recovery | Durable helpers and lookup-first recovery | Automatic task/scheduler registration and provider key/lookup consistency verification |
| Stock policy | Full proposal eligibility; publish checks positive stock | Consistent intended advertising threshold on publish/resume |
| Campaign controls | Fixed actions and uncertainty projection | Fresh resume policy, status-specific recovery, durable action ledger if required |
| Rejected draft visibility | No explicit rejected business-status member | Correct projection so a rejected draft cannot fall through to a published label |
| Rate/audit | SQL audit, durable admission, emergency write barrier and controlled logs | Enforced production action rate limits, runtime privilege split and archive/capacity policy |
| Performance | Redis/Celery reads, commerce snapshots and deterministic analytics | Live Orders attribution/service acceptance, compatible Meta timezone and later AI diagnosis |
| Operations | Local Docker, migrations, safe tracing/error export, protected metrics and alert templates | Approved operating/alert values, live collector/error provider, alert routing, production pipeline, restore drills and launch review |

These distinctions help you explain the project accurately in an internship report or interview. Documentation does not fix these runtime gaps, and this regeneration does not implement future phases.

## Complete prompt roadmap

| Phase | What to learn or build | Status in this learning set |
|---|---|---|
| P00 | Requirements, ownership, glossary, ADRs and approved limits | Dedicated chapter |
| P01 | Repository, Python tooling, packaging and Docker foundation | Dedicated chapter |
| P02 | Typed config, safe logging/errors, IDs and health | Dedicated chapter |
| P03 | Async PostgreSQL sessions and Alembic | Dedicated chapter |
| P04 | Platform identity, roles, permissions and seller ownership | Dedicated chapter |
| P05 | Money, domain state and deterministic policy | Dedicated chapter |
| P06 | Commerce read adapters and trusted context | Dedicated chapter |
| P07 | Meta connection lifecycle and credential protection | Detailed chapter; integration gaps stated |
| P08 | Fixed Meta gateway and read capabilities | Detailed chapter; live contract unverified |
| P09 | Manual draft storage and REST | Detailed chapter |
| P10 | Structured LangGraph proposal generation | Detailed chapter |
| P11 | Exact-payload approval | Detailed chapter; graph checkpoint gap stated |
| P12 | Idempotent paused publication | Detailed chapter |
| P13 | Lookup-first recovery and retry classification | Detailed chapter; scheduler gap stated |
| P14 | Safe campaign views and controls | Detailed chapter; action limits stated |
| P15 | Redis/Celery sync and provider observations | Dedicated chapter |
| P16 | Commerce-aware profitability and performance analytics | [Dedicated chapter](P16-commerce-profitability-analytics.md); live service prerequisites explicit |
| P17 | Evidence-based AI diagnosis and recommendations | [Dedicated chapter](P17-campaign-diagnosis-recommendations.md); live provider is a deployment prerequisite |
| P18 | Seller assistant threads and SSE | [Dedicated chapter](P18-assistant-threads-sse.md); verified local streaming/replay, live proposal dependencies still required |
| P19 | Immutable audit, admin kill switch and notifications | [Dedicated chapter](P19-audit-admin-notifications.md); SQL authority and local acceptance verified |
| P20 | Enforced hardening, rate limits, headers, CORS/CSRF and SSRF | [Dedicated chapter](P20-security-hardening.md); local gates verified, explicit deployment configuration required |
| P21 | OpenTelemetry, metrics, Sentry and alerts | [Dedicated chapter](P21-observability.md); optional export and policy require explicit deployment settings |
| P22 | Production CI/deployment, migrations, smoke and rollback | [Dedicated chapter](P22-production-delivery.md); delivery code implemented, security and hosted acceptance remain blocked |
| P23 | Backup/restore automation and measured recovery | [Dedicated chapter](P23-backup-restore-recovery.md); isolated restore implemented, production PITR/DR01 and prerequisite acceptance remain required |
| P24 | Final developer documentation and handoff gate | Planned; this learning rewrite does not complete that production gate |
| P25 | Server-side conversion events for fulfilled commerce | Optional extension |
| P26 | Recommendation-first automation rules | Optional extension |
| P27 | Temporal for justified durable long workflows | Optional extension; not an MVP dependency |
| P28 | Additional ad providers with preserved safety boundaries | Optional extension |

The later prompts depend on earlier verified behavior. Do not start by adding Temporal or a vector database: the ADRs specify why the MVP uses PostgreSQL, LangGraph, and Celery first.

Read [the remaining prompts and global gates companion](PROMPT_ROADMAP.md) for each later phase's intended flow, prerequisites, engineering concepts and verification evidence.

## What counts as convincing evidence

| Evidence | Establishes | Does not establish |
|---|---|---|
| Pure policy/unit tests | Deterministic decisions under controlled inputs | Live identity, Meta or commerce connectivity |
| API tests with ASGI transport | Validation/auth/HTTP contract | An actual listening Docker process |
| Adapter contract tests | Mapping and failure behavior against expected schemas | Provider account permission or official tool availability |
| Real PostgreSQL integration | Constraints, transactions, races and locks | Remote exactly-once behavior |
| Redis/Celery container tests | Real broker/worker coordination | Real provider performance data |
| Live local health/read exercise | Running stack, migration, authentication and SQL reads | Complete approval/publication/sync workflow |
| Controlled staging campaign exercise | Actual integrated behavior with evidence at both systems | Production readiness under all failure/load conditions |
| Restore/load/security/AI evaluations | Measured properties under their scenarios | Permanent guarantees after future changes |

For a live workflow, retain safe IDs, correlation IDs, statuses, approval hash/version, observed provider objects and snapshots. Never retain plaintext credentials or raw sensitive provider responses as evidence.

## A learning route through the code

Read one route in `api/v1/campaign_proposals.py`, identify its schema and permission dependency, follow its application service, then its policy and repository/gateway calls. Repeat for publication and reconciliation. This teaches boundaries through one concrete flow.

Read `main.py` and compare composed dependencies with route requirements. Read the migration chain and map each table to its ownership. Finally, read `workers/celery_app.py` and `workers/campaign_sync.py` to distinguish registered tasks from helper modules.

You understand the project when you can explain where a seller ID comes from, which payload was approved, when each transaction commits, what a timeout means, why creation starts paused, and which evidence is necessary to claim a live scenario succeeded.
