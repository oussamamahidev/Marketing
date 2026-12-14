# Maroc Affiliate — understand, explain and defend the project

Standalone English edition — 20 October 2026. Equivalent edition: [Français](PROJECT_DEFENSE_MASTER_FR.md).

This handbook combines business context, mechanisms, trade-offs, worked examples, incidents and interview questions. It covers relevant question families; no document can guarantee every possible interview question. First-person answers are templates to adapt to your own demonstrable contributions.

### Contents

- [1. How to use this handbook and interpret evidence](#1-how-to-use-this-handbook-and-interpret-evidence)
- [2. Presenting the project to different audiences](#2-presenting-the-project-to-different-audiences)
- [3. Business context: what is actually being optimized](#3-business-context-what-is-actually-being-optimized)
- [4. Phase coverage and current limitations](#4-phase-coverage-and-current-limitations)
- [5. Stack: role, alternative and trade-off](#5-stack-role-alternative-and-trade-off)
- [6. Architecture: code dependencies and process topology](#6-architecture-code-dependencies-and-process-topology)
- [7. Startup and configuration](#7-startup-and-configuration)
- [8. A full request and its trust boundaries](#8-a-full-request-and-its-trust-boundaries)
- [9. Identity, RBAC, ownership and context](#9-identity-rbac-ownership-and-context)
- [10. SQL data: why separate records?](#10-sql-data-why-separate-records)
- [11. Worked journey: selection to generation](#11-worked-journey-selection-to-generation)
- [12. LangGraph in depth](#12-langgraph-in-depth)
- [13. LLM provider, quality and prompt security](#13-llm-provider-quality-and-prompt-security)
- [14. MCP: protocol, actual bridge and missing integration](#14-mcp-protocol-actual-bridge-and-missing-integration)
- [15. OAuth and credential management](#15-oauth-and-credential-management)
- [16. Exact approval and publication](#16-exact-approval-and-publication)
- [17. Idempotency, reconciliation and concurrency](#17-idempotency-reconciliation-and-concurrency)
- [18. AI cost: the defect and proposed correction](#18-ai-cost-the-defect-and-proposed-correction)
- [19. Celery, Redis, leases and backpressure](#19-celery-redis-leases-and-backpressure)
- [20. Analytics: cohorts, time and exact arithmetic](#20-analytics-cohorts-time-and-exact-arithmetic)
- [21. Diagnosis and causal limits](#21-diagnosis-and-causal-limits)
- [22. Assistant, POST SSE and client recovery](#22-assistant-post-sse-and-client-recovery)
- [23. Frontend: state, identity and honest presentation](#23-frontend-state-identity-and-honest-presentation)
- [24. Audit, notifications and global control](#24-audit-notifications-and-global-control)
- [25. Threats and defenses](#25-threats-and-defenses)
- [26. Performance, system design and sizing](#26-performance-system-design-and-sizing)
- [27. Observability and incidents](#27-observability-and-incidents)
- [28. Docker, delivery, migrations and disaster recovery](#28-docker-delivery-migrations-and-disaster-recovery)
- [29. Testing and dated evidence](#29-testing-and-dated-evidence)
- [30. Concrete incidents to explain](#30-concrete-incidents-to-explain)
- [31. Demonstration and personal contribution](#31-demonstration-and-personal-contribution)
- [32. Interview question bank](#32-interview-question-bank)
- [33. Defense exercises and self-assessment](#33-defense-exercises-and-self-assessment)
- [34. Reading and resources](#34-reading-and-resources)
- [35. Corpus index and traceability](#35-corpus-index-and-traceability)

## 1. How to use this handbook and interpret evidence

First pass: sections 2–8 and 11–17. Second pass: data, calculations, security, frontend and operations. Third pass: answer the questions and exercises without looking. Understanding a topic means explaining its need, mechanism, failure mode and evidence.

The initial corpus contains 105 Markdown files under `docs/`, approximately 504,000 words, including a historical 3,247-entry traceability matrix responsible for much of the volume. Corpus analysis, topics and conflicting claims were checked against important source paths. The appendix inventories all those documents. This handbook is an organized technical synthesis, not a line-by-line reproduction of the corpus. Concept artwork, JSON records and logs support evidence; they do not automatically establish implementation claims.

Use approved context/constants for intended policy, current code/schemas for behavior, executed tests for evidence, and dated reports for history. Older chapters may describe planned behavior or missing commands. Claims about deployment, approval and reconciliation must respect the current limitations below.

Evidence vocabulary: **REAL LOCAL** means actual local HTTP/processes/SQL/Redis; **SIMULATED** means a test identity or provider; **IMPLEMENTED** means code exists without necessarily having an operational integration; **REQUIRED** means a target invariant; **BLOCKED** means missing prerequisites or unaccepted guarantees. A journey can combine several categories.

## 2. Presenting the project to different audiences

### Thirty-second presentation

> Maroc Affiliate AI Marketing Assistant helps sellers prepare Meta campaign proposals using authorized products, creatives and commerce data. AI suggests structured content; the server checks business rules and separates the proposal from human authority. Reporting combines advertising spend with delivered orders, cancellations and returns, which matters in cash-on-delivery commerce.

### Two-minute presentation

> The problem has two parts: preparing a campaign from scattered information, and avoiding the assumption that an advertising conversion is a delivered sale. The application structures preparation and makes checks explicit: stock, margin, authorized account, budget and approval.
>
> The FastAPI backend is a modular monolith. Domain code defines rules, application use cases coordinate actions, and adapters isolate SQL, commerce services, the model and Meta. PostgreSQL retains durable decisions and outcomes. Redis/Celery handle coordination and scheduled work. LangGraph organizes generation and diagnosis as bounded workflows. React/TypeScript exposes the journeys and recovers assistant operations over POST SSE.
>
> The main engineering challenge is an uncertain external effect: if Meta applies a creation but its response disappears, rolling back SQL cannot undo it. The application therefore distinguishes known and unknown outcomes using stable operation identity, persistence and reconciliation. Local infrastructure and isolated scenarios have evidence. Complete real integrations, some financial controls and security gates remain prerequisites for production.

### Defense structure

Present problem/users, journeys, architecture, a generation and financial boundary, a profitability example, testing and an incident, then limitations and next priorities. Save library details for follow-up questions. Do not invent measured revenue, time-saving or model-quality improvements.

## 3. Business context: what is actually being optimized

The platform retains ownership of products, inventory, orders and media. The advertising assistant is a subsystem, not a replacement commerce platform. Managers prepare, approvers decide, and platform administrators have distinct global authority.

In cash-on-delivery, placing an order is not equivalent to collecting revenue. Confirmation, shipment, delivery, refusal, cancellation and returns matter. Lifecycle counters are not necessarily mutually exclusive: an order delivered and subsequently returned may appear in both categories.

The goal is more coherent preparation and explainable reporting. Commercial outcomes still require real-user measurement. MVP currency is MAD only, with no automatic exchange conversion. Recommendations remain advisory; a low-stock pause suggestion is not a new write authorization.

## 4. Phase coverage and current limitations

| Phases | Coverage | What to defend |
|---|---|---|
| P00–P03 | Architecture, package, configuration, PostgreSQL | Intent, installation, lifecycle, types and migrations |
| P04–P06 | Identity, domain and commerce adapters | Permission AND ownership, central rules, authorized context |
| P07–P09 | Meta connections, gateway and drafts | Protected credentials, contracts, persistence and idempotent creation |
| P10–P13 | AI, approval, publication and recovery | Bounded workflow, exact decision and uncertain effects |
| P14–P18 | Campaigns, sync, profitability, advice and assistant | Observations, provenance, insufficient data and durable receipts |
| P19–P21 | Audit, controls, security and telemetry | Global authority, safe events, evidence and incidents |
| P22–P24 | Delivery, recovery and documentation | Existing files/tools do not establish release acceptance |
| F01–F05 | Frontend, proposals, reports, assistant and hosting | Actual contracts, identity, honest states and accessibility |

Later roadmap phases describe possibilities, including other automation or infrastructure, not delivered capabilities. The current verdict is **NO-GO for production**: real identity, commerce services, Meta bridge/vault/OAuth and complete AI provider prerequisites are missing; shared AI admission, independent review, pause/resume safety and scheduled reconciliation are incomplete. Security and immutable delivery have not been accepted.

## 5. Stack: role, alternative and trade-off

| Choice | Why here? | Alternative and switching cost |
|---|---|---|
| Python/FastAPI | Async I/O, Pydantic models and declarative API | Django for a more integrated framework; preserve invariants during any change |
| PostgreSQL | Relations, constraints and local transactions | Another store must prove equivalent guarantees, not only CRUD speed |
| SQLAlchemy/Alembic | Repositories, units of work and schema evolution | Explicit SQL is possible but transaction ownership remains necessary |
| LangGraph | Visible state, transitions, branches and retries | A function for a linear prototype; durable engine when justified |
| Redis/Celery/Beat | Broker and separate Python workers | Temporal for demonstrated durable workflow complexity; additional operations/migration |
| React/TypeScript/Zod | Composable UI and runtime validation | The frontend framework is not the server's security boundary |
| TanStack Query | Read lifecycle, caching and invalidation | Manual caching increases identity/concurrency maintenance |
| Docker | Repeatable environment and process isolation | Does not create provider contracts, real credentials or recovery plans |
| OpenTelemetry/Prometheus/Sentry | Traces, measurements and filtered errors | Installed SDKs do not prove delivered alerts or operational ownership |

Backend version ranges are in pyproject and exact reproducible dependencies in lockfiles. A tutorial using another version does not justify replacing the project's dependencies. Async releases I/O waiting; it neither automatically parallelizes CPU work nor reduces Meta latency.

## 6. Architecture: code dependencies and process topology

```mermaid
flowchart TD
    Host[Platform identity and selectors] --> UI[React TypeScript]
    UI -->|REST and POST SSE| HTTP[FastAPI]
    HTTP --> UC[Application use cases]
    UC --> Rules[Domain and invariants]
    UC --> Repo[Persistence ports]
    Repo --> SQL[(PostgreSQL)]
    UC --> Graph[LangGraph]
    Graph --> LLM[LLM port and transport]
    UC --> Commerce[Catalog Inventory Orders Content Hub adapters]
    UC --> Gateway[MetaAdsGateway]
    Gateway --> Bridge[Compatible HTTP bridge]
    Bridge --> Meta[Meta]
    Beat[Celery Beat] --> Redis[(Redis)]
    Redis --> Worker[Celery worker]
    Worker --> SQL
    Worker --> Commerce
    Worker --> Gateway
```

The monolith is modular at application level; API, worker and scheduler are separate processes. Existing commerce services are external. Multiple containers do not automatically imply independently owned microservices.

Presentation handles parsing/HTTP; application coordinates an intention; domain expresses business objects/rules; infrastructure implements SQL, HTTP, crypto and Redis. Interfaces allow real adapters or test doubles. Injection supplies dependencies; inversion means depending on stable abstractions.

Repository nuance: route dependencies/handlers still compose infrastructure in places, and AI models contain particular validation concerns. Describe a design influenced by ports/adapters, not universal architectural purity. Extracting a microservice would need a measured scaling, ownership or operational reason.

## 7. Startup and configuration

`create_app()` constructs the API. Lifespan owns telemetry, Redis, database, HTTP clients and configured integrations, including shutdown cleanup. `runtime/integrations.py` installs commerce context only when all four services are configured, an AI provider when complete and enabled, and Meta when a suitable resolver is available.

Settings checks types and relationships: ordered budgets, positive durations, nonnegative retries, mandatory approval and safe origins. Numeric business policy belongs in BUSINESS_CONSTANTS and typed configuration. Local demonstration inputs are not production sizing.

`.docker-local/*` files are derived. Edit the private `.env` and rerun without disclosing secrets or resetting volumes. The latest user startup log exposed a bootstrap decoding bug for `CONTENT_HUB_APPROVED_STORAGE_HOSTS`: this settings-source path does not properly decode the JSON string before passing it directly to Settings. With Content Hub absent, the default empty list supports local infrastructure; real hosts require fixing the reader. Do not promise that every current configuration starts correctly.

Three separate levels: valid configuration, reachable dependencies, accepted business journey. An inventory of missing names does not perform the latter two.

## 8. A full request and its trust boundaries

```mermaid
sequenceDiagram
    participant B as Browser
    participant H as Platform host
    participant A as API
    participant R as Redis
    participant D as PostgreSQL
    B->>H: Request session and bearer
    H-->>B: Real identity and token
    B->>A: Authenticated request
    A->>A: Verify signature claims and permission
    A->>R: Seller and principal admission
    A->>D: Query scoped to verified seller
    D-->>A: Authorized projection
    A-->>B: Typed JSON and request_id
```

Valid shape does not establish authority. Seller scope comes from the verified principal, not arbitrary tenant selection in a body. UUID paths identify objects; they are not access secrets.

Safe error vocabulary: 401 absent/invalid identity, 403 denied capability, 404 missing/foreign resource, 409 state conflict, 422 invalid input, 429 limit, 502 invalid upstream response, 503 unavailable dependency, 504 timeout. HTTP translates application codes; raw exception details must not escape.

### HTTP surface to know

R = ads.read, M = ads.manage, A = ads.approve, X = platform authority AND ads.admin. Public means no bearer. Resources remain seller scoped. This inventories 31 operations; it does not declare 31 successful live journeys.

| # | HTTP | Permission | Purpose |
|---|---|---|---|
| 1 | GET `/health/live` | Public | Process liveness |
| 2 | GET `/health/ready` | Public | Readiness and degraded state |
| 3 | GET `/meta/connections` | R | Stored connections |
| 4 | POST `/meta/connections/start` | M | Connection initiation, not complete OAuth |
| 5 | DELETE `/meta/connections/{connection_id}` | M | Disconnect, empty response |
| 6 | GET `/meta/connections/ad-accounts` | R | Authorized accounts through gateway |
| 7 | GET `/meta/connections/ad-accounts/{external_account_id}/campaigns/{external_campaign_id}/insights` | R | Provider insights read |
| 8 | POST `/api/v1/campaign-proposals` | M | Manual creation without generation |
| 9 | GET `/api/v1/campaign-proposals` | R | Proposal list as a plain array |
| 10 | GET `/api/v1/campaign-proposals/{draft_id}` | R | Read base fields |
| 11 | POST `/api/v1/campaign-proposals/generate` | M | AI generation creating a new draft |
| 12 | POST `/api/v1/campaign-proposals/{draft_id}/approvals` | M | Request approval |
| 13 | POST `/api/v1/campaign-proposals/{draft_id}/approvals/{approval_id}/decision` | A | Explicit privileged decision |
| 14 | POST `/api/v1/campaign-proposals/{draft_id}/publish` | M | Publish with business receipt |
| 15 | GET `/api/v1/campaigns` | R | Paginated campaign list |
| 16 | GET `/api/v1/campaigns/{campaign_id}` | R | Authorized campaign detail |
| 17 | POST `/api/v1/campaigns/{campaign_id}/pause` | M | Pause, safeguards incomplete |
| 18 | POST `/api/v1/campaigns/{campaign_id}/resume` | M | Potentially billed resume, blocked |
| 19 | GET `/api/v1/analytics/campaigns` | R | Paginated analytics with required dates |
| 20 | GET `/api/v1/analytics/campaigns/{campaign_id}` | R | Campaign analytics |
| 21 | GET `/api/v1/analytics/campaigns/{campaign_id}/daily` | R | Daily series with date cursor |
| 22 | POST `/api/v1/campaigns/{campaign_id}/analyze` | R+M | AI diagnosis with cost admission |
| 23 | GET `/api/v1/campaigns/{campaign_id}/recommendations` | R | Stored non-executable advice |
| 24 | POST `/api/v1/assistant/threads` | R | Create thread |
| 25 | GET `/api/v1/assistant/threads/{thread_id}` | R | Thread history |
| 26 | POST `/api/v1/assistant/threads/{thread_id}/messages` | R; proposal also M | POST message with SSE |
| 27 | GET `/api/v1/assistant/threads/{thread_id}/operations/{operation_id}` | R | Durable operation receipt |
| 28 | GET `/api/v1/notifications` | R | Paginated notifications |
| 29 | POST `/api/v1/notifications/{notification_id}/read` | R | Acknowledgment without request body |
| 30 | GET `/api/v1/admin/meta-write-control` | X | Read global control |
| 31 | PUT `/api/v1/admin/meta-write-control` | X | Versioned privileged control change |

See the [canonical matrix](verification/API_CONTRACT_MATRIX.md) for statuses, parameters, dependencies and evidence. Important absences: no invented public login, complete OAuth callback, proposal editing endpoint, universal approval inbox, standalone execution read or apply-recommendation mutation.

## 9. Identity, RBAC, ownership and context

The current verifier fixes HS256, issuer, audience and expiry. It does not automatically provide RS256/JWKS or real-time revocation. The platform owns login and key distribution/rotation. The UI expects `window.marocAffiliateHost` with session, bearer and synchronous authority-change notification.

Permissions are ads.read, ads.manage, ads.approve and ads.admin. Roles group them; having a permission does not remove resource ownership checks. Global controls additionally require platform authority. A distinct-person approver rule is not universally imposed by the current contract, so do not claim otherwise.

Platform JWT, Meta OAuth authorization and the AI provider key represent different authorities. The HS256 signing key never goes into React. A token usable with Meta does not by itself authorize any advertising account.

## 10. SQL data: why separate records?

| Group | Actual tables | Authority |
|---|---|---|
| Connection | meta_connections, meta_ad_account_links | Local lifecycle and linked accounts |
| Proposal/decision | campaign_drafts, approvals | Material and version/hash decision |
| Execution | campaign_executions, idempotency_records | Intent, dispatch and external observation |
| Observations | campaign_performance_snapshots, campaign_commerce_snapshots | Imported facts and revisions |
| Advice | campaign_recommendations | Analysis result and evidence |
| Assistant | assistant_threads, assistant_operations, assistant_messages | History and durable receipt |
| Governance | audit_events, write_controls, seller_notifications | Evidence, barrier and feed |

There are 15 application tables plus alembic_version at this checkpoint. No independent campaigns, sellers or orders table is invented: campaign views project drafts/executions; other owners retain their records. Configured PostgreSQL RLS is not claimed. Some early relations use single UUID foreign keys, making seller filters and validation essential.

Unique constraints protect seller/key intent and selected composite relationships. Check constraints reject some invalid values. Indexes support known predicates/orderings; they do not replace application checks or representative measurements. Every index adds storage/write cost.

Do not share a session between concurrent tasks. Expected versions reject stale updates; row locks serialize critical sections. Consistent lock ordering reduces deadlocks. Retry only when the logical intent and existing side effects remain safe.

## 11. Worked journey: selection to generation

The seller selects a product, creative and account. The backend validates their authorized relationship, not merely well-formed UUIDs. Catalog owns product facts, Inventory stock, Orders aggregated outcomes, and Content Hub creative metadata. Adapters are read-only: the assistant cannot change stock to make its proposal eligible.

Manual creation persists selection/goal/budget/instructions. AI generation is a different intention creating an enriched draft. Eligibility and admission can reject before the first paid model call. Minimized authorized facts are needed; sending all customer data to a model increases risk without solving authorization.

Approved MVP policy includes 50–500 MAD daily campaign budget, 2,000 MAD seller ceiling, stock minimum 20, margin minimum 30%, and initial delivery assumption 35 MAD. Cancellation/return rates require sufficient samples; risk thresholds must not become invented bans outside approved policy. Constants stay central rather than duplicated in React.

## 12. LangGraph in depth

```mermaid
flowchart LR
    S[START] --> C[load_context]
    C -->|Authorized and eligible| L[strategy]
    C -->|Error| E[END]
    L -->|Output available| V[validate]
    L -->|Provider failure| E
    V -->|Structured retries remain| L
    V -->|Valid| H[approval_required]
    V -->|Final rejection| E
    H --> E
```

StateGraph organizes typed state updates. This repository's TypedDict holds command, context, output, validated proposal, attempt and error. TypedDict alone does not validate runtime data; Pydantic validates outputs.

`load_context` retrieves facts and checks eligibility. `strategy` constructs authoritative constraints and delimits untrusted context. Model input is minimal, including product/creative and constraints; not every eligibility fact is sent to the model. `validate` parses JSON, checks expected constraints and screens selected copy. `approval` marks a requirement and terminates.

Compiling without a checkpointer does not provide native durable mid-node recovery. Business SQL separately stores results/decisions. An assistant thread is not automatically a LangGraph checkpoint thread. Future native persistence must define state versioning, recovery boundaries and already executed effects.

Approved bounds include 12 graph steps, 2 additional structured retries, 60-second LLM timeout, 20,000 input tokens and 2,000 output tokens per run under the intended contract. At most three structured attempts remain constrained by other bounds. Current code does not establish every cumulative/cost guarantee across every branch; distinguish requirement from evidence.

A reducer specifies how state updates combine, useful for parallel branches. The bounded workflow does not require a team of autonomous agents. A function would be lighter for a linear prototype; the graph makes routing and tests explicit.

## 13. LLM provider, quality and prompt security

StructuredLlmProvider returns content, model, tokens and estimated cost. LlmClient handles deadlines/error categories; concrete transport performs HTTP. The current transport requests a JSON object, after which server schemas validate it. JSON mode is not proof of business correctness.

The read registry is not an autonomous tool-calling loop: the current transport receives no executable publication tool. Budget/currency checks belong to the server. Prompts are versioned; wording changes can alter behavior and require regressions.

Evaluate structure/constraints, factual grounding, usefulness, language, hostile instructions and cost/latency separately. Synthetic tests do not establish real French/Arabic/Darija quality. Do not invent accuracy, conversion or uplift results. Replacing a model requires reevaluating refusal, schema, tokens, cost and datasets.

Seller instructions/descriptions remain untrusted even from internal services. Delimiting/minimizing does not prove injection immunity. The critical defense is withholding write authority and validating outside the model.

## 14. MCP: protocol, actual bridge and missing integration

MCP distinguishes hosts, clients and servers with protocol messages/capabilities. In the specification version studied, tools have schemas and calls use JSON-RPC tools/call. References: [architecture](https://modelcontextprotocol.io/specification/2025-11-25/architecture), [tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools). This pins a study version, not a claim of latest-version coverage.

This repository calls a custom HTTP bridge: POST `/tools/call`, a tool/arguments body and fixed allowlisted names. MetaMcpClient does not establish a complete standard initialization/discovery/compliance flow. An arbitrary MCP server or Meta Graph URL does not become compatible through configuration alone.

MetaAdsGateway keeps business terms: accounts, insights, paused creation, status and lookup. The adapter resolves a protected reference, performs HTTP, validates outputs and translates errors. The domain should not import provider tool names.

Complete integration by choosing the existing bridge or versioned standard MCP, installing a compatible implementation, defining server-side schemas/permissions, binding authorized accounts, testing errors/quotas and keeping writes behind the approval workflow. MCP does not replace OAuth, ownership or spend control. The MCP host and frontend `marocAffiliateHost` are different concepts.

### Example message and server responsibilities

This is the actual request body for listing accounts through the current bridge; it is not a standard JSON-RPC request:

```json
{"tool":"meta.ads.accounts.list","arguments":{}}
```

MetaMcpClient resolves the protected reference and constructs Authorization server-side. Insights arguments include account_id, campaign_id, date_start and date_end. Tool names are internal constants; the browser cannot arbitrarily select a tool.

A server/bridge implementation must authenticate callers, verify accounts/scopes, call Meta with bounded deadlines and quota, map responses to the expected schema and classify errors without secrets. The gateway then revalidates structure and account/campaign/date correspondence: a bridge HTTP 200 is not yet a trustworthy business fact. Mutations additionally need defined deduplication and lookup by operation identity.

Choosing standard MCP means replacing transport mechanics with the complete versioned lifecycle and schemas while retaining business boundaries. Do not directly connect the LLM to financial tools to bypass publication.

## 15. OAuth and credential management

Target journey: authenticated initiation, expiring seller/session-bound state, Meta authorization, callback/state verification, code exchange, protected credential storage, account discovery and explicit authorized linking. A complete public callback/code-exchange production composition remains missing.

HMAC state signatures detect alteration; they do not encrypt content or independently establish replay protection. EnvelopeTokenVault composes encryptor/secret manager interfaces; real KMS and recovery remain operational dependencies. SQL stores an opaque reference instead of plaintext credentials.

Configured factories are installed Python `module:callable` paths, not API keys or user-selected runtime configuration. Credentials never belong in LLM inputs, browser bundles, screenshots or logs.

Local disconnect and upstream revocation need separate observation. Disconnect does not prove already-active ads stopped spending. A kill switch blocks new writes, not an already dispatched call.

## 16. Exact approval and publication

Approval binds decision, actor, seller, proposal/version, digest and expiry. A hash detects a canonical representation change; it is neither a human signature nor a permission. Effective changes must follow the reviewed revalidation/reapproval contract. Current public reads cannot provide complete independent review; frontend cache cannot manufacture that authority.

```mermaid
sequenceDiagram
    participant U as Authorized user
    participant A as Application
    participant D as PostgreSQL
    participant M as Meta gateway
    U->>A: Request and decide approval
    A->>D: Bound material actor version hash expiry
    U->>A: Publish with stable key
    A->>D: Prepare execution and commit
    A->>D: Claim execution and commit
    A->>A: Revalidate facts and write barrier
    A->>M: Create in PAUSED state
    alt Known complete result
        M-->>A: External IDs and status
        A->>D: PUBLISHED and approval consumption
    else Timeout or partial result
        A->>D: RECONCILIATION_REQUIRED and known progress
    end
    A-->>U: Business receipt
```

SQL approval differs from the graph marker. Separate commits do not create a transaction spanning Meta. Final persistence failure after remote creation can leave a real effect without complete local results.

PUBLISHED means observed publication, not ACTIVE delivery. Activation can spend and needs independent controls. Current pause/resume actions do not yet implement all required action-specific safeguards, and their ambiguity representation differs from publication.

### Three state machines to keep separate

| Object | States to explain | What it does not prove |
|---|---|---|
| Business campaign | DRAFT → VALIDATED → PENDING_APPROVAL → APPROVED → EXECUTING → PUBLISHED; REJECTED, FAILED or RECONCILIATION_REQUIRED under permitted transitions | That external delivery is ACTIVE |
| Approval | PENDING, APPROVED, REJECTED, CONSUMED | That changed material is authorized or a decision never expires |
| Execution | PENDING, EXECUTING, PUBLISHED, FAILED, RECONCILIATION_REQUIRED | That a timeout created no object |

Explicit transitions are in [services.py](../src/marketing_ai/domain/advertising/services.py), terms in [enums.py](../src/marketing_ai/domain/advertising/enums.py). React cannot freely choose a target state. Reconciliation must observe an outcome before resolving uncertainty; adding a retry button does not create an authorized transition.

## 17. Idempotency, reconciliation and concurrency

A stable key identifies an intention, a digest binds parameters, a unique constraint prevents selected local duplicates, and a receipt supports replay. Retrying with a new key is a new intention, not resolution of uncertainty. Expired deduplication records do not erase external effects or durable execution history obligations.

Central scenario: Meta creates, then the connection fails. Neither missing response nor SQL rollback proves non-application. Search the authorized account using operation identity/known IDs. Record a complete observation, retain uncertainty for partial effects, and retry only demonstrably safe work after revalidation. Compensation is another authorized write.

Local uniqueness depends on SQL; remote uniqueness also depends on bridge/provider guarantees and observation. Do not assume Meta natively enforces the local key. Aim for controlled business effects despite repetition, not universal exactly-once network delivery.

A scanner helper and cadence constant are not an active periodic worker. Celery registration of reconciliation remains incomplete. A transactional outbox could make message publication after commit reliable; no complete such guarantee is established here, and it would still not make Meta atomic.

## 18. AI cost: the defect and proposed correction

Reading usage before calling a model can admit two concurrent runs beyond the ceiling. Persisting only successful draft cost misses billed invalid attempts. Proposal, diagnosis and assistant currently use different mechanisms; a perfectly enforced shared ceiling is not claimed.

Target design: common seller/day SQL ledger, atomic pre-call reservation, idempotent run identity, durable per-attempt usage, single settlement and conservative retention for uncertain billing. Assistant delegation must not double-charge. Crash recovery must neither release too early nor spend an ambiguous allowance again.

Tariffs are integer MAD centimes per million tokens with an effective version. Pedagogical example: 1,000 input tokens at 100 centimes/million plus 500 output at 400 cost 0.3 centime, rounded once to 1 centime. This is not the project's selected tariff. No USD/MAD rate is invented. OPENAI_ENABLED stays false until configuration and cost controls are accepted.

## 19. Celery, Redis, leases and backpressure

Beat dispatches, Redis transports, workers execute and PostgreSQL stores business outcomes. JSON messages contain IDs/period and minimal context; workers reload facts and enforce scope. There is no Celery result backend in this architecture.

Late acknowledgments and redelivery mean crashes can repeat processing. Owner-bound Redis leases reduce overlap, but expire and cannot replace SQL deduplication. Release must verify ownership instead of deleting a successor's lease.

Bound concurrency, prefetch, batch size, deadlines and account quota. More workers can overload SQL or Meta. An empty queue may mean nothing was published, very fast processing or incorrect routing; it is not proof of execution. Actual receipt consumption and durable outcomes are stronger evidence than a healthy PID.

Redis outage denies protected distributed admission under fail-closed policy. Readiness can return HTTP 200 with degraded/background-unavailable state; PostgreSQL outage causes readiness 503. Liveness is separate. Reset ephemeral counters do not grant new financial authority.

## 20. Analytics: cohorts, time and exact arithmetic

Net revenue = recognized delivered revenue minus recognized return reversals; total cost = ads + delivery cost of counted deliveries + COGS; contribution = net revenue minus total cost; delivered ROAS = net revenue / ad spend. Reverse only recognized revenue. A pre-delivery refusal can count as risk without reversing nonexistent revenue.

Example: 4,000 MAD delivered revenue, 400 reversals, 600 ads, 20 deliveries at 35 and 1,600 COGS. Net revenue 3,600, delivery 700, total cost 2,900, contribution 700, ROAS 6. ROAS is a revenue ratio, not margin.

Persist money in integer centimes and use suitable exact arithmetic for ratios/percentages. Null is unknown; zero is measured zero. Zero denominator produces an unavailable metric/reason, not fabrication. AVAILABLE, ESTIMATED and UNAVAILABLE accompany value/unit/reason and optionally numerator/denominator.

Analytics dates are half-open UTC, inclusive start/exclusive end. Campaign creation filters use timestamp semantics documented separately. Daily cursor is a date; relevant other cursors are UUIDs. Clients must not interchange them.

Meta observations are cumulative per reporting day: select appropriate observations, not a sum of every hourly bucket. Orders provides interaction cohorts under versioned attribution. Observation time differs from interaction and fulfillment dates. Unknown/incompatible Meta timezone can make cross-source ratios unavailable; daily totals cannot be converted exactly without sub-day evidence.

Configured attribution window is 14 days. Orders owners must define assignment between competing campaigns. A client contract does not prove the endpoint exists upstream. Snapshots retain source/observation/rule/config versions; select the appropriate revision rather than summing corrections. Revisions beyond lookback need explicit repair/backfill semantics.

## 21. Diagnosis and causal limits

Diagnosis starts from authorized evidence and maturity/confidence policy, then returns structured evidence, possible causes, recommendations and caveats. Valid references prevent some inventions but do not prove causal explanations. Separate observation, hypothesis and action.

Under policy, campaigns younger than three days cannot receive performance judgment. Each rate needs its own eligible denominator and configured confidence minimum. Cancellation uses confirmation_eligible; returns/refusals use delivery_attempted. Global order count cannot replace those cohorts.

Advice is non-executable. Suggested budget increases cannot be applied by text. Weak evidence must be disclosed; high model confidence is neither authorization nor a calibrated probability.

## 22. Assistant, POST SSE and client recovery

Intents are explain_campaign, inspect_metrics, list_recommendations and start_proposal. A typed router chooses an authorized use case; not every read is a generative model call. Conversation cannot publish, pause or approve.

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as Assistant API
    participant D as PostgreSQL
    B->>A: POST message and stable key
    A->>D: Reserve operation receipt
    A-->>B: Operation header and status stream
    A->>A: Authorized use case
    A->>D: Persist result or error
    A-->>B: Result or error then done
    Note over B,A: Disconnect does not cancel committed work
    B->>A: GET durable receipt
    A->>D: Seller thread operation scoped read
    A-->>B: RUNNING COMPLETED or FAILED
```

Fetch POST supports bearer/body; native EventSource does not represent this contract. A network chunk is not an event: buffer incomplete UTF-8, CRLF/LF lines and multiline frames, then validate type/operation/event ID/payload. HTTP 200 can later carry error and done FAILED.

X-Assistant-Operation-ID identifies the receipt. EOF, timeout or abort can leave uncertainty; clients must not automatically issue a new generation. RUNNING is not a completed result. Polling is bounded and identity/visibility-aware. UI memory and SQL decisions have different lifetimes.

## 23. Frontend: state, identity and honest presentation

React Router composes Shell and distinct pages. Runtime installs identity, API client, QueryClient and workspaces. Zod validates responses; TypeScript does not inspect received JSON. Cache keys include identity scope and journey parameters.

Seller/principal/authority change increments epoch, cancels reads and clears cached/workspace state. Late previous-seller responses cannot enter the new UI. Financial mutations are not automatically replayed after reconnect/reload.

The identical-pages defect came from IdentityGate returning the same SessionState before feature children when the platform host was absent. Routes were distinct. Per-route context plus content/request/reload/navigation tests addressed confusion without inventing real login.

Pages expose available, empty, estimated, unavailable or blocked data. No invented seller-wide KPI from one page, averaged ROAS or fake AI progress. Campaign ID currently aliases draft ID; thread ID is not campaign ID.

Atlas Studio is the visual direction, not a new product: warm paper, forest, saffron, Fraunces/Manrope and restrained geometry. Status needs text/icons, contrast and focus. Chart-equivalent tables, keyboard support, error states and reduced motion make information usable.

## 24. Audit, notifications and global control

Sensitive SQL changes can emit allowlisted audit events through transactional triggers: rolling back the transaction also rolls back its audit. Audit is not a raw copy of prompts/tokens. Ordinary UPDATE/DELETE/TRUNCATE are blocked, but an owner able to change DDL can bypass triggers; do not claim absolute immutability against administrators.

Notifications are seller-scoped, deduplicated and explicitly acknowledged. Visible page count is not an exact global unread total. Historical object references may remain without a foreign key forcing evidence deletion.

Global write control is versioned: stale expected versions conflict and require refetch. Current GET state is not proof an earlier PUT succeeded. Never toggle a shared control during a demonstration without specific authority.

## 25. Threats and defenses

| Threat | Concrete boundary | Limitation |
|---|---|---|
| Cross-seller IDOR | Verified principal, scoped queries and ownership | No general RLS; every new flow must preserve checks |
| JWT confusion | Fixed algorithm and issuer/audience/expiry validation | No complete automatic rotation/revocation integration |
| Prompt injection | Minimal context, output validation, no model financial authority | No universal immunity claim |
| XSS / AI links | Escaped text, approved URLs, document CSP | React does not sanitize arbitrary raw HTML |
| CSRF | Explicit bearer and no cookie authentication in this contract | Future cookie login requires a new CSRF design |
| SSRF | Validated origins/media metadata, no current downloader | Future retrieval must validate DNS, redirects, IPs and bounds |
| Resource/cost abuse | Bounded bodies, shared admission, timeouts and graph | Cumulative/concurrent AI accounting still needs work |
| Secret leakage | Protected configuration, filtered errors/logs, no VITE secrets | External integration/tools also require review |
| Supply chain | Locks, audits, image/secret gates | Time-bound scans have limited coverage; failed is not passed |

CORS controls browser origins, not arbitrary server-client permissions. API headers do not replace HTML CSP or ingress TLS/HSTS. Body-size limits do not replace slow-client/header/connection defenses.

## 26. Performance, system design and sizing

Start with invariants and workload: active sellers, reads, concurrent generations, provider calls, observation volume and retention. Identify dominant dependencies and quotas before distributing the system.

Approximate maximum per-process pool = pool_size + max_overflow, multiplied by API/worker processes with migration/admin headroom. Another replica may overload connections. Cached reads can expose bounded staleness; financial validation must not trust arbitrarily stale facts.

Measure p50/p95/p99, throughput AND errors with duration/dataset/environment. Historical small local samples are not production capacity or SLO acceptance. Scale API/workers independently, then examine SQL plans/indexes, batches, seller fairness and backpressure. Invent no unapproved latency or availability target.

Strong consistency applies to selected local decisions/intents. Analytics projections are eventually consistent and must show freshness. Authority and observation boundaries are more useful here than invoking CAP vaguely for the entire database.

## 27. Observability and incidents

Logs are controlled events, metrics aggregate series and traces linked request segments. Request IDs support investigation; trace IDs connect spans. HTTP/worker propagation must not export payloads. Seller IDs, arbitrary UUIDs and URLs are inappropriate unbounded metric labels.

Useful alerts cover publish failure, reconciliation backlog, Meta quota, DB saturation, worker backlog, AI errors and cost. Windows/minimum events/thresholds/destinations require owners and validation. Telemetry outage must not grant spending or arbitrarily break core reads.

Common runbook: establish scope/UTC time, exact image pair and operations, contain through authorized controls, preserve evidence, observe SQL/provider state, repair/reconcile and verify before reopening. A restored old SQL control row must not be the only mutation fence during database recovery.

## 28. Docker, delivery, migrations and disaster recovery

Development runs API, PostgreSQL, Redis, worker, Beat and frontend with private files/networks. Nonroot/read-only runtime reduces capabilities without being a complete sandbox. Named-volume persistence is not a backup.

Migrations follow expand → compatible migration/backfill → later contract where needed. Do not use create_all or stamp to hide absent migrations, or edit applied history. Image rollback differs from data downgrade. Retain a frontend/backend pair compatible with the actual schema.

Selected delivery policy is Docker host, protected GitHub environments, staging acceptance, human approval and promotion of the same digests. YAML job names do not prove configured protections or successful runs. Trusted release verification is missing and the current deployment script is not an accepted complete controller.

Approved objectives are RTO 60 minutes, RPO 15 minutes, backup retention 30 days and restore drills every 90 days. Signed/encrypted logical backup verification into disposable PostgreSQL establishes its scope, not managed PITR or full-service recovery. Restore keys/vault and reconcile Meta effects after the recovered SQL point.

During recovery, preserve old storage, restore an isolated target, verify schema/constraints/data/tenant reads, fence writes, reconstruct ephemeral work from durable authority and reconcile remote state. Restoring SQL can resurrect an approval already consumed remotely; old local state is not new authorization.

## 29. Testing and dated evidence

Practical layers: pure domain → adapter contracts → API/authorization → actual SQL/Redis integration → resilience → built browser → separately accepted real providers. Do not mock the invariant under test. Check below/at/above named boundaries.

Recorded audit: Ruff/format/mypy pass; 1,045 default Python tests, 121 PostgreSQL/recovery tests and 13 container tests pass. Frontend has 189 unit tests and 43 Chrome checks recorded on 17 October, with clean install and selected checks repeated on 20 October. These are dated selections, not coverage percentages or counts of successful real-provider journeys.

Disposable Docker verified cold start, migrations, repeat bootstrap, protected HTTP, thread, expected failure SSE receipt/replay, Redis/worker consumption and outage recovery. Identity was synthetic; no live provider call was made. Frontend dependency audit had zero findings at that run; backend image scan reported 161 matches including 55 High and the recent secret scan timed out. Preserve limitations and NO-GO.

Count sources: [backend results](verification/BACKEND_TEST_RESULTS.md), [frontend results](verification/FRONTEND_TEST_RESULTS.md), [real integration](verification/REAL_INTEGRATION_RESULTS.md) and [security/operations](verification/SECURITY_AND_OPERATIONS.md). These are previously recorded results; producing this handbook did not rerun provider journeys. Exact calculations live in [domain analytics](../src/marketing_ai/domain/advertising/analytics.py), behind the application entry point.

## 30. Concrete incidents to explain

**Consumed approval:** dataclasses.replace reset init=False decision fields. The correction retains actor/time, with tests and committed SQL reconstruction/replay. The risk is especially serious after remote success.

**Last-boundary stock:** positive-only checking admitted stock below the named business minimum. Publication now checks that minimum; this does not automatically complete resume.

**Missing metric:** an exception bypassed the publication counter. Controlled finally-based recording covers phases without double-counting. Correct telemetry is not business recovery.

**Worker probe:** a lazy import constructed another Celery app, leaving a task unregistered on the finalized worker. Shared task registration, before/after regression and actual broker receipt verified correction.

**Identical pages:** missing host state, not identical route mapping. Tests needed meaningful content/network behavior, not only URLs.

**Content Hub bootstrap:** different settings sources had different list-decoding behavior. Do not mislabel a genuine configuration-reader defect as missing Meta credentials or a Buildx warning.

## 31. Demonstration and personal contribution

Prepare a secret-free demonstration: architecture, distinct pages, safe health/inventory, policy test, graph, durable receipt/isolated replay, labelled pedagogical analytics and explicit limitations. Do not activate ads or billed generation to make the demo persuasive.

Explain contributions as need, decision, code, alternative, test and limit. AI assistance does not replace understanding a lock, error or invariant. For shared work, state your actual ownership. Invent no commit count, team size, project budget or internship dates.

## 32. Interview question bank

The answers complement the theory. Give the central idea first and expand on mechanisms when asked. Question IDs Q001–Q120 match across languages.

### Business and presentation

#### Q001 — What concrete problem does this project solve?

It connects advertising preparation with cash-on-delivery commerce. Sellers prepare proposals using authorized references; reporting distinguishes advertising conversions, deliveries and profitability. Actual commercial benefit still needs measurement with real users.

#### Q002 — Who uses the application and who decides?

Readers inspect information, managers prepare and request actions, and approvers decide within their scope. Global control additionally requires platform authority. An application role proves neither seller ownership of a resource nor authorization over a Meta account.

#### Q003 — Why are Meta conversions insufficient?

A Meta-attributed order can be canceled, refused or returned. Spend must be reconciled with recognized revenue, costs and appropriate cohorts. A reported conversion is informative rather than proof of collected revenue.

#### Q004 — What belongs to the MVP and what is excluded?

The MVP targets Meta campaigns in MAD, controlled proposals, observations and advice. Automatic FX and autonomous application of recommendations are excluded. Other platforms, vector retrieval and heavier orchestration require a separate decision and demonstrated need.

#### Q005 — Why keep a human in the loop?

Persuasive language can still be false, unsuitable or expensive. A human must approve the exact material, and the server must revalidate rules at dispatch. Approval does not replace authorization, fresh stock or publication safeguards.

#### Q006 — What can you prove today?

I can show implementation, schemas and dated local or isolated evidence. I distinguish executed scenarios, simulated providers and missing integrations. An available page and a green health endpoint do not prove the complete advertising journey.

#### Q007 — How would you measure product value?

Preparation time, proposal rejection rate, reporting comprehension and prevented incidents are candidates. Define a population, baseline and method before publishing results. Software tests alone establish no commercial improvement percentage.

#### Q008 — How should you present your personal contribution?

Choose a problem you actually handled and explain the decision, alternative, code, test and limitation. Separate personal work, team work and AI assistance. Do not claim a deployment or provider integration merely described in documentation.

#### Q009 — What is the main technical challenge?

The boundary between a local transaction and an uncertain external effect. If Meta acts and the response disappears, SQL cannot undo the remote effect. Preserve intent, observe, reconcile and prevent blind duplicate spending.

#### Q010 — What is the first priority before production?

Close financial and security guarantees, then accept real integrations and immutable delivery. Priorities include shared cost admission, complete independent review, safe actions and operational reconciliation. More animation or a different model does not resolve these blockers.

### Architecture and Python

#### Q011 — Why a modular monolith?

One application codebase simplifies transactions, testing and evolution at this scope. Modules retain distinct responsibilities and workers can scale separately. Extracting services would add networking, distributed consistency and operations without a demonstrated current need.

#### Q012 — How does a request cross the layers?

HTTP parses and authenticates, the use case coordinates, domain policies enforce invariants, and ports expose repositories and gateways. The result is translated into the HTTP contract. Some dependencies still compose infrastructure near routes, so separation is not perfect.

#### Q013 — How do dependency injection and inversion differ?

Injection supplies an instance to a component. Inversion makes a use case depend on a stable contract rather than a concrete network client. Injecting infrastructure classes everywhere does not alone produce a ports-based architecture.

#### Q014 — Why FastAPI instead of Django?

FastAPI fits a typed API with asynchronous I/O and Pydantic validation. Django offers more integrated facilities, depending on administration and ORM needs. Compare total engineering cost; FastAPI does not automatically provide correct authorization or transactions.

#### Q015 — What does async mean in this backend?

During compatible network waits, the event loop can run other tasks. This does not parallelize CPU work, and blocking calls can stall the loop. Clients, sessions and deadlines must support concurrency; concurrent tasks should not share one SQL session.

#### Q016 — Why an application factory and lifespan?

The factory creates a configurable, testable application. Lifespan explicitly owns clients, pools and exporters and closes them. This avoids uncontrolled external connections during module import.

#### Q017 — Which validations belong to Pydantic or the domain?

Pydantic validates input structure, types and contract constraints. Domain policies express business validity, while use cases combine authority with current facts. A positive integer can still be a forbidden budget, and a valid UUID can identify another seller’s resource.

#### Q018 — How do business and technical errors differ?

A policy rejection is an expected outcome; SQL unavailability is a dependency failure. Stable application codes map to safe HTTP statuses and envelopes. Internal details belong in filtered telemetry rather than user messages.

#### Q019 — Why centralize configuration?

The same invariant needs one named value across execution paths. Settings validates types and relationships, and snapshots should preserve relevant versions for historical calculation. A present variable does not prove provider reachability or correct composition.

#### Q020 — How do you locate a behavior in the code?

Start with the registered route and schema, follow dependencies into the use case, then inspect policies and the actually injected adapter. Check migrations and boundary tests next. A promising filename does not prove runtime registration.

### Identity and security

#### Q021 — How do authentication and authorization differ?

Authentication establishes the principal from a verified token. Authorization combines capabilities, seller, ownership and action state. Verifying a signature and then loading an unscoped UUID still permits a vulnerability.

#### Q022 — What does JWT verification establish and what are its limits?

The current verifier fixes HS256 and checks signature, issuer, audience and expiry. It does not itself provide secure key distribution, rotation or immediate revocation. Changing algorithms or identity providers requires a contract and token-confusion tests.

#### Q023 — How do you prevent cross-seller leakage?

Scope comes from the verified principal; reads and mutations must remain scoped and validate related references. Tests include foreign UUIDs and nested operations. Frontend caches clear on identity changes but never replace server authorization.

#### Q024 — Why sometimes return 404 rather than 403?

A foreign resource can appear absent to reduce existence disclosure. Missing route capability generally produces 403. Keep conventions consistent without disguising technical incidents as missing resources.

#### Q025 — Does CORS protect the backend from curl?

No. CORS governs browser script access across origins; curl is not subject to it. Tokens, permissions and server-side limits remain necessary. An allowed origin is not an authenticated user.

#### Q026 — Why keep secrets out of VITE_*?

Those values are intended for the public bundle. OpenAI keys, JWT secrets or Meta tokens would become browser-accessible. User bearer state stays in memory through the trusted host; provider keys remain server-side in protected mechanisms.

#### Q027 — What is the XSS risk in AI responses?

Model text and links are untrusted even when they resemble useful advice. Avoid raw HTML, constrain link protocols and apply CSP to the static document. Valid JSON does not make content safe.

#### Q028 — Do you need CSRF protection?

The current contract uses an explicit bearer with credentials omitted rather than automatically attached session cookies. This changes CSRF exposure but does not remove XSS or token theft. Cookie login would require reassessing CSRF, SameSite and origins.

#### Q029 — How do you handle prompt injection and SSRF?

Seller and provider content remains untrusted; the model receives no financial authority and outputs are checked. Origins and media metadata are constrained for SSRF risk. Future server-side downloads would additionally need DNS/IP, redirect and read-bound validation.

#### Q030 — Does disabling global writes stop advertisements?

No: blocking new writes does not automatically pause campaigns already active at Meta. Incident response must distinguish local admission from remote state and follow an authorized procedure. Changing the control requires platform authority and ads.admin.

### PostgreSQL and concurrency

#### Q031 — Why PostgreSQL rather than a document database?

Seller, proposal, decision and execution relationships benefit from explicit local transactions and constraints. JSON accommodates evolving structured parts without abandoning relational keys and indexes. This does not make Meta effects transactional with SQL.

#### Q032 — Why separate proposals, approvals and executions?

They are different facts: proposed material, human decision, and an attempt with an external outcome. Combining them makes status and consumed authorization ambiguous. Separation preserves version, digest, actor and outcome without rewriting history.

#### Q033 — Where are products, sellers and orders stored?

They belong to platform services. This database keeps references, advertising state and necessary observations rather than inventing another order system. An Orders client contract does not prove the upstream endpoint exists in production.

#### Q034 — What does a SQL transaction guarantee?

It makes its local writes atomic under the configured isolation. It does not cover an external network call or a Redis publication outside that transaction. Identify commit boundaries rather than promising implicit distributed rollback.

#### Q035 — Optimistic or pessimistic locking?

An expected version rejects changes based on stale state; a row lock serializes a critical section. Both can coexist. Bound lock duration and use consistent ordering to reduce contention and deadlocks.

#### Q036 — Why use a unique constraint if code checks first?

Concurrent requests can both observe absence before insertion. The constraint arbitrates at write time, where a prior read is insufficient. Code must then translate the conflict or replay the existing receipt without hiding unrelated SQL errors.

#### Q037 — Which index would you add and how would you justify it?

Start with an expensive actual predicate and ordering, such as seller scope followed by pagination order, then inspect EXPLAIN on representative data. Check selectivity and write impact. Indexing every column increases cost and maintenance.

#### Q038 — Why integer centimes?

They avoid binary representation errors for decimal monetary amounts. Ratios use exact arithmetic and defined rounding, and contracts expose units. Multiplication and conversion still need bounds and rounding conventions; integers do not automatically make a calculation correct.

#### Q039 — Do RLS and foreign keys guarantee tenant isolation?

General RLS is not configured here. Some older relationships use a single UUID, making seller-scoped queries and application validation essential. A foreign key establishes a reference, not necessarily matching seller identity unless that scope participates.

#### Q040 — How do you migrate and roll back?

Use compatible evolution: expand, migrate or backfill, then contract later. Image rollback must remain compatible with the schema and data already written. Destructive downgrades or stamping are not safe recovery plans.

### LangGraph and models

#### Q041 — Why LangGraph instead of one LLM call?

The journey includes authorized context, generation, validation, branching and termination. A graph makes transitions visible and testable; a single call offers less structure. LangGraph does not automatically provide business authorization or financial accounting.

#### Q042 — What state flows through the graph?

A TypedDict carries command, context, raw output, validated proposal, attempt and error. Nodes produce updates and transitions select the next step. TypedDict supports static typing; runtime data validation comes from Pydantic.

#### Q043 — How does the graph terminate?

It has explicit exits and step, deadline and attempt bounds. Invalid output can return to generation within configured limits; final exhaustion is failure. Retrying must not erase cost or evidence of an already billed attempt.

#### Q044 — Does the approval node wait for a human decision?

Here it marks approval_required and terminates. It does not implement a durable interrupt with a checkpointer. Human decision is a separate SQL/API journey; claiming native graph suspension and resumption would be inaccurate.

#### Q045 — Does JSON mode guarantee a good proposal?

It helps produce a JSON object, not truth, eligibility or compliant copy. Parsing, schema validation, expected constraints and deterministic rules are still needed. Structurally valid output can still fail budget, authority or evidence requirements.

#### Q046 — What information is sent to the model?

Only authorized facts needed for the journey, separating instructions and constraints from untrusted content. The current prompt includes product, creative and proposal constraints; not all commerce facts are sent. Server policies remain authoritative independently of wording.

#### Q047 — How do you evaluate a prompt or model change?

Version prompts and contracts, then compare structure, constraints, grounding, refusals, languages, cost and latency on a documented dataset. Include hostile input and insufficient-data cases. Linguistic and business quality need real acceptance beyond deterministic doubles.

#### Q048 — Why no vector database?

The MVP mainly needs structured facts and already accessible authorized references. A vector store would add ingestion, freshness and tenant-filtering work without an established need. It could support demonstrated semantic retrieval, without replacing policy or ownership checks.

#### Q049 — Is an AI confidence score a reliable probability?

Not without appropriate calibration and evaluation. Confidence should accompany evidence, cohort size and limitations. A plausible explanation remains a hypothesis, and no confidence value grants permission to write to Meta.

#### Q050 — How do you guarantee the daily cost ceiling?

It requires shared atomic admission, pre-call reservation, per-attempt usage and idempotent settlement. Reading a total before calling permits races, and billed failures must count. That complete shared guarantee remains open work here.

### MCP, OAuth and connections

#### Q051 — What is MCP?

It is a protocol connecting hosts, clients and servers exposing capabilities such as tools. Messages, schemas and negotiation follow a versioned contract. Calling an HTTP route named tools/call does not alone prove full standard compliance.

#### Q052 — Does your adapter implement all of MCP?

No: inspected code sends a tool/arguments body to an HTTP bridge using allowlisted names. It does not establish the full standard JSON-RPC initialization, discovery and negotiation lifecycle. Present it as a bridge for this specific contract, subject to provider verification.

#### Q053 — How do you connect a real MCP server?

First compare transport, version, authentication, schemas and errors with the existing client. Adapt transport behind MetaAdsGateway or provide a compatible bridge, then execute contract tests. A URL alone resolves neither tokens nor account authorization.

#### Q054 — Why use MetaAdsGateway instead of scattered calls?

The port expresses business operations and centralizes provider translation, errors and test doubles. Domain logic does not depend on JSON-RPC or a particular Meta endpoint. The abstraction helps only if the composed adapter honors its contract.

#### Q055 — Can the model call publication tools?

The current LLM transport receives no executable publication tools. Publishing belongs to a separate authorized use case. A descriptive read registry does not prove an autonomous tool-calling loop and should not be presented as one.

#### Q056 — How do platform JWT, Meta OAuth and an OpenAI key relate?

The JWT establishes application-user authority. OAuth delegates Meta authority with scopes and accounts, while the OpenAI key authorizes a billed provider. None substitutes for the others or for server-side seller checks.

#### Q057 — What does connections/start actually do?

It starts the local lifecycle and returns signed state and a connection identifier. This proves neither a complete redirect nor code exchange and final account linking. A trusted callback or handoff still needs implementation and acceptance.

#### Q058 — Why sign OAuth state?

Signing binds context and detects modification; expiry bounds use. Signing is not encryption and does not conceal the payload. The complete lifecycle must also validate session, seller and replay behavior.

#### Q059 — How does envelope encryption work?

A data key encrypts the secret, while a protected key wraps or protects that data key. The application retains a reference and required metadata rather than exposing plaintext tokens. The project has a vault abstraction; a real KMS and its operations are not established.

#### Q060 — How should revocation and rotation work?

Handle local state, secret references and remote validity separately, with rotation procedures and failure verification. Local deletion does not automatically establish complete remote revocation. Logs must retain neither replaced tokens nor sensitive provider error bodies.

### Financial decisions and recovery

#### Q061 — Why approve a digest and version?

They bind a decision to exact material and prevent reuse after changes. Actor, expiry and consumption must also be retained. A digest without complete material available to the approver does not enable informed independent review.

#### Q062 — Why is independent review still blocked?

Proposal GET returns base fields, while approval responses provide metadata rather than the complete canonical review snapshot. The generating browser’s memory is not durable server authority. A complete authorized read contract and tests are needed before enabling that decision.

#### Q063 — Does approval remove publication revalidation?

No: stock, remaining budget, permissions, account state and global control can change. Publication must check sufficiently fresh facts and snapshot correspondence. An expired or consumed approval does not become reusable through a client retry.

#### Q064 — Does PUBLISHED mean ACTIVE?

No. PUBLISHED describes the creation journey outcome; external objects normally start paused. ACTIVE means potentially billed delivery. The frontend must distinguish both dimensions rather than infer activation from HTTP 201.

#### Q065 — How do idempotency and retry differ?

Retry repeats an attempt; idempotency controls repeated effects for the same intention. A stable key and digest allow replay or rejection of changed content. Provider observation or deduplication is still needed; local uniqueness does not guarantee remote behavior.

#### Q066 — What do you do after a Meta timeout?

Treat the outcome as uncertain if the write might have applied. Retain the same identity, inspect the authorized account and known objects, then reconcile. Do not blindly retry with a new key or treat SQL rollback as Meta cancellation.

#### Q067 — What if Meta succeeds but the final commit fails?

Earlier durable intent and available identifiers should support lookup and outcome reconstruction. Validate remote evidence in the correct scope before completing locally. This requires a crash test; a happy-path success does not prove recovery.

#### Q068 — Can you promise exactly once?

Not universally across SQL, the broker and Meta. Messages can be redelivered and responses lost. Defend controlled business effects through durable identity, constraints, observation and reconciliation, stating actual provider guarantees.

#### Q069 — Is compensation a rollback?

It is a new external operation that can fail or carry cost and needs authorization. Deleting or pausing an object does not erase its history. Recovery must first determine what exists and follow explicit policy.

#### Q070 — Why do pause and resume still have limitations?

Their journeys do not establish all action-specific fresh approval, eligibility and durable receipt guarantees. Resume can spend even if an earlier publication was approved. UI tests or an existing handler are insufficient to clear that blocker.

### Workers and distributed systems

#### Q071 — What are the roles of Redis, Celery and Beat?

Redis transports messages and coordinates selected counters and leases; Celery executes tasks; Beat publishes schedules. PostgreSQL retains durable business authority. Delivered messages do not necessarily mean validated, persisted business observations.

#### Q072 — Why separate background tasks from HTTP requests?

Periodic synchronization needs an execution lifecycle, concurrency and deadlines independent of a request. Separation also limits contention between interactive reads and long work. Queues add redelivery, supervision and lag concerns.

#### Q073 — Why might a worker execute twice?

With late acknowledgment, interruption before acknowledgment can trigger redelivery. An expired lease can also allow a successor while an earlier process continues. Tasks therefore need repeat-safe behavior backed by durable constraints and checks.

#### Q074 — Why is a Redis lease not an absolute lock?

It expires and can be lost while its process remains alive. Renewal and release must verify ownership. Stronger critical-operation guarantees may require fencing tokens validated by the durable authority.

#### Q075 — Why bound concurrency and prefetch?

Excess concurrency can saturate SQL pools, consume Meta quota and reserve too much work per worker. Prefetch and batch size should follow measured cost and duration. More workers without provider capacity increase failure rather than useful throughput.

#### Q076 — How do request limits work?

Admission uses seller and principal Redis buckets in fixed UTC minutes, with additional AI-route limits. Fixed windows permit bursts around boundaries. Missing Redis causes protected routes to fail closed rather than use inconsistent process-local counters.

#### Q077 — Do a healthy worker and empty queue prove synchronization?

No: nothing may have been published, routing may be wrong, or tasks may fail quickly. Look for consumption evidence and SQL outcomes with provenance and period. Probe tests must use the same task registration as the actual finalized worker.

#### Q078 — How do you recover from Redis loss?

Keep PostgreSQL authoritative and reconstruct only work justified by durable state. Lost counters and leases must not authorize another uncertain spend. Ambiguous external operations require reconciliation before repetition.

#### Q079 — What does an outbox solve, and is it implemented?

A transactional outbox commits business intent and a message for later publication in one local transaction. A relay subsequently publishes with appropriate deduplication. That complete guarantee is not established here; adding it would still not make Meta atomic with SQL.

#### Q080 — Why Celery rather than Temporal?

Celery fits Python tasks and periodic synchronization with simpler infrastructure. Temporal becomes relevant when durable workflow complexity justifies operational and migration cost. It would not replace authorization policy or external activity idempotency.

### Analytics and diagnosis

#### Q081 — How is profitability calculated?

Net revenue equals recognized delivered revenue minus return reversals; cost includes ads, counted deliveries times configured cost, and COGS. Contribution is the difference; delivered ROAS is net revenue divided by ad spend. Specify cohort, period and provenance.

#### Q082 — Does high ROAS guarantee profit?

No: it compares revenue with advertising spend only. COGS, delivery and returns can leave negative contribution despite high ROAS. Breakeven depends on product margin and costs rather than an arbitrary universal threshold.

#### Q083 — Why distinguish zero and null?

Zero is a known measurement; null can mean missing data or an undefined metric. Status, reason and unit explain the distinction. Replacing null with zero could make an unknown case appear profitable or unsuccessful.

#### Q084 — Why not sum hourly snapshots?

Meta observations can be cumulative for the same reporting day. Adding them repeatedly counts the same spend. Select the correct observation per day and handle commerce-cohort revisions separately.

#### Q085 — How do interaction, delivery and observation dates differ?

Interaction identifies the advertising cohort; delivery belongs to the order lifecycle; observation records when the source reported facts. One order can change between observations. Preserve these axes rather than treating each as a chart date.

#### Q086 — How do you handle timezones?

Analytics uses half-open UTC bounds. A Meta reporting day in another timezone cannot be precisely split from only a daily total. If sources cannot be aligned, cross-source metrics become unavailable with an explanation rather than an invented conversion.

#### Q087 — How do you avoid double-counting returns and refusals?

A return can reverse recognized revenue; pre-delivery refusal does not reverse nonexistent revenue. An actual original delivery remains a cost. Counter definitions must come from the Orders owner and retain their cohorts.

#### Q088 — Can you average campaign ROAS values?

An arithmetic average weights different spend amounts equally. With compatible scopes, compute total revenue divided by total spend. One paginated page does not necessarily provide seller-wide totals, so the frontend must not imply it does.

#### Q089 — Why require a minimum cohort size?

Rates based on very few events are unstable. Apply the rule to each rate’s eligible denominator, not a convenient overall counter. The configured minimum is a business safeguard rather than universal statistical significance.

#### Q090 — How do diagnosis and causal proof differ?

Diagnosis combines observations, hypotheses, references and caveats; several causes can explain the same change. Causal proof needs an appropriate experimental or observational method. The model cannot turn correlation into budget-change authorization.

### Frontend and assistant SSE

#### Q091 — Why did all pages appear identical?

The identity guard returned the same session state before rendering children when the platform host was absent. Route components were distinct. The correction adds route context and tests content and requests without inventing real login.

#### Q092 — How do you prevent seller A’s cache appearing for B?

Keys include relevant identity and parameters; authority changes invalidate the epoch, cancel reads and clear memory workspaces. Late responses and streams must check that epoch. Network cancellation alone is insufficient if response processing has already begun.

#### Q093 — Why both TypeScript and Zod?

TypeScript checks compiled usage but does not validate received JSON. Zod checks boundary contracts and supports an honest error state. Handle schema mismatch and unavailability explicitly rather than fabricate replacement data.

#### Q094 — Why POST SSE rather than WebSocket?

The need is an authenticated command followed by server events, not a permanent bidirectional channel. Fetch supports bearer, body and key; native EventSource does not represent this POST contract. WebSocket would add protocol and operational complexity without a demonstrated need.

#### Q095 — Why is a network chunk not an SSE event?

It can split a UTF-8 character, line or frame, or contain multiple events. The parser must decode incrementally, retain incomplete input and handle LF/CRLF and multiline data. Only then can it validate types, identifiers and payload.

#### Q096 — Does HTTP 200 mean assistant success?

No: it can confirm stream establishment followed by error and done FAILED. Business status and the durable receipt establish the operation outcome. The frontend must not display success merely because fetch received 200.

#### Q097 — What happens when a user closes the stream?

Listening stops; committed server work is not automatically canceled. The client retains the operation ID and consults the receipt if needed. Replaying with a new key can create another generation and additional cost.

#### Q098 — Why not optimistically activate a campaign?

The action can fail, remain uncertain or need reconciliation. Showing ACTIVE before evidence is misleading and financially unsafe. Show transitional state, preserve operation identity and reload authorized state rather than treating a click as an effect.

#### Q099 — What are the assistant’s four intents?

explain_campaign, inspect_metrics, list_recommendations and start_proposal. They route to authorized use cases using exact request bodies; some read data without an LLM call. None authorizes publication, approval or pause through plain text.

#### Q100 — What is an honest and accessible interface here?

It distinguishes empty, unknown, estimated, denied and unavailable data and shows units, period and freshness. States do not rely on color alone, and actions work by keyboard. Chart-equivalent tables and visible focus make information usable and defensible.

### Testing and operations

#### Q101 — What do different test levels prove?

A unit policy test proves a local case; real SQL tests check constraints and transactions; browser tests prove journeys in their environment. Simulated providers remain simulated even in E2E. Passing test counts are not global proof of security or readiness.

#### Q102 — How do you test a numeric policy?

Reference the named constant and check below, at and above the boundary using correct units. Cover relevant state, seller and execution path too. Copying approved literals into every test can conceal inconsistent configuration changes.

#### Q103 — Which crash scenarios are essential?

Remote success followed by response loss, remote success then commit failure, local commit then client acknowledgment loss, duplicate requests and worker redelivery. Check receipts, approval consumption and absence of unjustified effects. State which components are real or simulated.

#### Q104 — How do you test without spending money or changing ads?

Use disposable storage, isolated identity and gateway doubles confined to tests. Real local checks can verify SQL, HTTP and SSE without provider calls. Live integration remains blocked until prerequisites and authorization are satisfied.

#### Q105 — How do liveness and readiness differ?

Liveness establishes process response; readiness checks selected serving dependencies. Here SQL failure gives 503, while Redis can yield 200 with degraded/background-unavailable state. Protected admission still fails closed; no probe validates every provider.

#### Q106 — What belongs in logs, metrics and traces?

Logs retain safe structured events and codes; metrics aggregate volume, duration and failures; traces connect request boundaries. Tokens, raw prompts and high-cardinality identifiers do not belong in labels. Request IDs support investigation without exposing payloads.

#### Q107 — How do you handle a reconciliation backlog?

Inspect age, scope, provider cause and durable state, then verify that the scanner is actually scheduled. Authorized containment must preserve evidence. Bulk-retrying unknown writes merely to empty a queue would be unsafe.

#### Q108 — Is a Docker volume a backup?

No: deletion, corruption or host loss can destroy it. Backups need protection and verified restoration to an independent target with available keys. Local SQL restore alone does not prove managed PITR or full-service recovery.

#### Q109 — Can you explain RTO and RPO using this project?

RTO bounds restoration time; RPO bounds acceptable time-based data loss. Approved objectives are 60 and 15 minutes respectively, not already guaranteed outcomes. Measure restore, keys, migrations, services and reconciliation of Meta effects after the restored point.

#### Q110 — How do you release and roll back without overclaiming?

The selected policy uses a Docker host, protected GitHub environments and manual promotion of identical digests after staging and review. Require paired frontend/backend artifacts, compatible schema, smoke tests and an accepted rollback procedure. YAML files and an incomplete script do not prove deployment.

### Difficult jury and system-design questions

#### Q111 — How would you size for ten times more users?

Measure per-journey load and dominant dependencies before choosing architecture. Bound concurrency, SQL pools and provider quota, then measure queues, latency and errors. Approximate connections as processes times pool plus overflow, leaving migration and operational headroom.

#### Q112 — When would you move to microservices?

When measured scaling, ownership or failure-isolation needs justify the cost. Define contracts, owned data, observability and event consistency. A high container count or aesthetic preference is insufficient.

#### Q113 — How do you discuss CAP without misleading generalities?

Identify the partition and operation first: financial admission may refuse progress without its authority, while a report can expose explicitly stale observations. Local SQL consistency differs from projection freshness. One label for the whole application hides these trade-offs.

#### Q114 — Which concrete bug can you explain deeply?

Replacing a dataclass reset init=False approval-consumption fields. Explain why reconstruction omitted them, the explicit preservation and SQL-committed replay regression. The potential consequence was decision reuse after a remote effect.

#### Q115 — What is missing for every feature to work?

Real contracts and access for identity, commerce, Meta/OAuth/vault and AI, followed by acceptance of remaining safeguards. Some dependencies need composition code, not merely variables. State each blocker’s owner, required evidence and retest command.

#### Q116 — Why NO-GO when many tests pass?

Tests verify defined scopes and do not erase missing financial guarantees or unaccepted providers. Production readiness combines security, integrations, operations and human release approval. Exact limitations are more defensible than calling a green local prototype production-ready.

#### Q117 — How would you prioritize the next weeks?

Start with financial guarantees and isolation, then owned integrations and review contracts, scheduled reconciliation and operational acceptance. Follow with scans, reproducible artifacts and real browser journeys. Tie priorities to risk, owner and closure evidence without inventing provider lead times.

#### Q118 — How can you persuade a jury without live Meta?

Show a safe labeled journey, architecture, exact calculation and a failure scenario with durable evidence. Separate simulation from actual processes and explain missing external access. An honest reproducible demonstration is stronger than improvised paid activation.

#### Q119 — Which answers must you avoid?

Avoid claiming guaranteed exactly-once behavior, full MCP compliance, native durable human suspension, atomic accounting for every cost, or production readiness without evidence. Replace slogans with actual mechanisms, boundaries and remaining work. Never invent personal contributions or commercial gains.

#### Q120 — What should you do when you do not know?

State what you know, what remains unverified and how to resolve it through source, schema, tests or measurement. Label hypotheses and explain their risk. Recognizing an unknown and knowing how to investigate demonstrates more engineering than invented certainty.

## 33. Defense exercises and self-assessment

1. Draw generation and label authority, trust and cost at every boundary.
2. Draw publication and mark each commit and external dispatch.
3. Simulate concurrent generations sharing remaining allowance and design atomic reservation.
4. Simulate remote success/final commit failure, then recovery to an earlier database point: what evidence is missing?
5. Calculate net revenue/contribution/ROAS, then repeat with unknown COGS and incompatible reporting timezone.
6. Trace SSE split inside UTF-8 and a late response after seller switch.
7. Diagnose an empty queue, healthy worker and absent SQL observation.
8. Explain compatible rollback without deleting evidence or replaying unknown writes.

Can you identify the fact owner, file, invariant, failure, test and limitation? Revisit the section when one is missing. A precise limitation is better than an invented guarantee.

## 34. Reading and resources

Read context/constants → domain → startup → identity → one draft through SQL → commerce context → graph/LLM → gateway/vault → approval/publication → recovery → workers/analytics → SSE/frontend → security/delivery. The detailed [reading guide](PARCOURS_LECTURE_PROJET_FR.md) includes identified videos; its explanations are French.

Technical references: [LangGraph](https://docs.langchain.com/oss/python/langgraph/graph-api), [persistence](https://docs.langchain.com/oss/python/langgraph/persistence), [SQLAlchemy](https://docs.sqlalchemy.org/en/20/), [Celery](https://docs.celeryq.dev/en/stable/getting-started/first-steps-with-celery.html). These do not change project versions.

### Code walkthrough: open the right file

| Topic | First file, then second | Question to resolve in code |
|---|---|---|
| Business and limits | [PROJECT_CONTEXT.md](../PROJECT_CONTEXT.md) → [BUSINESS_CONSTANTS.md](../BUSINESS_CONSTANTS.md) | Which rules are approved and who owns the data? |
| Domain | [entities.py](../src/marketing_ai/domain/advertising/entities.py) → [policies.py](../src/marketing_ai/domain/advertising/policies.py) | Which states and invariants exist independently of HTTP and SQL? |
| Composition | [main.py](../src/marketing_ai/main.py) → [integrations.py](../src/marketing_ai/runtime/integrations.py) | Who constructs dependencies and who closes them? |
| Configuration | [config.py](../src/marketing_ai/core/config.py) → [bootstrap.py](../scripts/docker/bootstrap.py) | Why can the same value fail through different settings sources? |
| Authority | [security.py](../src/marketing_ai/core/security.py) → [authorization.py](../src/marketing_ai/application/identity/authorization.py) | Where do principal and ownership checks become mandatory? |
| HTTP | [router.py](../src/marketing_ai/api/v1/router.py) → [error_handlers.py](../src/marketing_ai/api/error_handlers.py) | Which routes are actually registered and which codes are returned? |
| SQL sessions | [session.py](../src/marketing_ai/infrastructure/database/session.py) → [schema.md](database/schema.md) | Who owns transactions and which constraints persist? |
| Context | [product_context.py](../src/marketing_ai/application/context/product_context.py) → [reference_validation.py](../src/marketing_ai/application/proposals/reference_validation.py) | Which references and facts are authorized? |
| Graph | [campaign_creation.py](../src/marketing_ai/ai/graphs/campaign_creation.py) → [strategy.py](../src/marketing_ai/ai/nodes/strategy.py) | Where does execution branch, incur cost and terminate? |
| LLM | [provider.py](../src/marketing_ai/infrastructure/llm/provider.py) → [openai_transport.py](../src/marketing_ai/infrastructure/llm/openai_transport.py) | Which contract is provider-independent and what HTTP actually occurs? |
| Meta and secrets | [mcp_client.py](../src/marketing_ai/infrastructure/integrations/meta/mcp_client.py) → [token_vault.py](../src/marketing_ai/infrastructure/crypto/token_vault.py) | What message crosses the bridge and where does its token come from? |
| Approval | [request_approval.py](../src/marketing_ai/application/proposals/request_approval.py) → [decide_approval.py](../src/marketing_ai/application/proposals/decide_approval.py) | Which material and authority does the decision bind? |
| External effect | [publish.py](../src/marketing_ai/application/campaigns/publish.py) → [reconcile.py](../src/marketing_ai/application/campaigns/reconcile.py) | Which commits surround dispatch and how is uncertainty retained? |
| Execution persistence | [executions.py](../src/marketing_ai/infrastructure/database/repositories/executions.py) → [idempotency.py](../src/marketing_ai/infrastructure/database/repositories/idempotency.py) | How are concurrency, key and receipt arbitrated? |
| Workers | [celery_app.py](../src/marketing_ai/workers/celery_app.py) → [campaign_sync.py](../src/marketing_ai/workers/campaign_sync.py) | Which tasks are registered, scheduled and actually executed? |
| Calculations | [profitability.py](../src/marketing_ai/application/analytics/profitability.py) → [commerce.py](../src/marketing_ai/application/analytics/commerce.py) | Which facts, denominators and versions produce a metric? |
| Diagnosis | [campaign_analysis.py](../src/marketing_ai/ai/graphs/campaign_analysis.py) → [analyze_campaign.py](../src/marketing_ai/application/recommendations/analyze_campaign.py) | Which evidence and admission bound advice? |
| Assistant | [send_message.py](../src/marketing_ai/application/assistant/send_message.py) → [assistant.py](../src/marketing_ai/api/v1/assistant.py) | Where are SQL receipt, events and business outcome? |
| Browser identity | [host.ts](../frontend/src/features/auth/host.ts) → [store.ts](../frontend/src/features/auth/store.ts) | How is a previous seller’s response invalidated? |
| UI routes and network | [App.tsx](../frontend/src/app/App.tsx) → [client.ts](../frontend/src/shared/api/client.ts) | Which component and request correspond to each route? |
| Browser stream | [sse.ts](../frontend/src/features/assistant/sse.ts) → [sse.test.ts](../frontend/src/features/assistant/sse.test.ts) | How are split characters and EOF handled? |
| Delivery | [Dockerfile](../Dockerfile) → [deployment.md](deployment/deployment.md) | Which artifact was tested and who authorizes promotion? |

### Compact glossary of concepts to explain

| Concept | Meaning in this project |
|---|---|
| Invariant | A property that must hold across authorized transitions. |
| Port / adapter | Stable contract / implementation translating an external technology. |
| Principal / tenant | Verified identity / seller scope owning a resource. |
| Snapshot / provenance | Observed or frozen material / origin, time and version of facts. |
| Idempotency / replay | Controlled repeat effects / returning an outcome bound to the same intent. |
| Reconciliation | Observing and comparing local intent with remote effect. |
| Lease / fencing | Temporary coordination right / authority rejection of a stale holder. |
| Optimistic version / row lock | Rejecting stale versions / serializing a SQL critical section. |
| Outbox / eventual consistency | Transactional message intent / delayed convergence of observations. |
| Grounding / hallucination | Binding to verifiable facts / unsupported or invented assertion. |
| Checkpoint / receipt | Engine resume state / durable business operation record; they are not equivalent. |
| Cohort / attribution | Defined population / rule assigning facts to an interaction or campaign. |
| RTO / RPO | Recovery-time objective / maximum time-based data-loss objective. |
| Digest / encryption | Comparison fingerprint / key-based confidentiality protection. |
| SLO / evidence | Accepted measurable objective / actual observation in a dated scope. |
| Backpressure / cardinality | Admission regulation against capacity / number of distinct metric-label series. |

### Seven preparation sessions

| Session | Concrete work | Expected result |
|---|---|---|
| 1 | Business, scope, architecture, Q001–Q020 | Two-minute pitch and trust-boundary drawing |
| 2 | Identity, schema, transactions, Q021–Q040 | Trace a foreign UUID and a SQL race |
| 3 | Graph, LLM, MCP, OAuth, Q041–Q060 | Distinguish protocol, bridge and authority |
| 4 | Approval, publication, recovery, workers, Q061–Q080 | Explain each commit and ambiguous timeout |
| 5 | Calculations, diagnosis, UI, SSE, Q081–Q100 | Manual calculation and EOF recovery |
| 6 | Tests, incidents, delivery, Q101–Q120 | One evidence pointer per guarantee and one limitation per topic |
| 7 | Recorded defense and questions without notes | Personal answers, concise first and deeper on request |

For a ten-minute defense: problem/users (1 min), safe demonstration (2 min), architecture (2 min), financial decision/failure (2 min), profitability (1 min), evidence/limitations/next work (2 min). This is a study template rather than a jury requirement. Keep diagrams locally so explanation does not depend on connectivity.

## 35. Corpus index and traceability

This inventories the initial corpus, not a claim every historical verdict remains current. Recent validations and actual code take precedence. The two new handbooks are excluded from the initial count.

### Cross-cutting guides and manual procedures (7)

- [GUIDE_ENTRETIEN_SOUTENANCE_FR.md](GUIDE_ENTRETIEN_SOUTENANCE_FR.md) — Préparer son entretien et sa soutenance — Maroc Affiliate AI Marketing Assistant.
- [MANUAL_SETUP_CHECKLIST.md](MANUAL_SETUP_CHECKLIST.md) — Checklist manuelle — démarrage et intégrations.
- [PARCOURS_LECTURE_PROJET_FR.md](PARCOURS_LECTURE_PROJET_FR.md) — Comprendre le projet en profondeur : ordre de lecture et vidéos.
- [docker-development.md](docker-development.md) — Start the backend with one command.
- [manual-backend-curl.md](manual-backend-curl.md) — Real backend verification with curl.
- [manual-integrations.md](manual-integrations.md) — What you must supply manually.
- [manual-live-setup.md](manual-live-setup.md) — Set up the complete real backend, step by step.

### Architecture decisions (7)

- [adr/ADR-001-modular-monolith.md](adr/ADR-001-modular-monolith.md) — ADR-001: Start with a FastAPI modular monolith.
- [adr/ADR-002-postgresql.md](adr/ADR-002-postgresql.md) — ADR-002: PostgreSQL is the local authoritative store.
- [adr/ADR-003-langgraph-state-machine.md](adr/ADR-003-langgraph-state-machine.md) — ADR-003: Use LangGraph as a controlled state machine.
- [adr/ADR-004-celery-before-temporal.md](adr/ADR-004-celery-before-temporal.md) — ADR-004: Use Celery and Redis before considering Temporal.
- [adr/ADR-005-meta-gateway-abstraction.md](adr/ADR-005-meta-gateway-abstraction.md) — ADR-005: Hide Meta and MCP transport details behind MetaAdsGateway.
- [adr/ADR-006-human-approval.md](adr/ADR-006-human-approval.md) — ADR-006: Require exact-payload human approval for external mutations.
- [adr/ADR-007-no-vector-db-mvp.md](adr/ADR-007-no-vector-db-mvp.md) — ADR-007: Do not add RAG or a vector database to the MVP.

### AI governance (3)

- [ai/evaluation.md](ai/evaluation.md) — AI evaluation and acceptance.
- [ai/prompt-management.md](ai/prompt-management.md) — AI prompt management.
- [ai/tool-permissions.md](ai/tool-permissions.md) — AI tool permissions and human authority.

### API contracts (1)

- [api/conventions.md](api/conventions.md) — API conventions.

### Architecture, domain and historical validations (22)

- [architecture/campaign-state-machine.md](architecture/campaign-state-machine.md) — Campaign state machine.
- [architecture/domain-glossary.md](architecture/domain-glossary.md) — Domain glossary.
- [architecture/non-functional-requirements.md](architecture/non-functional-requirements.md) — Non-functional requirements.
- [architecture/overview.md](architecture/overview.md) — Architecture and requirements.
- [architecture/p00-validation.md](architecture/p00-validation.md) — P00 testing and validation.
- [architecture/p01-validation.md](architecture/p01-validation.md) — P01 testing and validation.
- [architecture/p02-validation.md](architecture/p02-validation.md) — P02 testing and validation.
- [architecture/p03-validation.md](architecture/p03-validation.md) — P03 testing and validation.
- [architecture/p04-validation.md](architecture/p04-validation.md) — P04 testing and validation.
- [architecture/p15-validation.md](architecture/p15-validation.md) — P15 testing and validation — 2026-10-02.
- [architecture/p16-orders-analytics-contract.md](architecture/p16-orders-analytics-contract.md) — P16 Orders aggregate contract.
- [architecture/p16-validation.md](architecture/p16-validation.md) — P16 validation — commerce-aware profitability analytics.
- [architecture/p17-validation.md](architecture/p17-validation.md) — p17-validation.
- [architecture/p18-validation.md](architecture/p18-validation.md) — p18-validation.
- [architecture/p19-validation.md](architecture/p19-validation.md) — p19-validation.
- [architecture/p20-validation.md](architecture/p20-validation.md) — P20 testing and validation review.
- [architecture/p21-validation.md](architecture/p21-validation.md) — P21 validation checkpoint.
- [architecture/p22-validation.md](architecture/p22-validation.md) — P22 delivery testing and validation.
- [architecture/p23-validation.md](architecture/p23-validation.md) — P23 — Recovery validation record.
- [architecture/production-readiness.md](architecture/production-readiness.md) — Production readiness and developer handoff.
- [architecture/profitability.md](architecture/profitability.md) — Commerce-aware profitability.
- [architecture/request-lifecycles.md](architecture/request-lifecycles.md) — Request lifecycles and implemented state.

### SQL schema (1)

- [database/schema.md](database/schema.md) — PostgreSQL schema and persistence.

### Delivery and migrations (3)

- [deployment/deployment.md](deployment/deployment.md) — Delivery contract: Docker host and protected GitHub environments.
- [deployment/migrations.md](deployment/migrations.md) — Backward-compatible database release strategy.
- [deployment/rollback.md](deployment/rollback.md) — Application-image rollback without automatic database downgrade.

### Frontend specifications and direction (3)

- [frontend/Maroc_Affiliate_Frontend_5_Prompts_Reviewed.md](frontend/Maroc_Affiliate_Frontend_5_Prompts_Reviewed.md) — Maroc Affiliate frontend — five implementation prompts matched to the backend.
- [frontend/creative-design-direction.md](frontend/creative-design-direction.md) — Atlas Studio — creative direction for Maroc Affiliate.
- [frontend/frontend-prompt-review.md](frontend/frontend-prompt-review.md) — Review of the five frontend prompts.

### Learning chapters (33)

- [learning/DOCKER-local-stack-and-live-setup.md](learning/DOCKER-local-stack-and-live-setup.md) — Learning: Docker startup and real integration readiness.
- [learning/F02-proposals-approvals-publication.md](learning/F02-proposals-approvals-publication.md) — F02 learning guide — proposals, exact review, approvals and gated publication.
- [learning/F03-campaigns-analytics-diagnosis.md](learning/F03-campaigns-analytics-diagnosis.md) — F03 learning guide — campaigns, truthful analytics and advisory diagnosis.
- [learning/F04-assistant-notifications-admin.md](learning/F04-assistant-notifications-admin.md) — F04 learning guide — assistant, notifications and restricted administration.
- [learning/F05-browser-acceptance-static-deployment.md](learning/F05-browser-acceptance-static-deployment.md) — F05 learning guide — browser acceptance, static delivery and honest PFE evidence.
- [learning/MANUAL_WALKTHROUGH.md](learning/MANUAL_WALKTHROUGH.md) — Real Manual Walkthrough — From Docker to an Observed Campaign.
- [learning/P00-architecture-requirements.md](learning/P00-architecture-requirements.md) — P00 — Architecture, Requirements, Glossary, and Decisions.
- [learning/P01-project-foundation.md](learning/P01-project-foundation.md) — P01 — Repository Foundation and Python Quality Toolchain.
- [learning/P02-configuration-logging-errors.md](learning/P02-configuration-logging-errors.md) — P02 — Configuration, Logging, Request Context, Errors and Health.
- [learning/P03-postgresql-persistence.md](learning/P03-postgresql-persistence.md) — P03 — PostgreSQL Persistence Foundation.
- [learning/P04-identity-tenant-authorization.md](learning/P04-identity-tenant-authorization.md) — P04 — Identity, Seller Scope, and Authorization.
- [learning/P05-advertising-domain.md](learning/P05-advertising-domain.md) — P05 — Advertising Domain Model, Policies, and Campaign Lifecycle.
- [learning/P06-read-only-core-adapters.md](learning/P06-read-only-core-adapters.md) — P06 — Read-Only Core-Service Adapters and Product Context.
- [learning/P07-meta-connection-lifecycle.md](learning/P07-meta-connection-lifecycle.md) — P07 — Meta connections, OAuth state, and protected credentials.
- [learning/P08-meta-read-gateway.md](learning/P08-meta-read-gateway.md) — P08 — The Meta gateway, typed reads, and integration contracts.
- [learning/P09-campaign-proposals.md](learning/P09-campaign-proposals.md) — P09 — Campaign drafts, REST APIs, and creation idempotency.
- [learning/P10-ai-campaign-proposals.md](learning/P10-ai-campaign-proposals.md) — P10 — Bounded LangGraph proposals and structured AI output.
- [learning/P11-exact-payload-approvals.md](learning/P11-exact-payload-approvals.md) — P11 — Human decisions, payload hashes, and versioned approval.
- [learning/P12-idempotent-campaign-publication.md](learning/P12-idempotent-campaign-publication.md) — P12 — Durable execution and idempotent paused publication.
- [learning/P13-external-mutation-reconciliation.md](learning/P13-external-mutation-reconciliation.md) — P13 — Recovering Uncertain Meta Mutations.
- [learning/P14-campaign-management-api.md](learning/P14-campaign-management-api.md) — P14 — Seller Campaign Views, Pause, and Resume.
- [learning/P15-background-performance-sync.md](learning/P15-background-performance-sync.md) — P15 — Redis, Celery, and scheduled performance synchronization.
- [learning/P16-commerce-profitability-analytics.md](learning/P16-commerce-profitability-analytics.md) — P16 — Performance snapshots and commerce-aware profitability analytics.
- [learning/P17-campaign-diagnosis-recommendations.md](learning/P17-campaign-diagnosis-recommendations.md) — P17 — AI campaign diagnosis and evidence-based recommendations.
- [learning/P18-assistant-threads-sse.md](learning/P18-assistant-threads-sse.md) — P18 — Seller Assistant Threads and SSE.
- [learning/P19-audit-admin-notifications.md](learning/P19-audit-admin-notifications.md) — P19 — Immutable Audit, Emergency Write Control and Dashboard Notifications.
- [learning/P20-security-hardening.md](learning/P20-security-hardening.md) — P20 — HTTP Security Hardening and Supply Chain Checks.
- [learning/P21-observability.md](learning/P21-observability.md) — P21 — Tracing, operational metrics, scrubbed errors and actionable alerts.
- [learning/P22-production-delivery.md](learning/P22-production-delivery.md) — P22 — Docker-host delivery, verified promotion, migrations and rollback.
- [learning/P23-backup-restore-recovery.md](learning/P23-backup-restore-recovery.md) — P23 — Backups, real restore verification and safe recovery.
- [learning/PROJECT_GUIDE.md](learning/PROJECT_GUIDE.md) — Understanding the Maroc Affiliate AI Marketing Assistant.
- [learning/PROMPT_ROADMAP.md](learning/PROMPT_ROADMAP.md) — Reading the Remaining Prompts and Whole-System Gates.
- [learning/README.md](learning/README.md) — Learning Documentation — P00 to P23 and the Full Project Roadmap.

### QA and historical traceability (5)

- [qa/BACKEND_CURL_GUIDE_VALIDATION.md](qa/BACKEND_CURL_GUIDE_VALIDATION.md) — Live validation of the backend curl guide.
- [qa/DOCKER_LOCAL_VALIDATION.md](qa/DOCKER_LOCAL_VALIDATION.md) — Docker local validation — 2026-10-11.
- [qa/P00_P21_BACKEND_MANUAL_CHECKLIST.md](qa/P00_P21_BACKEND_MANUAL_CHECKLIST.md) — P00–P21 real backend manual checklist.
- [qa/P00_P21_BACKEND_VALIDATION_REPORT.md](qa/P00_P21_BACKEND_VALIDATION_REPORT.md) — P00–P21 backend validation.
- [qa/P00_P21_TRACEABILITY_MATRIX.md](qa/P00_P21_TRACEABILITY_MATRIX.md) — P00–P21 requirement traceability.

### Incident runbooks (7)

- [runbooks/alert-response.md](runbooks/alert-response.md) — P21 alert response.
- [runbooks/database-backup.md](runbooks/database-backup.md) — PostgreSQL backups and retention.
- [runbooks/database-restore.md](runbooks/database-restore.md) — PostgreSQL restore verification and incident recovery.
- [runbooks/incident-index.md](runbooks/incident-index.md) — Incident response index.
- [runbooks/meta-ambiguous-write.md](runbooks/meta-ambiguous-write.md) — Meta ambiguous-write recovery.
- [runbooks/meta-outage.md](runbooks/meta-outage.md) — Meta outage, degradation and recovery.
- [runbooks/redis-loss.md](runbooks/redis-loss.md) — Redis loss and rebuilding ephemeral work.

### Security (2)

- [security/security-controls.md](security/security-controls.md) — P20 security controls and operating checks.
- [security/threat-model.md](security/threat-model.md) — P20 threat model.

### Current audit and evidence (11)

- [verification/API_CONTRACT_MATRIX.md](verification/API_CONTRACT_MATRIX.md) — API / frontend traceability matrix.
- [verification/AUDIT_CHANGES.md](verification/AUDIT_CHANGES.md) — Audit changes and manual reproduction.
- [verification/BACKEND_TEST_RESULTS.md](verification/BACKEND_TEST_RESULTS.md) — Backend validation results.
- [verification/CONTINUATION_HANDOFF.md](verification/CONTINUATION_HANDOFF.md) — Continuation handoff — Maroc Affiliate AI Marketing Assistant.
- [verification/FRONTEND_TEST_RESULTS.md](verification/FRONTEND_TEST_RESULTS.md) — Frontend validation results.
- [verification/PRODUCTION_GAPS.md](verification/PRODUCTION_GAPS.md) — Prioritized defects and required contracts.
- [verification/PRODUCTION_READINESS_REPORT.md](verification/PRODUCTION_READINESS_REPORT.md) — Full-stack verification — current release decision.
- [verification/REAL_INTEGRATION_RESULTS.md](verification/REAL_INTEGRATION_RESULTS.md) — Real integration versus test evidence.
- [verification/RELEASE_AND_ROLLBACK_PLAN.md](verification/RELEASE_AND_ROLLBACK_PLAN.md) — Release and rollback proposal — not executable approval.
- [verification/ROUTE_AUDIT.md](verification/ROUTE_AUDIT.md) — Frontend route audit.
- [verification/SECURITY_AND_OPERATIONS.md](verification/SECURITY_AND_OPERATIONS.md) — Security and operational acceptance.
