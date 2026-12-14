# Project Understanding Document — Maroc Affiliate AI Marketing Assistant

Phase 1 analysis for the English engineering internship report, prepared on 24 October 2026.

The supplied report prompt requires stopping after Phase 1. This document is an implementation analysis and report plan. No LaTeX, Eraser DSL, exported diagram or report PDF is generated. Phase 2 requires the user's explicit instruction: **START REPORT GENERATION**.

## Contents

- [Inspection method and boundaries](#inspection-method-and-boundaries)
- [A. Project overview](#a-project-overview)
- [B. Technology stack](#b-technology-stack)
- [C. Architecture analysis](#c-architecture-analysis)
- [D. Detailed functional workflows](#d-detailed-functional-workflows)
- [E. Source code structure](#e-source-code-structure)
- [F. Database design](#f-database-design)
- [G. Security and reliability](#g-security-and-reliability)
- [H. Architectural decisions](#h-architectural-decisions)
- [I. Evidence and implementation status](#i-evidence-and-implementation-status)
- [J. Missing information](#j-missing-information)
- [K. Proposed report outline](#k-proposed-report-outline)
- [L. Eraser diagram plan](#l-eraser-diagram-plan)
- [M. Verification performed](#m-verification-performed)
- [N. Source evidence register](#n-source-evidence-register)
- [O. Registered public HTTP surface](#o-registered-public-http-surface)
- [Phase 1 handoff](#phase-1-handoff)

## Inspection method and boundaries

The actual repository is `/home/oussama/Documents/marketing_ai`; the declared workspace `/home/oussama/Documents/internship` does not exist. No applicable AGENTS.md was found in the repository or inspected ancestor paths. Git reports base revision `caef04c` on `main`, with extensive existing modifications/untracked files. That revision does not reproduce the working tree. Existing work was preserved; the [inspection manifest](INSPECTION_MANIFEST.json) records input hashes.

The supplied Downloads/PROJECT_CONTEXT.md matches the repository [context](../../PROJECT_CONTEXT.md). The supplied Maroc_Affiliate_Prompt_System_v2.md provides requirements P00–P24 and optional P25–P28. These express intent, not proof of completion or instructions to implement more phases now. The attached internship-report master prompt supplies the active request and Phase 1 stop condition.

The recursive content inventory covered **624 relevant text files**, including **315 Python files structurally parsed without syntax errors** and **123 Markdown documents** across repository/frontend documentation. Every inventoried file was opened programmatically for hashing and applicable structural extraction. Selected implementation passages and complete shorter modules were then manually inspected to trace the workflows below. **This does not claim manual line-by-line review of all 624 files.** Historical matrices and generated contracts were inventoried/selectively queried rather than accepted wholesale.

Private .env, generated secrets, dependency trees, caches, build outputs, binary assets and archived evidence payload collections were excluded from the recursive scan. Existing evidence reports were inspected separately and remain dated evidence. No real provider request, paid generation, advertising mutation, global-control change, existing-stack reset or deployment was performed.

Four questions remain separate: specified, source-implemented/registered, tested in an identified environment, and accepted with real providers. **Implemented** describes scoped code behavior; **partial** identifies missing contracts/composition/guarantees; **planned** means intent without verified code; **unverified** means operational evidence is absent. Implemented code can have an unverified real integration. The [20 October audit](../verification/PRODUCTION_READINESS_REPORT.md) records **production NO-GO**; this analysis does not overturn it.

## A. Project overview

### A.1 Problem and objectives

The subsystem helps sellers prepare Meta advertisements using products, stock, orders and creatives owned by the existing Maroc Affiliate platform. Preparation involves authorized references, eligible stock/margin, compliant budgets and explicit financial authority, rather than copy generation alone.

Cash-on-delivery makes advertising conversions incomplete business outcomes. Orders can be canceled, refused or returned; delivered revenue can later be reversed. Reports must distinguish platform-reported purchases, recognized revenue, delivery costs, COGS and contribution. Lifecycle counters need not be mutually exclusive.

The intended benefit is coherent preparation, controlled publication and interpretable reporting. No measured time saving, revenue uplift, conversion improvement or adoption is established. Those are hypotheses for later user/operational evaluation.

### A.2 Users and scope

| Actor | Responsibility | Authority boundary |
|---|---|---|
| Advertising viewer | Read campaigns, reports, advice and notifications | ads.read and seller scope |
| Advertising manager | Prepare proposals and request operations | ads.manage plus applicable read rights and ownership |
| Approver | Explicitly approve/reject exact material | ads.approve; no foreign-resource authority |
| Seller advertising administrator | Grouping of seller permissions | Does not establish platform-wide authority |
| Platform administrator | Inspect/change global write control | Platform-admin claim AND ads.admin |
| Platform/service owners | Supply real identity, commerce, credentials and acceptance | External dependencies, not invented local application users |

The intended journey is authorized selection → structured proposal → deterministic validation → human decision → paused publication → controlled management → synchronized observations → diagnosis. The assistant exposes selected existing capabilities. The backend consumes platform identity; it does not supply a new public login or seller registry.

Substantial backend/frontend code exists, but real-provider composition and financial/security/delivery gates remain incomplete. Describe an **implemented modular subsystem with tested local components and incomplete live acceptance**, not a fully integrated production deployment.

MVP amounts are integer MAD centimes with no FX conversion. RAG/vector databases, Temporal, Kafka, Kubernetes, additional ad channels and autonomous recommendation execution are not established MVP implementations. Optional P25–P28 remain future scope.

### A.3 Internship/company context

Documents identify the platform/project but not the host company's legal identity, founding date, employee count, location, organization chart or internship dates/supervisors. Branding and inferred account names cannot fill academic facts. These inputs remain required for the report.

## B. Technology stack

Versions describe repository declarations, not latest public releases. Exact backend resolutions belong to uv.lock and frontend resolutions to package-lock.json.

| Technology | Responsibility | Evidence / qualification |
|---|---|---|
| Python 3.14 / uv | Backend, jobs and locked packaging | [pyproject.toml](../../pyproject.toml), [uv.lock](../../uv.lock) |
| FastAPI / Uvicorn | ASGI REST, dependencies, OpenAPI and SSE | [main.py](../../src/marketing_ai/main.py), API router |
| Pydantic 2 / pydantic-settings | Schemas and typed configuration | [config.py](../../src/marketing_ai/core/config.py), api/schemas |
| SQLAlchemy 2 async / psycopg | Scoped repositories and PostgreSQL sessions | [session.py](../../src/marketing_ai/infrastructure/database/session.py) |
| PostgreSQL 17 local container | Durable decisions, executions and observations | [local Compose](../../docker-compose.local.yml), models/migrations |
| Alembic | Schema evolution, constraints and triggers | [migration environment](../../migrations/env.py) |
| Redis 7.4 local container | Broker, shared admission, quotas and leases | Local Compose and Redis infrastructure |
| Celery / Beat | Workers and periodic synchronization/retention | [celery_app.py](../../src/marketing_ai/workers/celery_app.py) |
| LangGraph 1.x | Bounded generation/diagnosis state graphs | [creation graph](../../src/marketing_ai/ai/graphs/campaign_creation.py) |
| httpx2 | Async HTTP to commerce, bridge and model | [runtime composition](../../src/marketing_ai/runtime/integrations.py); actual dependency is httpx2 |
| OpenAI HTTP transport | Configured model behind provider abstraction | [openai_transport.py](../../src/marketing_ai/infrastructure/llm/openai_transport.py); real key/model/tariff acceptance absent |
| MetaAdsGateway / HTTP bridge | Accounts, insights, paused creation, actions and lookup | [gateway.py](../../src/marketing_ai/infrastructure/integrations/meta/gateway.py), MCP-named client |
| OpenTelemetry / Prometheus / Sentry | Traces, measurements and scrubbed errors | [telemetry.py](../../src/marketing_ai/core/telemetry.py), observability modules |
| Grafana material | Dashboard definitions/documentation | [monitoring README](../../monitoring/grafana/README.md); operational acceptance unverified |
| Node 22 / npm 10.9.4 | Frontend toolchain and locked install | [frontend/package.json](../../frontend/package.json) |
| React 19 / TypeScript / Router | Feature UI, typed state and navigation | [App.tsx](../../frontend/src/app/App.tsx) |
| TanStack Query / Zod | Read lifecycle/cache and runtime JSON validation | [runtime.ts](../../frontend/src/app/runtime.ts), feature contracts |
| React Hook Form / Radix / Tailwind / Lucide | Forms, dialogs, styling and icons | Manifest and feature components |
| Fraunces / Manrope | Atlas Studio typography | Frontend dependencies and local assets |
| pytest / Ruff / mypy | Backend behavior, lint/format and strict types | pyproject and tests |
| Vitest / Testing Library / MSW | Isolated UI and HTTP fixtures | Frontend manifest and src/test |
| Playwright / axe | Built-browser navigation/accessibility | [acceptance.spec.ts](../../frontend/tests/acceptance.spec.ts) |
| Docker / Compose / Nginx | Packaging, process topology, static hosting and proxy | Root/frontend Dockerfiles and deployment files |
| GitHub Actions | Declared CI and protected promotion | [ci.yml](../../.github/workflows/ci.yml); referenced tools are missing |

## C. Architecture analysis

### C.1 Implemented style

The backend is a modular monolith containing presentation, application, domain and infrastructure modules. API, worker and scheduler are separate processes of the same application release, not independently owned microservices. Identity, Catalog, Inventory, Orders and Content Hub remain external platform contexts.

The intended direction is Presentation → Application → Domain, with infrastructure implementing contracts. Actual route modules construct concrete repositories/graphs and some application/graph modules import infrastructure-owned contracts. Describe a ports-and-adapters-influenced layered design with remaining coupling, not perfectly enforced clean architecture.

### C.2 Communication and trust boundaries

| Boundary | Protocol/mechanism | Meaning |
|---|---|---|
| Host → browser | Versioned JavaScript identity/selectors | Actual consistent session/token pair supplied by platform |
| Browser → API | Bearer JSON REST and authenticated POST SSE | Server independently checks capability and ownership |
| API/worker → SQL | Async SQLAlchemy/psycopg | Local durable transactions |
| API/worker → Redis | Commands and atomic Lua admission | Ephemeral shared coordination |
| Beat → Redis → worker | JSON Celery messages | Dispatch, delivery and completion differ |
| Context → commerce | Narrow read-only HTTP | Required facts and seller/reference correspondence |
| Graph → provider | Bounded structured generation over HTTP | Probabilistic output without financial authority |
| Use case → Meta gateway → bridge | Typed operation then tool/arguments HTTP | Protected credential resolution and uncertain outcomes |
| Components → telemetry | Controlled events, traces and metrics | Investigation support, not business authority |

create_app constructs the API; lifespan owns clients, pools, conditional integration composition and cleanup. Environment values cannot create an absent KMS, host login or compatible bridge implementation. Browser/host, identity verifier, SQL, commerce adapters, vault, bridge and billed provider are distinct trust boundaries. A valid UUID is not ownership; a role is not authority over every Meta account; internal descriptions remain untrusted prompt content.

### C.3 Consistency

Selected decisions and deduplication are coordinated within local SQL transactions. Analytics is an eventually updated projection and must expose time, coverage and provenance. Redis leases reduce overlap rather than guarantee exactly-once work.

Publication persists intent before remote dispatch. SQL rollback cannot undo Meta and missing responses cannot prove absence of effect. Unknown results require observation/reconciliation. A complete transactional outbox and a periodically composed publication reconciler are not established in current wiring.

## D. Detailed functional workflows

### D.1 Identity, protected reads and identity changes

The host provides a versioned session/token interface in [host.ts](../../frontend/src/features/auth/host.ts). [IdentityStore](../../frontend/src/features/auth/store.ts) validates session shape and tracks an authority epoch. Missing host integration produces contextual setup states. [ApiClient](../../frontend/src/shared/api/client.ts) obtains a bearer, attaches safe request identifiers and sends with credentials omitted to a validated origin.

Backend dependencies verify fixed HS256 signature, issuer, audience, expiration and principal claims, check capabilities, admit through shared Redis and scope repository calls by verified seller. Missing/foreign resources follow the no-existence-disclosure lookup convention. Zod checks received JSON. Authority changes abort reads, clear query/workspace memory and invalidate late results through the epoch. Genuine platform login remains unverified; synthetic identities do not close that integration.

### D.2 Manual proposal creation

POST /api/v1/campaign-proposals accepts base selection, goal, centime budget and instructions. [CreateDraft](../../src/marketing_ai/application/proposals/create_draft.py) validates references and coordinates persistence. Digest/key behavior supports same-intent lookup and conflicts.

This path does not call a model. AI generation is a different operation that creates an enriched new draft. Public proposal GET exposes base fields; a manual draft does not automatically contain reviewable AI material. No editing/autosave endpoint was verified.

### D.3 Bounded AI proposal generation

1. The wizard consumes authorized host selectors and account reads. Production releaseReadiness.generation remains false in [workspace.ts](../../frontend/src/features/proposals/workspace.ts).
2. The endpoint receives references, objective, daily centime budget, locations, instructions and logical-operation identity.
3. [GenerateAiProposal.execute](../../src/marketing_ai/application/proposals/generate_ai_proposal.py) checks bounds, existing key/digest and successful daily usage before generation.
4. References are validated. [ProductAdvertisingContextService](../../src/marketing_ai/application/context/product_context.py) concurrently gathers Catalog, Inventory, Orders and Content Hub and checks seller/resource correspondence.
5. The graph follows load_context → strategy → validate → approval → END, with explicit error exits and bounded invalid-output retries.
6. Strategy supplies minimized product/creative facts and authoritative proposal constraints, separately delimited from untrusted seller text. Not every eligibility fact is sent to the model.
7. The concrete provider transport uses a Responses HTTP request with tools empty, store false and JSON-object output. Schema text is included in instructions; parsing, Pydantic and deterministic validation remain necessary.
8. A successful new draft retains structured material, prompt/model versions and selected usage metadata. No remote campaign is published.

The graph compiles without a checkpointer. Its approval node marks approval_required and ends; it does not implement durable native human interrupt/resume. TypedDict supplies static shape information rather than runtime validation. Current bounds do not establish a common atomic seller/day cost ceiling across proposal, diagnosis and assistant; concurrent and billed failed attempts remain open issues.

### D.4 Approval request and explicit decision

[material_execution_payload](../../src/marketing_ai/application/proposals/request_approval.py) covers references, account, objective, budget, instructions and AI material. The policy checks consistency, creative/reference state, stock and seller budget before canonical hashing. A request stores proposal version, requester, time and expiry, while changing draft status/version.

[DecideApproval](../../src/marketing_ai/application/proposals/decide_approval.py) locks the scoped request, verifies state/version/expiry and revalidates current material. Explicit approve/reject records actor/time, updates the draft and participates in audit. A distinct-person approver requirement is not universally imposed by the existing contract.

This is SQL/API decision processing, not graph resumption. Current public reads cannot return the complete immutable canonical material required for independent review. Same-session browser memory cannot manufacture durable server review authority. This is a substantive product/security contract gap.

### D.5 Paused publication and uncertain results

The bodyless publish endpoint requires a stable Idempotency-Key. Its [handler](../../src/marketing_ai/api/v1/campaign_proposals.py) coordinates [PublishCampaign](../../src/marketing_ai/application/campaigns/publish.py) through separate commits:

1. Prepare: lock/validate draft and approval, bind execution and deduplication records, persist intent and commit.
2. Claim: transition a pending execution under locking and commit.
3. Dispatch: revalidate material, current facts, account and write barrier before requesting paused creation.
4. Persist complete external identifiers and consumed approval, a known failure, or reconciliation-required state with available partial evidence; commit.
5. Return execution state. Normally 201 identifies new complete publication, 200 a replay and 202 pending/non-published outcomes. Returned business state is authoritative.

PUBLISHED is not ACTIVE: remote objects initially remain paused. After a possibly applied write, preserve the original intent/key and observe the authorized account before retrying. Local uniqueness does not prove native remote deduplication. Remote success followed by final SQL commit failure is a recovery boundary, not an automatic rollback of the advertisement.

The domain vocabulary distinguishes draft lifecycle, approval state, execution state and external delivery state. Their projections must not collapse into one success flag. Reconciliation helpers classify safe reads/pre-write retries separately from ambiguous writes; helper existence does not establish continuous scheduled recovery.

### D.6 Campaign views, pause and resume

[CampaignReadModelRepository](../../src/marketing_ai/infrastructure/database/repositories/campaigns.py) projects drafts/executions. There is no independent campaigns table, and current campaign ID aliases draft ID. Lists provide documented filters/cursors and detail retains seller scope.

[Pause](../../src/marketing_ai/application/campaigns/pause.py) and [resume](../../src/marketing_ai/application/campaigns/resume.py) have explicit action code, but complete action-specific approval, fresh stock/budget and durable action recovery are not established. Resume can spend; old creation authority is insufficient. [Frontend monitoring gates](../../frontend/src/features/campaigns/operations.ts) remain closed for real actions and paid diagnosis.

### D.7 Periodic synchronization

[Celery composition](../../src/marketing_ai/workers/celery_app.py) uses JSON messages, no result backend, late acknowledgment, bounded prefetch/concurrency and deadlines. Beat registers performance synchronization and assistant retention. [campaign_sync.py](../../src/marketing_ai/workers/campaign_sync.py) dispatches bounded target pages and performs coordinated/quota-limited reads.

[SyncCampaignPerformance](../../src/marketing_ai/application/campaigns/sync_performance.py) validates target, bucket, provider references, dates and values before deduplicated persistence. Commerce synchronization validates Orders aggregates and stores source, attribution and configuration versions with delivery-cost assumptions. Messages are not the durable result; PostgreSQL is.

Redelivery and lease expiry remain possible. The reconciliation helper in [workers/reconciliation.py](../../src/marketing_ai/workers/reconciliation.py) is not registered periodically by the inspected factory. More workers cannot overcome provider quota and can saturate SQL pools.

### D.8 Commerce-aware analytics

Analytics routes use documented half-open UTC ranges. [Orchestration](../../src/marketing_ai/application/analytics/metrics.py) checks date coverage, attribution compatibility, MAD currency and reporting-day alignment. The repository chooses appropriate observations/revisions instead of summing repeated daily cumulative readings.

[Domain arithmetic](../../src/marketing_ai/domain/advertising/analytics.py) uses these definitions:

```text
net revenue    = recognized delivered revenue - recognized return reversals
delivery cost  = counted deliveries * configured delivery cost
total cost     = ad spend + delivery cost + COGS
contribution   = net revenue - total cost
delivered ROAS = net revenue / ad spend
```

A refusal before delivery need not reverse unrecognized revenue. Actual delivery can remain a cost after return. Null is unknown rather than measured zero. Missing COGS, zero denominators, incompatible attribution and non-alignable reporting days yield explicit unavailable metrics/reasons. The contracts distinguish AVAILABLE, ESTIMATED and UNAVAILABLE.

Pedagogical example: 4,000 MAD recognized deliveries minus 400 reversals yields 3,600 net. Ads of 600, 20 deliveries at 35 and COGS of 1,600 yield total cost 2,900, contribution 700 and delivered ROAS 6. These are illustrative inputs, not project measurements.

Interaction cohort, fulfillment date and observation time differ. Orders owns attribution assignment; a client contract cannot manufacture the upstream endpoint. Daily cumulative Meta observations must not be added across buckets. A partial UI page is not a seller-wide total, and ratios should not be aggregated by averaging.

### D.9 Diagnosis and advice

[AnalyzeCampaign](../../src/marketing_ai/application/recommendations/analyze_campaign.py) validates campaign/window, binds request/evidence digests, reserves a run and commits before its [analysis graph](../../src/marketing_ai/ai/graphs/campaign_analysis.py). It later checks relevant campaign state and settles known or conservatively uncertain usage.

Maturity and eligible cohort size precede performance judgment. Evidence references and deterministic checks restrict inventions but do not prove causal explanations. Recommendations are advisory and non-executable. This reservation mechanism differs from proposal generation and does not establish a unified shared ledger. Real model usefulness/language quality and populated live analytics remain unverified.

### D.10 Assistant and POST SSE

[AssistantIntentRouter](../../src/marketing_ai/application/assistant/router.py) allows explain_campaign, inspect_metrics, list_recommendations and start_proposal. Typed bodies and capabilities select existing use cases. Several reads return deterministic projections; this is not an unconstrained chat agent. Conversation cannot approve, publish or change campaign state.

[SendMessage.prepare](../../src/marketing_ai/application/assistant/send_message.py) commits a receipt before starting a new application asyncio task. A replayed RUNNING receipt is observed without automatic redispatch. This path is not a Celery assistant queue or a LangGraph checkpoint implementation.

[HTTP events](../../src/marketing_ai/api/v1/assistant.py) include status, typed result/error and done, with X-Assistant-Operation-ID. The [browser parser](../../frontend/src/features/assistant/sse.ts) handles incremental UTF-8 and SSE framing. HTTP 200 can end in FAILED. EOF, timeout or abort require receipt lookup rather than a new-key retry. Client abort stops listening, not necessarily committed work; process crashes can leave incomplete operations requiring explicit recovery.

### D.11 Meta connection and credentials

Start requires an authorized session UUID and scopes and returns local connection identity/signed state, not a redirect URL. [OAuthStateSigner](../../src/marketing_ai/infrastructure/crypto/token_vault.py) binds seller/session/connection and expiry with HMAC. Signing does not encrypt the payload or establish complete replay handling.

The host owns authorization handoff. Complete public callback/code exchange/account linking is absent. EnvelopeTokenVault composes encryptor/secret-manager interfaces; SQL stores opaque references. Concrete production KMS, resolver, key recovery and an approved Meta application remain prerequisites.

The MCP-named client sends a custom tool/arguments body to /tools/call using fixed names. Complete standard JSON-RPC initialization/discovery is not established. An arbitrary MCP/Graph origin cannot become compatible by setting an environment variable.

### D.12 Audit, notifications and global barrier

Selected SQL triggers and application events record allowlisted changes with contextual identifiers. Ordinary audit update/delete/truncate are guarded; DDL-capable owners remain outside that guarantee. Notifications are seller-scoped, deduplicated and explicitly acknowledged. Page size is not an unread global total or push feed.

Global control requires platform authority and ads.admin and rejects stale versions. Its barrier protects new local dispatch, not an active remote campaign or a call already sent. No shared live control was toggled for this analysis.

## E. Source code structure

| Directory/file | Actual responsibility | Report use |
|---|---|---|
| src/marketing_ai/main.py and runtime | Application lifecycle and conditional real-adapter composition | Startup, ownership and shutdown |
| core | Typed settings, identity verification, errors, logging and telemetry context | Cross-cutting boundaries |
| api/v1 and api/schemas | Registered routes, HTTP composition and public shapes | External contract and request lifecycle |
| application | Proposal, decision, publication, observation, analytics, advice and assistant coordination | Use cases and transaction boundaries |
| domain/advertising and domain/identity | Entities, values, states, policies, financial calculations and authority vocabulary | Business invariants independent of network/storage |
| ai/graphs, nodes, prompts, schemas | Controlled orchestration, minimized model context and structured validation | AI execution details |
| infrastructure/database | ORM tables, repositories and bounded sessions | Persistence and concurrency |
| infrastructure/integrations | Commerce reads, Orders analytics and Meta bridge adapters | External contracts and failure translation |
| infrastructure/llm, crypto, redis | Provider abstraction/transport, protected vault interfaces and coordination | Provider/security boundaries |
| workers | Celery composition, sync and retention; uncomposed reconciliation helper | Scheduling versus actual execution |
| operations | Health/inventory, recovery, release/smoke abstractions and deployment components | Operational scope and limitations |
| frontend/src/app | Router, shell, runtime, query client and workspaces | UI architecture |
| frontend/src/features | Auth, selection, proposals, campaigns, analytics, advice, assistant, notifications and admin | Feature contracts and states |
| frontend/src/shared | HTTP transport, validation, formatting and reusable accessible UI | Boundary correctness |
| frontend/tests and src/test | Built harness, isolated identities/MSW and unit fixtures | Explicit simulation scope |
| migrations | Eleven revision scripts and metadata-aware migration environment | Schema history, not application create_all |
| tests | Domain/API/contracts/security/AI evaluations, integration, resilience and recovery | Evidence layers and exclusions |
| scripts and .github/workflows | Local bootstrap, verification wrappers and CI/promotion declarations | Reproducibility and missing tooling |
| frontend/deployment | Static server, security headers, API/SSE proxy and release pairing | Hosting configuration |
| docs and frontend/docs | Specifications, ADRs, learning, contracts and dated verification | Intended-versus-implemented comparison |

The manifest permits searching definitions and file hashes without copying secrets. Generated API types do not replace runtime validation. No conclusion about an individual author's contribution follows from a directory or uncommitted file.

## F. Database design

### F.1 Model and ownership

Importing all ORM model modules produced **15 application tables**. Importing only the models package initially registered the smaller core subset; Alembic explicitly imports all model modules, so that partial import is not evidence of a six-table schema. The latest revision identifier is `0011_audit_notifications`; alembic_version is migration bookkeeping, not one of the 15 application tables. Metadata inspection does not prove an existing running database has applied that revision.

| Table | Primary key / important data | Verified relationship or uniqueness |
|---|---|---|
| meta_connections | connection_id; seller, lifecycle, state digest, credential reference and times | Unique state digest and credential reference |
| meta_ad_account_links | link_id; seller, external account, currency and active state | connection_id FK; unique seller/external account |
| campaign_drafts | draft_id; references, goal, centime budget, version/digest, optional AI material/usage | Unique seller/key and seller/draft |
| approvals | approval_id; draft, seller, requester, version/hash, decision and expiry | draft FK; unique seller/draft/version/hash |
| campaign_executions | execution_id; approval/draft, key/hash, state and external IDs | Draft/approval FKs; unique seller/execution |
| idempotency_records | record_id; seller/key, payload hash, execution and expiry | Execution FK; unique seller/key and execution |
| campaign_performance_snapshots | snapshot_id; campaign/account, observation bucket/day, spend and provider metrics | Composite seller/campaign FK; unique seller/campaign/bucket |
| campaign_commerce_snapshots | snapshot_id; cohort, counters, revenue/COGS, source/config versions | Composite seller/campaign FK; unique seller/campaign/cohort/bucket |
| campaign_recommendations | run_id; request/evidence digest, reservation, diagnosis and outcome | Composite campaign FK; unique seller/key |
| assistant_threads | thread_id; seller and lifetime | Unique seller/thread |
| assistant_operations | operation_id; thread, actor/key/digest, intent, receipt and cost | Composite thread FK; unique seller/key and scoped operation |
| assistant_messages | message_id; operation/thread, role, text and time | Composite operation FK; unique operation/role |
| audit_events | event_id; actor/seller/action, safe before/after and context | No object FK forcing removal of historical evidence |
| write_controls | control_id; disabled/version/time | Authoritative singleton-style control row |
| seller_notifications | notification_id; seller, dedupe key, kind, object and read time | Unique seller/dedupe key |

There are no local product, order or seller master tables and no independent campaigns table. Some earlier foreign keys use a single UUID rather than a seller composite. Application scoping remains necessary; a foreign key alone is not tenant authorization. General PostgreSQL RLS is not configured.

### F.2 Persistence, constraints and concurrency

Money uses integer minor units; snapshot amounts commonly use BIGINT, while the draft budget is INTEGER with policy bounds. Ratios can use exact Fraction/decimal representations before API serialization. JSON/JSONB accommodates AI material and evidence while retaining relational references and indexes. Timestamps and reporting dates have distinct semantics.

[Database sessions](../../src/marketing_ai/infrastructure/database/session.py) belong to requests/tasks, with bounded pool, overflow, acquisition/connect and readiness deadlines. Repositories generally flush; explicit application/HTTP orchestration commits critical phases. A session must not be shared across concurrently running tasks.

Unique constraints arbitrate races that a preliminary existence check cannot resolve. Row locks serialize selected critical decisions and versions reject stale updates. Read queries and pagination determine indexes; indexes increase write/storage cost and need representative plans. Maximum potential pool usage multiplies per-process pool plus overflow by actual processes, with administrative/migration headroom.

### F.3 Schema evolution and recovery

Alembic owns DDL; startup is not a hidden create_all migration. Expand/compatible migration/backfill/contract separates safe application rollback from destructive schema reversal. Editing applied revisions or stamping an unapplied schema is not recovery. Restore tests can verify constraints, indexes, triggers and tenant reads in disposable PostgreSQL; they do not alone certify production PITR or full-service cutover.

## G. Security and reliability

### G.1 Implemented mechanisms and residual limits

| Concern | Implemented mechanism | Limit / acceptance requirement |
|---|---|---|
| Identity | Fixed HS256, canonical decoding, issuer/audience/expiry and typed claims | Real host integration, key distribution, rotation and revocation need ownership |
| Authorization | RBAC/capabilities plus scoped resource reads | No automatic RLS; every new path must retain seller checks |
| Global control | Platform-admin AND ads.admin, expected version and SQL barrier | Does not stop existing remote ads or undo dispatched calls |
| Secret handling | Protected settings, opaque credential references, vault interfaces | Concrete KMS/resolver/key custody not established |
| Prompt safety | Minimized/delimited context, structured checks, no model financial tools | No universal injection immunity or real-model acceptance claim |
| Browser transport | Exact CORS origins, bearer memory integration, credentials omitted and epoch isolation | CORS is not authentication; genuine platform browser acceptance missing |
| XSS | Escaped UI, controlled links and document/static-host CSP configuration | JSON validity/React do not sanitize arbitrary raw HTML |
| CSRF | Current bearer transport avoids automatically attached application cookies | Cookie login would require reassessing CSRF/SameSite |
| SSRF | Validated origins/media metadata and bounded adapters | Future downloading needs DNS/IP/redirect/read limits; no fictitious downloader protection |
| Admission | Atomic Redis seller/principal fixed-minute buckets, AI sublimits | Redis restart loses counters; no in-process fallback; not monetary accounting |
| Input/errors | Typed bodies, size limits and canonical safe error envelope | Ingress slow-client/header/connection protection remains separate |
| Financial reliability | Material binding, durable intent, idempotency and ambiguity states | Independent review, action safety, shared AI cost and scheduled recovery incomplete |
| Audit | Selected transactional triggers/events and ordinary mutation guards | Not tamper-proof against DDL-capable owners; not cryptographic WORM |
| Supply chain | Lockfiles and declared dependency/image/secret gates | Historical findings and timeouts do not become passes |

The canonical error vocabulary includes 401 authentication, 403 capability denial, scoped 404, 409 conflict, 422 validation, 429 admission/cost, 502 invalid upstream, 503 dependency failure and 504 timeout. Safe request_id accompanies the envelope; raw tokens, payloads and SQL exceptions must not escape.

### G.2 Financial and distributed failure model

The key hazard is an external effect that survives local/network failure. Required scenarios include duplicate requests, reused key with changed payload, concurrent approval consumption, remote success with lost response, final commit failure, stale executing records, worker redelivery and restoration to an earlier SQL point.

Local uniqueness, a stable digest and durable receipt control selected repetition, but do not guarantee universal exactly-once effects across SQL/Redis/Meta. Unknown writes require observation before another send. Compensation is itself an authorized external write, not automatic rollback.

A shared AI accounting design remains proposed: atomically reserve seller/day allowance across entrypoints, persist every billed attempt, settle once and retain conservative ambiguous charges. Proposal generation's successful-usage read permits races and misses some failed-attempt costs. More developed diagnosis/assistant reservations do not establish a common ledger.

### G.3 Health, telemetry and operations

Liveness reports process responsiveness. PostgreSQL failure causes readiness failure; Redis failure can produce HTTP 200 degraded/background-unavailable readiness while protected admission returns 503. A healthy API/worker PID does not prove provider access or broker consumption.

Logs retain controlled events, metrics aggregate low-cardinality outcomes and traces connect spans. Arbitrary UUID/token/prompt labels create leakage/cardinality risks. Alert rules need approved thresholds, windows, destinations and operational ownership; telemetry presence is not proof of alert delivery.

Approved recovery objectives are RTO 60 minutes, RPO 15 minutes, backup retention 30 days and restore drills every 90 days. These are targets, not achieved guarantees. [Recovery code](../../src/marketing_ai/operations/recovery.py) verifies encrypted/signed logical backup material in an owned disposable PostgreSQL sandbox. Managed PITR, production key recovery, complete cutover and remote-effect reconciliation remain outside that evidence. An old restored approval/control row must not authorize replay of remote effects after the recovered point.

### G.4 Configuration versus service composition

[BUSINESS_CONSTANTS.md](../../BUSINESS_CONSTANTS.md) and typed Settings centralize policy. Representative approved assumptions include 50–500 MAD daily campaign budget, 2,000 MAD seller ceiling, minimum stock 20, margin 30%, delivery cost 35 MAD, attribution 14 days and approval lifetime 30 minutes. AI limits include 12 graph steps, two additional structured retries, a 60-second request timeout and intended 10 MAD seller/day cost ceiling. These are MVP assumptions to revisit, not measured service guarantees.

Operational DB pools/timeouts, Redis and worker limits, exact browser origins, body size and provider credentials require explicit configuration. A valid inventory of setting names proves neither reachability nor business acceptance. The latest setup log also identified a Content Hub host-list decoding problem in a bootstrap settings-source path; it must not be erased by a blanket claim that all configurations start. Private configuration was not inspected or copied into this analysis.

## H. Architectural decisions

| Decision | Supported rationale | Trade-off / actual qualification |
|---|---|---|
| Modular monolith | Simpler local transactions and delivery for initial scope | Shared release/database, some remaining concrete imports |
| PostgreSQL | Relationships, constraints, locking and durable decisions | Pool discipline and migration/restore responsibilities |
| LangGraph | Explicit branching and bounded generation/evaluation | Runtime/version complexity; native durable interrupt not implemented here |
| Celery before Temporal | Python jobs and periodic observations with lighter operations | Redelivery and custom recovery logic; no automatic durable business workflow |
| MetaAdsGateway | Business operations independent of provider transport | Compatible adapter/bridge and protected credentials still required |
| Exact human approval | Bind authority to actual material, not model persuasion | UX and contract complexity; independent review gap is substantive |
| No vector DB/RAG in MVP | Structured authorized facts already fit the need | Semantic retrieval would require new ingestion/freshness/tenant design |
| MAD integer minor units | Exact money and explicit units | Ratios, rounding and API safe-integer handling still need care |
| POST SSE | Authenticated request followed by one-way events | Incremental parser, durable receipt and bounded recovery required |
| Separate feature workspaces | Manage logical intent, review and uncertainty in UI | Memory is not durable server authority |
| Immutable staging promotion | Promote the tested image rather than rebuild | Trusted verifier, paired artifacts and human release gates incomplete |

The seven ADRs support rationale; their accepted target design is not proof that every stated guarantee exists. For example, ADR-003 describes PostgreSQL checkpoint/resume intent, but the graph compiles without a checkpointer. ADR-006 requires safeguards for every external mutation, while pause/resume remain incomplete. These discrepancies belong in the report's limitations and implementation discussion.

No evidence establishes that the team used Scrum ceremonies, fixed sprint dates, Jira, a measured velocity or a particular team size. The prompt sequence and Git/workflows support phased engineering and explicit gates, not an invented project-management history.

## I. Evidence and implementation status

### I.1 Capability classification

| Capability | Source status | Operational/evidence boundary |
|---|---|---|
| API composition, typed config and safe errors | Implemented | Selected current checks pass; not a guarantee for every environment |
| Trusted platform login | Partial integration | Verifier/host contract exist; real host identity unverified |
| Tenant/RBAC checks | Implemented in inspected paths | Isolated tests; no universal RLS or independent whole-system proof |
| Manual draft persistence | Implemented | Needs real authorized commerce/account references for live use |
| AI proposal workflow | Implemented graph, partial feature acceptance | Gated UI; providers and shared cost controls incomplete |
| Native durable LangGraph human resume | Planned/absent in inspected graph | Approval marker and SQL workflow are different mechanisms |
| Exact proposal approval mechanics | Implemented locally, partial acceptance | Complete independent canonical review read is missing |
| Paused publication | Implemented staged use case, partial acceptance | SQL/simulator evidence; real gateway and full recovery acceptance missing |
| Scheduled publication reconciliation | Partial | Scanner/service helpers exist without periodic runtime registration |
| Pause/resume | Partial | Action-specific approval, eligibility and recovery incomplete |
| Performance sync | Implemented worker path | Real local queue evidence; live provider quota/data acceptance missing |
| Profitability analytics | Implemented arithmetic/contracts/projection | Real populated Orders/Meta evidence absent |
| Campaign diagnosis | Implemented bounded analysis/reservation | Real model quality and cross-feature cost guarantee unverified |
| Four-intent assistant | Implemented scoped dispatch/receipts/SSE | Some reads deterministic; full successful live paths unverified |
| Notifications/global control | Implemented | Isolated role/version behavior; no live control mutation performed |
| Meta connection/vault | Partial | Concrete KMS, callback/exchange/linking and real app handoff absent |
| Standards-complete MCP client | Unverified/not established | Custom bridge client is verified source behavior |
| Shared atomic AI ledger | Planned correction | Existing per-feature mechanisms are not one shared guarantee |
| Distinct frontend routes | Implemented | Built isolated browser evidence; actual platform auth remains missing |
| Production paid UI actions | Intentionally gated | Gates are not user-configurable proof of backend acceptance |
| Audit append restrictions | Implemented for ordinary operations | DDL owner can bypass; no absolute tamper-proof claim |
| CI/staging/promotion | Partial | Missing referenced scripts and incomplete host rollout entrypoint |
| Logical encrypted/signed restore verification | Implemented | Managed PITR, production keys and complete DR unverified |
| Optional conversions/rules/Temporal/multi-channel | Planned P25–P28 | Do not describe as delivered MVP capabilities |

### I.2 Documentation versus code

| Historical/intended claim | Source observation | Report wording |
|---|---|---|
| P11 / ADR-003 durable interrupt-resume | graph.compile() has no checkpointer; approval node ends | SQL approval boundary implemented; native checkpoint recovery absent |
| Read-only tools execute through the model | Context is loaded by application nodes; transport has no executable tools | Bounded context-driven workflow, not autonomous tool-use agent |
| MCP integration | Custom POST /tools/call tool/arguments request | MCP-named bridge adapter, no full standard compliance claim |
| Every mutation has exact approval | Pause/resume lack all action-specific guarantees | Requirement only partially fulfilled |
| Daily AI cost always enforced | Proposal successful-usage check is not atomic or complete per attempt | Open shared-accounting defect |
| Recovery scanner cadence configured | No corresponding periodic registration in Celery factory | Helper present, scheduled operation incomplete |
| Complete production delivery | CI references absent validate_delivery.py; promotion references absent verify_release.py | Workflows/abstractions present, delivery blocked |
| All pages are the same component | Shared IdentityGate session state hid distinct route children | Missing-host presentation issue; route context repaired, real host still needed |
| Green health proves full backend | Health checks a limited dependency set | Health, queue receipt and provider acceptance are different proofs |
| Restore test proves RPO/PITR | Isolated logical verification only | Production recovery remains an acceptance requirement |

### I.3 Dated evidence and verified challenges

[Backend results](../verification/BACKEND_TEST_RESULTS.md) record 1,045 default Python tests, 121 PostgreSQL/DR checks and 13 container checks in the 20 October continuation. [Frontend results](../verification/FRONTEND_TEST_RESULTS.md) record 189 unit tests and 43 built-browser checks on 17 October, with selected later quality checks. These are historical recorded results, not reruns performed for this report analysis, coverage percentages or real-provider journey counts.

[Real integration results](../verification/REAL_INTEGRATION_RESULTS.md) distinguish actual local HTTP/SQL/Redis/worker behavior from synthetic authority and provider fixtures. Missing-resource SSE receipt/replay proves transport and persistence of a failure, not a successful real campaign explanation.

Recorded repairs with source support include approval-consumption fields lost by dataclasses.replace on init=False data, named stock minimum enforcement at publication, finally-based publication metrics and Celery probe registration on the actual worker. The identical-page issue involved shared missing-host presentation before distinct children. These are defensible challenge/solution examples; no author or internship timeline should be assigned without evidence.

[Security/operations](../verification/SECURITY_AND_OPERATIONS.md) records unresolved secret-scan review and a backend image scan with 161 matches including 55 High. Those are dated scan findings, not proof that every match is exploitable or a current rerun. Earlier/frontend clean audit results do not cancel other gates. The production verdict remains NO-GO.

## J. Missing information

### J.1 Academic and organizational facts

| Needed input | Why needed / safe treatment until supplied |
|---|---|
| University/engineering school, program and department | Cover and institutional requirements; do not infer |
| Official student name | Cover and authorship; local account name is insufficient |
| Host company's official name and approved description | Chapter 1 factual company presentation |
| Academic and industrial supervisors, titles | Cover/acknowledgments, with confirmed spelling |
| Internship start/end dates and academic year | Scope and chronology; prompts/file dates are not internship dates |
| Verified personal responsibilities | First-person contributions and learning reflection |
| Actual team/work methodology/tools | No invented Scrum/sprints, Jira or collaboration history |
| Approved report title, school template and length | Final layout and academic compliance |
| Confidentiality/anonymization requirements | Appropriate redaction and permitted source/screenshot detail |
| Approved logos and acknowledgments | Do not fabricate branding or personal gratitude |
| Permitted screenshots and demonstration setting | No real accounts, secrets or mislabeled simulation |

### J.2 Integration and engineering unknowns

Real host identity/selector contracts; actual Catalog/Inventory/Orders/Content Hub endpoints and aggregate semantics; compatible Meta bridge, approved app/scopes, callback and vault/resolver; approved model/key/MAD tariff; complete independent review contract; shared cost ledger; action-specific recovery; operational reconciliation; security acceptance; protected release verification; paired staging artifacts; and production backup/key/cutover evidence remain required.

Supplying .env names alone does not implement these dependencies. No model recommendation, provider tariff, deployment SLO or performance uplift should be invented to fill the report. Real French/Arabic/Darija model quality is also not established by synthetic output tests.

### J.3 Inaccessible or absent artifacts

The declared workspace is absent, while the actual repository and supplied attachments are readable. Current workflows reference missing scripts/validate_delivery.py and scripts/verify_release.py. The current scripts/deploy.py entrypoint deliberately reports TRUSTED_RELEASE_VERIFIER_REQUIRED and returns failure without rollout. Real provider credentials, a complete public OAuth callback and accepted staging evidence are unavailable. Their absence must remain explicit rather than replaced by imagined screenshots or success.

## K. Proposed report outline

Retain **exactly four numbered chapters**, as requested. General introduction/conclusion, references and appendices are not a fifth numbered chapter. Keep testing within Chapter 4 and deployment design within Chapter 3/implementation in Chapter 4.

| Part | Proposed content, supported scope and adjustment |
|---|---|
| Front matter | Cover with confirmed academic/company facts; factual abstract, keywords, acknowledgments, contents, figures/tables and acronym list |
| General introduction | Cash-on-delivery problem, objectives, controlled AI approach and report organization; no claimed measured benefit |
| Chapter 1 — General Project Context | Confirmed company facts, platform context, problem, proposed subsystem, conceptual alternatives and actual documented methodology |
| Chapter 2 — Requirements Analysis and Specification | Actors/capabilities, feature requirements, numeric assumptions, NFRs and constraints; detailed generation/publication/analytics/assistant scenarios with acceptance boundaries |
| Chapter 3 — System Design and Software Architecture | Modular monolith and actual coupling, process topology, trust boundaries, ports/repositories/gateways, SQL relationships, frontend state, provider contracts and six source-derived diagrams |
| Chapter 4 — Implementation and Technical Realization | Toolchain/layout, traced API/UI flows, bounded graphs, approval/publication commits, analytics, POST SSE, adapters, Docker/CI, verified challenges and scoped technical verification |
| General conclusion/future work | What code implements, what evidence establishes, remaining guarantees and realistic priorities; learning reflection only with verified personal contribution |
| References | Actually consulted official documentation and source/spec references with access/version context; later literature comparison needs real research |
| Appendices | Exact API surface, non-secret configuration categories, installation examples verified before inclusion and detailed schema/diagram supplements |

### K.1 Necessary accuracy adjustments

The mandatory outline can be used without inventing facts, subject to these refinements:

1. Chapter 1 company and methodology sections remain pending factual inputs. An architecture decision sequence is not a real calendar or Agile history.
2. Existing-solutions discussion should compare verified categories and later consulted sources. Do not assert the company uses spreadsheets or claim current competitor features without evidence.
3. Chapter 2 distinguishes required safety invariants from implemented guarantees. Centrally approved values are MVP assumptions, not a load-tested operating envelope.
4. Chapter 3 separates declared logical architecture, implemented local process topology and the selected production target. No cloud provider, Kubernetes cluster or managed infrastructure is drawn without actual evidence.
5. Chapter 4.7 should be titled Bounded AI Workflows and LLM Integration. Explain actual graphs, prompt construction and validation; do not add RAG or autonomous agents.
6. Explain SQL approval separately from LangGraph, JSON-object output separately from schema-enforced business correctness, and custom bridge calls separately from standard MCP.
7. Publication/recovery and financial gaps need a concise implementation-limit subsection, not a misleading perfect sequence diagram.
8. The report should not be organized as a copy of P00–P24 or repeat an entire module explanation in both design and implementation. Design explains responsibilities/trade-offs; implementation follows concrete code/data and failures.

### K.2 Section-level mapping

The requested academic structure can be retained as follows. This is an outline, not generated LaTeX.

```text
Chapter 1 — General Project Context
  1.1 Introduction
  1.2 Host Company Presentation [confirmed facts required]
  1.3 Project Background
  1.4 Problem Statement
  1.5 Existing Solutions and Limitations [sourced comparison required]
  1.6 Proposed Solution
  1.7 Project Management Methodology [verified history only]
  1.8 Conclusion
Chapter 2 — Requirements Analysis and Specification
  2.1 Introduction
  2.2 Stakeholder and Actor Identification
  2.3 Functional Requirements
  2.4 Non-Functional Requirements
  2.5 Technical and Business Constraints
  2.6 Use Case Analysis
  2.7 Functional Modeling
  2.8 Conclusion
Chapter 3 — System Design and Software Architecture
  3.1 Introduction
  3.2 Global System Architecture
  3.3 Architectural Style and Design Decisions
  3.4 Detailed Component Design
  3.5 Backend Architecture
  3.6 Frontend Architecture
  3.7 Database Design
  3.8 External Services and Integrations
  3.9 Security Architecture
  3.10 Interaction and Deployment Diagrams
  3.11 Conclusion
Chapter 4 — Implementation and Technical Realization
  4.1 Introduction
  4.2 Development Environment and Technology Stack
  4.3 Project Organization and Source Code Structure
  4.4 Backend Implementation
  4.5 Frontend Implementation
  4.6 Core Feature Implementation
  4.7 Bounded AI Workflows and LLM Integration
  4.8 External API Integration
  4.9 Containerization and Deployment
  4.10 Implementation Challenges and Technical Solutions
  4.11 Technical Verification [scoped and dated]
  4.12 Conclusion
```

A use-case/actor view and a focused approval/execution class view may supplement the six planned figures if they clarify Chapter 2/3. Any additional diagram must use an appropriate verified Eraser grammar and remain source-backed. This phase creates no drawing or DSL.

## L. Eraser diagram plan

**Planning only: no DSL, images or LaTeX figure environments have been created.** Phase 2 will use native Eraser syntax, not Mermaid/PlantUML/Graphviz or renamed pseudocode. Existing diagrams in other documents do not override the requested deliverable format.

| ID / proposed title | Type and placement | Scope and source evidence |
|---|---|---|
| D1 — System Context and Runtime Components | Architecture; Chapter 3.2 | Host/user/browser, FastAPI, PostgreSQL, Redis, worker/Beat, commerce owners, LLM and Meta bridge; main.py, runtime/integrations.py, frontend runtime and Compose |
| D2 — Layered Backend and Adapter Boundaries | Architecture; Chapter 3.3–3.5 | HTTP composition → use cases → policies; repository/gateway interfaces and actual concrete imports. api/v1, application, domain and infrastructure; no invented separate service |
| D3 — Authorized Proposal Generation | Flow chart/activity; Chapters 2.7 and 4.6 | Host selection, input/auth/admission, context reads, graph nodes/retries, validation and new SQL draft. Wizard, generate_ai_proposal.py, creation graph/nodes and draft repository |
| D4 — Approval-Bound Publication and Ambiguous Outcome | Sequence; Chapters 3.10 and 4.6 | Explicit decision, prepare/commit, claim/commit, revalidation, paused remote dispatch, complete/unknown result and final persistence; request/decide/publish use cases, route and gateway/reconciliation |
| D5 — Durable Data Model | ERD; Chapter 3.7, detailed continuation in appendix | All 15 real tables, PKs, actual FKs and optional/unique relationships from models and migrations. Distinguish logical external references from SQL FKs; no invented campaigns/orders/sellers tables |
| D6 — Docker Process Topology and Delivery Boundaries | Architecture/deployment view; Chapters 3.10 and 4.9 | Local database/Redis/migration/API/worker/Beat/frontend, networks and persistence. Show selected production host/managed dependencies as a separate declared target, not an observed deployment |

### L.1 Diagram design rules

Use one legend for implemented components, required/unavailable external dependencies and proposed target elements. Label synchronous HTTP/SQL separately from queued background work. Show trust boundaries and distinguish local transaction commits from remote effects. Do not imply that the LLM calls publication directly or that the browser contains a provider key.

For the ERD, draw only actual foreign keys as database relationships. Mark a single-UUID FK accurately; do not upgrade it to tenant-composite protection. Preserve optional decision/external-result fields and relevant uniqueness. Because 15 tables can become cluttered, use a readable overview plus focused appendix views rather than unreadable text.

For deployment, separate local Compose from production Compose, which does not itself prove provisioned managed databases or an operational protected runner. A dead/missing release gate must not appear as a completed delivery arrow.

### L.2 Syntax, tooling and export boundaries

Official Eraser [architecture syntax](https://docs.eraser.io/architecture-diagram-syntax), [sequence syntax](https://docs.eraser.io/sequence-diagram-syntax), [ERD syntax](https://docs.eraser.io/erd-syntax), [flow-chart syntax](https://docs.eraser.io/flow-chart-syntax) and [import guidance](https://docs.eraser.io/import) were consulted on 24 October for planning. They document distinct diagram grammars and file handling. This does not establish successful rendering/export in this environment.

The prompt's requested diagram type headers must be reconciled with the actual Eraser editor/import format before Phase 2 delivery. Do not assume that a type label is valid executable DSL in every editor. Preserve editable .eraserdiagram sources under diagrams/eraser with the appropriate verified type handling. Exports belong under figures/architecture as PDF or sufficiently clear PNG. If authenticated export is unavailable, provide native source and explicit manual export steps; never claim an unperformed render.

Each future diagram package will contain title, purpose, source evidence, complete native DSL, explanatory prose, exact chapter/section placement and LaTeX integration after an export actually exists. No external drawing/upload or billed render is authorized or attempted in Phase 1.

## M. Verification performed

| Check | Current result and scope |
|---|---|
| Repository/attachment discovery | Actual repo and three specified inputs readable; declared workspace absent |
| Recursive content/structural inventory | 624 text inputs; 315 Python ASTs; no parse errors; no runtime-behavior proof |
| Route source extraction | 31 public operations from registered router modules; listed below |
| ORM metadata extraction | 15 application tables after importing all model modules; actual constraints inspected, no existing DB queried |
| Default pytest attempt | Interrupted after partial progress, exit 130; no complete current-suite result or failure diagnosis claimed |
| Focused bounded selection | 99 passed in 0.62 seconds, exit 0: domain unit and P00/P24 documentation checks |
| Real SQL/Redis/container/provider/browser acceptance | Not rerun for this phase; prior evidence remains dated and scoped |
| LaTeX compilation / Eraser rendering | Not run: artifacts deliberately not generated in Phase 1 |

The executed focused command was:

```bash
timeout 45s .venv/bin/python -B -m pytest -q -p no:cacheprovider \
  tests/unit/domain tests/test_p00_documentation.py tests/test_p24_documentation.py
```

The incomplete attempt was .venv/bin/python -B -m pytest -q -p no:cacheprovider. It was interrupted rather than reported as PASS or used to diagnose an unproven application defect. No full-suite regression repair is part of this documentation analysis. Phase 2 should retain historical labels and rerun only the checks needed to substantiate its final claims.

## N. Source evidence register

The following files were used to trace the main conclusions. The manifest provides a broader structural index; the register describes manual source/excerpt review rather than claiming every line was audited.

| Evidence | Sources | Supports |
|---|---|---|
| E01 | [Project context](../../PROJECT_CONTEXT.md), [constants](../../BUSINESS_CONSTANTS.md) | Intent, central policy, source ownership and assumptions |
| E02 | [main.py](../../src/marketing_ai/main.py), [integrations.py](../../src/marketing_ai/runtime/integrations.py) | Lifespan and conditional real composition |
| E03 | [API router](../../src/marketing_ai/api/v1/router.py), [error handlers](../../src/marketing_ai/api/error_handlers.py) | Registered surface and safe errors |
| E04 | [Identity verifier](../../src/marketing_ai/core/security.py), [authorization](../../src/marketing_ai/application/identity/authorization.py) | Actual JWT/ownership boundary |
| E05 | [Rate limiter](../../src/marketing_ai/security/rate_limit.py) | Atomic fixed-minute admission and fail-closed behavior |
| E06 | [Product context](../../src/marketing_ai/application/context/product_context.py) | Parallel authoritative reads and scope checks |
| E07 | [Generation use case](../../src/marketing_ai/application/proposals/generate_ai_proposal.py) | Key/digest, successful-usage read, graph and draft persistence |
| E08 | [Creation graph](../../src/marketing_ai/ai/graphs/campaign_creation.py), [strategy](../../src/marketing_ai/ai/nodes/strategy.py), [approval node](../../src/marketing_ai/ai/nodes/approval.py) | Actual states, minimized input and absence of native human waiting |
| E09 | [LLM transport](../../src/marketing_ai/infrastructure/llm/openai_transport.py) | Actual request, no executable tools and configured cost estimate |
| E10 | [Approval request](../../src/marketing_ai/application/proposals/request_approval.py), [decision](../../src/marketing_ai/application/proposals/decide_approval.py) | Material hash, versions, expiry and explicit decision |
| E11 | [Publish use case](../../src/marketing_ai/application/campaigns/publish.py), [route orchestration](../../src/marketing_ai/api/v1/campaign_proposals.py) | Commit phases and ambiguous outcome |
| E12 | [Reconciliation helper](../../src/marketing_ai/workers/reconciliation.py), [Celery factory](../../src/marketing_ai/workers/celery_app.py) | Recovery helpers versus registered schedules |
| E13 | [Meta client](../../src/marketing_ai/infrastructure/integrations/meta/mcp_client.py), [gateway](../../src/marketing_ai/infrastructure/integrations/meta/gateway.py) | Bridge wire contract and typed result checks |
| E14 | [Token vault/state](../../src/marketing_ai/infrastructure/crypto/token_vault.py) | Encryption interfaces, opaque references and signed state |
| E15 | [Migration environment](../../migrations/env.py), [schema documentation](../database/schema.md) | All model registration and schema relationships |
| E16 | [Analytics orchestration](../../src/marketing_ai/application/analytics/metrics.py), [commerce snapshots](../../src/marketing_ai/application/analytics/commerce.py), [domain](../../src/marketing_ai/domain/advertising/analytics.py) | Money, coverage, cohort and timezone semantics |
| E17 | [AnalyzeCampaign](../../src/marketing_ai/application/recommendations/analyze_campaign.py) | Reservation/settlement differs from proposal accounting |
| E18 | [Assistant sender](../../src/marketing_ai/application/assistant/send_message.py), [router](../../src/marketing_ai/application/assistant/router.py), [HTTP](../../src/marketing_ai/api/v1/assistant.py) | Fixed intents, receipt, asyncio execution and SSE |
| E19 | [Frontend routes](../../frontend/src/app/App.tsx), [runtime](../../frontend/src/app/runtime.ts) | Distinct pages and identity/query/workspace composition |
| E20 | [Proposal workspace](../../frontend/src/features/proposals/workspace.ts), [monitoring operations](../../frontend/src/features/campaigns/operations.ts) | Closed production gates and uncertainty states |
| E21 | [Browser client](../../frontend/src/shared/api/client.ts), [SSE](../../frontend/src/features/assistant/sse.ts), [host contract](../../frontend/docs/host-integration.md) | Bearer/epoch, frame validation and external host ownership |
| E22 | [Dockerfile](../../Dockerfile), [local Compose](../../docker-compose.local.yml), [production Compose](../../docker-compose.production.yml) | Packaging versus deployment target |
| E23 | [CI](../../.github/workflows/ci.yml), [production workflow](../../.github/workflows/deploy-production.yml), [deploy entrypoint](../../scripts/deploy.py) | Absent verifier/delivery tool and deliberate rollout block |
| E24 | [Recovery code](../../src/marketing_ai/operations/recovery.py), [restore runbook](../runbooks/database-restore.md) | Isolated logical restore scope and incident requirements |
| E25 | [Current gaps](../verification/PRODUCTION_GAPS.md), [real integration](../verification/REAL_INTEGRATION_RESULTS.md), [readiness](../verification/PRODUCTION_READINESS_REPORT.md) | Dated evidence, unresolved guarantees and NO-GO |

## O. Registered public HTTP surface

Extracted from route decorators and module prefixes in the included v1 router modules on 24 October. This is source registration evidence, not a claim of 31 accepted live journeys. Static docs/OpenAPI and optional internal metrics are not included in this public-operation count. Permissions, parameters, status nuances and dependencies are explained in the [contract matrix](../verification/API_CONTRACT_MATRIX.md).

| Method | Path | Handler source |
|---|---|---|
| GET | `/api/v1/admin/meta-write-control` | [get_control, line 48](../../src/marketing_ai/api/v1/admin.py) |
| PUT | `/api/v1/admin/meta-write-control` | [set_control, line 56](../../src/marketing_ai/api/v1/admin.py) |
| GET | `/api/v1/analytics/campaigns` | [list_analytics, line 83](../../src/marketing_ai/api/v1/analytics.py) |
| GET | `/api/v1/analytics/campaigns/{campaign_id}` | [get_analytics, line 104](../../src/marketing_ai/api/v1/analytics.py) |
| GET | `/api/v1/analytics/campaigns/{campaign_id}/daily` | [get_daily_analytics, line 123](../../src/marketing_ai/api/v1/analytics.py) |
| POST | `/api/v1/assistant/threads` | [create_thread, line 289](../../src/marketing_ai/api/v1/assistant.py) |
| GET | `/api/v1/assistant/threads/{thread_id}` | [get_thread, line 300](../../src/marketing_ai/api/v1/assistant.py) |
| GET | `/api/v1/assistant/threads/{thread_id}/operations/{op'à 20 579 DH à 20 882 DH net peration_id}` | [get_operation, line 314](../../src/marketing_ai/api/v1/assistant.py) |
| POST | `/api/v1/assistant/threads/{thread_id}/messages` | [send_message, line 332](../../src/marketing_ai/api/v1/assistant.py) |
| POST | `/api/v1/campaign-proposals` | [create, line 329](../../src/marketing_ai/api/v1/campaign_proposals.py) |
| POST | `/api/v1/campaign-proposals/generate` | [generate, line 352](../../src/marketing_ai/api/v1/campaign_proposals.py) |
| POST | `/api/v1/campaign-proposals/{draft_id}/approvals` | [request_approval, line 377](../../src/marketing_ai/api/v1/campaign_proposals.py) |
| POST | `/api/v1/campaign-proposals/{draft_id}/approvals/{approval_id}/decision` | [decide_approval, line 404](../../src/marketing_ai/api/v1/campaign_proposals.py) |
| POST | `/api/v1/campaign-proposals/{draft_id}/publish` | [publish, line 436](../../src/marketing_ai/api/v1/campaign_proposals.py) |
| GET | `/api/v1/campaign-proposals/{draft_id}` | [get, line 488](../../src/marketing_ai/api/v1/campaign_proposals.py) |
| GET | `/api/v1/campaign-proposals` | [list, line 498](../../src/marketing_ai/api/v1/campaign_proposals.py) |
| GET | `/api/v1/campaigns` | [list_campaigns, line 202](../../src/marketing_ai/api/v1/campaigns.py) |
| GET | `/api/v1/campaigns/{campaign_id}` | [get_campaign, line 231](../../src/marketing_ai/api/v1/campaigns.py) |
| POST | `/api/v1/campaigns/{campaign_id}/pause` | [pause_campaign, line 268](../../src/marketing_ai/api/v1/campaigns.py) |
| POST | `/api/v1/campaigns/{campaign_id}/resume` | [resume_campaign, line 292](../../src/marketing_ai/api/v1/campaigns.py) |
| GET | `/health/live` | [live, line 24](../../src/marketing_ai/api/v1/health.py) |
| GET | `/health/ready` | [ready, line 47](../../src/marketing_ai/api/v1/health.py) |
| POST | `/meta/connections/start` | [start, line 124](../../src/marketing_ai/api/v1/meta_connections.py) |
| GET | `/meta/connections` | [list_connections, line 142](../../src/marketing_ai/api/v1/meta_connections.py) |
| DELETE | `/meta/connections/{connection_id}` | [disconnect, line 151](../../src/marketing_ai/api/v1/meta_connections.py) |
| GET | `/meta/connections/ad-accounts` | [list_ad_accounts, line 166](../../src/marketing_ai/api/v1/meta_connections.py) |
| GET | `/meta/connections/ad-accounts/{external_account_id}/campaigns/{external_campaign_id}/insights` | [get_campaign_insights, line 175](../../src/marketing_ai/api/v1/meta_connections.py) |
| GET | `/api/v1/notifications` | [list_notifications, line 66](../../src/marketing_ai/api/v1/notifications.py) |
| POST | `/api/v1/notifications/{notification_id}/read` | [read_notification, line 89](../../src/marketing_ai/api/v1/notifications.py) |
| POST | `/api/v1/campaigns/{campaign_id}/analyze` | [analyze, line 146](../../src/marketing_ai/api/v1/recommendations.py) |
| GET | `/api/v1/campaigns/{campaign_id}/recommendations` | [list_recommendations, line 175](../../src/marketing_ai/api/v1/recommendations.py) |

Meta connection paths have no /api/v1 prefix. There is no invented public login, complete OAuth callback, proposal editing/autosave, universal approval inbox, standalone execution GET or apply-recommendation mutation in this surface.

## Phase 1 handoff

The project is sufficiently understood to plan a source-backed engineering report, with the explicit limits above. Academic/company facts and actual personal contributions still need confirmation. No bibliography claim, live screenshot or release result should fill those gaps by inference. Stop here until the user explicitly writes **START REPORT GENERATION**.






