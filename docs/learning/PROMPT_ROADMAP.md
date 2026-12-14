# Reading the Remaining Prompts and Whole-System Gates

The complete source library is `Maroc_Affiliate_Prompt_System_v2.md`. [The chapter index](README.md) covers the implemented P00–P23 learning sequence; [the project guide](PROJECT_GUIDE.md) explains how those phases work together. P16 now has an [implemented learning chapter](P16-commerce-profitability-analytics.md). P17 now has an [implemented learning chapter](P17-campaign-diagnosis-recommendations.md). P19 now has an [implemented learning chapter](P19-audit-admin-notifications.md). P22 now has an [implemented delivery chapter](P22-production-delivery.md) with explicit acceptance blockers. P23 now has an [implemented recovery chapter](P23-backup-restore-recovery.md) with an explicit production evidence boundary. This companion explains P24–P28 and the global review prompts as **planned requirements**; it does not implement those later phases or mark their gates complete.

## What every phase prompt is asking for

An implementation prompt defines a focused change with dependencies, allowed files, forbidden scope, architecture, error/security behavior and acceptance criteria. Its testing prompt then tries to break that change without adding unrelated features. Its validation prompt reviews evidence and returns a gate decision.

The order matters. An AI explanation depends on trustworthy calculations. A production pipeline depends on meaningful tests. A restore claim depends on a measured restore. A feature's name in a prompt is not proof that a corresponding file, route, task or cloud service exists.

For P00–P23, use the dedicated chapters rather than repeating the prompts verbatim. They show where actual code follows the design and where provider composition, scheduler registration or policy checks remain incomplete.

## P16 — Commerce-aware profitability analytics

**Current implementation:** use [the detailed P16 chapter](P16-commerce-profitability-analytics.md) for actual files, APIs, calculations, tests and manual commands. The overview below explains the requirement; real Orders attribution and Meta timezone acceptance remain explicit prerequisites.

**Business goal:** explain advertising results in terms of delivered commerce revenue and true costs. A reported provider conversion is not a delivered cash-on-delivery order.

**Flow:** owned campaign/time range → persisted advertising observations → authoritative order outcomes and product cost facts → aligned cohort/attribution calculation → selected analytics response with provenance.

**What to understand:** revenue, returns, delivery costs, COGS, ad spend, contribution and delivered ROAS answer different questions. Cohort alignment prevents attributing a late delivered order to the wrong observation period. Configuration versions prevent a future delivery-cost assumption from silently rewriting historical explanations. Cadence observations of cumulative daily metrics must not be added as incremental spend.

**Depends on:** P15 snapshots, P06 commerce facts, P04 seller scope, P05 exact money and the [profitability contract](../architecture/profitability.md).

**Convincing verification:** reconcile a known delivered/returned order fixture against integer-centime spend and cost. Include zero spend, missing COGS, partial sync, attribution lag, repeated orders and cross-seller campaign requests. Unknown inputs should produce explicit insufficient evidence, not invented zero costs.

## P17 — Evidence-based AI diagnosis

**Current implementation:** see [the detailed P17 chapter](P17-campaign-diagnosis-recommendations.md) for actual files, routes, policy, persistence, tests and manual commands. A real model provider still requires trusted deployment composition. The overview below summarizes the original product goal.

**Business goal:** explain a campaign's observed performance and propose supported recommendations. This is distinct from creating its initial strategy.

**Flow:** verified seller/campaign intent → deterministic analytics and evidence → bounded diagnosis workflow → strict structured recommendations → policy-checked explanation and provenance.

**What to understand:** the model should explain calculated facts, not calculate money from free-form text or invent missing attribution. Young campaigns and low-confidence samples need explicit insufficient-data behavior. A recommendation to pause, change budget or target a different audience is not permission to execute that action.

**Depends on:** P16 truthful analytics, P10 structured workflow/provider limits and the existing identity/policy boundary.

**Convincing verification:** controlled datasets with known metrics and expected conclusions, misleading product text, young campaigns, missing evidence and contradictory facts. Evaluate grounding, numeric consistency, safety, uncertainty and bounded model usage. Separate semantic evaluation from schema-only validation.

## P18 — Seller assistant threads and SSE

**Current implementation:** [the detailed P18 chapter](P18-assistant-threads-sse.md) documents actual typed intents, SSE, durable receipts, limits, retention, tests and manual commands. The overview below summarizes the product requirement.

**Business goal:** provide an interactive assistant that can retrieve relevant owned context and explain the allowed workflow over a conversation.

**Flow:** authenticated owned thread → constrained intent → allowed read/context or proposal/diagnosis use case → streamed structured events → durable conversation facts as designed.

**What to understand:** conversation history is untrusted content, not a permission grant. Thread IDs need seller ownership just like draft IDs. SSE is a long-lived HTTP response with bounded duration, disconnect handling and controlled error events; it is not unlimited background execution. Reconnecting a stream must not duplicate sensitive writes.

**Depends on:** P10 proposal, P17 diagnosis, established use cases, tenant isolation and configured stream bounds.

**Convincing verification:** foreign thread access, invalid intents, tool-name injection, long/oversized instructions, stream ordering, client cancellation, timeout and reconnect behavior. Sensitive actions still need explicit human approval; chat text cannot grant itself that approval.

## P19 — Immutable audit, kill switch and notifications

**Current implementation:** [the detailed P19 chapter](P19-audit-admin-notifications.md) documents actual audit triggers, durable admission, global SQL control, owned notifications, tests and manual commands. Production privilege/capacity policy and live Meta composition remain deployment responsibilities.

**Business goal:** make sensitive operations attributable and allow an authorized administrator to disable dispatch when needed.

**Flow:** sensitive decision/action → append-only audit evidence → protected dispatch-gate check → permitted operation → notification referencing the owned durable result.

**What to understand:** ordinary logs can be dropped, rotated or unavailable and are not an immutable audit ledger. A kill switch must be checked at the actual dispatch boundary, not just when a proposal is created. Notifications communicate state; they do not become a competing workflow authority or expose another seller's records.

**Depends on:** approval/publication/recovery/control use cases and their actor/correlation evidence.

**Convincing verification:** audit records survive failures and cannot be modified through ordinary runtime privileges; disabled dispatch performs no external mutation; foreign notification references reveal no data. Define how audit-storage failure affects a financially sensitive operation.

## P20 — Production hardening

**Current implementation:** see [P20 learning](P20-security-hardening.md),
[threat model](../security/threat-model.md) and [controls](../security/security-controls.md)
for actual HTTP/Redis/browser/media boundaries and supply chain checks. The new
required body byte ceiling has no invented default; deployment must supply it.

**Business goal:** enforce security controls consistently around the already-built workflows.

**Flow:** incoming browser/API request → authenticated identity and bounded input → origin/header/rate policy → owned use case → controlled outbound requests and sanitized output.

**What to understand:** CORS is a browser read policy, not server authorization. CSRF requirements depend on the chosen browser authentication mechanism. A header or correlation ID must not let a caller evade limits. SSRF defense needs the actual outbound fetch behavior, not just a hostname check on metadata. Dependency/container scanning complements code review rather than proving tenant safety.

**Depends on:** the implemented routes, integration boundaries, assistant behavior and audit/gate policy.

**Convincing verification:** per-seller/API-class rate enforcement, body/prompt
bounds, malicious metadata destinations, chosen-origin policy, unauthorized
mutations, sanitized errors and secrets absent from artifacts. P20 replaces P14's
old no-op action fallback with common distributed admission. No media fetcher is
implemented; DNS/redirect enforcement is a requirement of future retrieval.

## P21 — Tracing, metrics and alerts

**Current implementation:** see [P21 learning](P21-observability.md), [validation](../architecture/p21-validation.md), [dashboards](../../monitoring/grafana/README.md) and [alert response](../runbooks/alert-response.md). Controlled telemetry is implemented; deployment thresholds, protected endpoints and live alert routing still require explicit configuration.

**Business goal:** explain an operational incident across HTTP, AI, Meta, database and workers using controlled telemetry.

**Flow:** request/correlation context → bounded span attributes and safe metric labels → worker propagation → scrubbed export → meaningful alert with owner/runbook.

**What to understand:** high-cardinality labels such as seller IDs, arbitrary URLs or exception text can make metrics expensive and leak information. Trace context can link events without exporting tokens or full prompts. An alert must describe an actionable symptom; generic resource alarms cannot explain stuck mutations or failed performance sync.

**Depends on:** the real workflow and worker boundaries, structured logging and actual retry/error semantics.

**Convincing verification:** trace one request through its task/provider operation; inspect exported telemetry for secrets and uncontrolled labels; fail telemetry export and verify core behavior remains bounded and safe. Test alerts against known failure signals and their runbooks.

## P22 — CI, deployment, migrations and rollback

**Current implementation:** see [P22 learning](P22-production-delivery.md), [deployment](../deployment/deployment.md) and [validation](../architecture/p22-validation.md). The owner selected Docker hosts and manual promotion through GitHub protected environments. Hosted and security acceptance are not yet complete.

**Business goal:** turn a verified repository into a repeatable release process.

**Flow:** deterministic install → quality/tests/evaluation/scans → immutable image → controlled migration → staging deployment → safe smoke and sandbox acceptance → approved promotion → observation/rollback when needed.

**What to understand:** a healthy container image is only one release artifact. Database and old/new application versions must remain compatible during rollout and rollback. Expand/migrate/contract separates adding compatible schema, moving usage/data, and removing old schema. Deploy identities need least privilege and protected credentials.

**Depends on:** earlier functional/security/telemetry gates and actual deployment contracts.

**Convincing verification:** failing a migration or smoke check stops promotion; old/new images remain compatible with the intended schema window; rollback has a documented trigger and preserves durable evidence. No secret belongs in workflow YAML or Docker build arguments. The implementation is not evidence that hosted approval, real sandbox acceptance or image security has passed.

## P23 — Backup, restore and recovery objectives

**Current implementation:** [recovery learning](P23-backup-restore-recovery.md), [runbook](../runbooks/database-restore.md) and [validation](../architecture/p23-validation.md). Signed/encrypted logical restore runs against an isolated real database; managed PITR/full-service DR01 and the prior release gate remain unproven.

**Business goal:** recover authoritative PostgreSQL facts after loss and prove the recovery meets approved objectives.

**Flow:** protected backup plus required write-ahead-log history → isolated restore → schema/data-integrity checks → measured recovery/data-loss evidence → operational report.

**What to understand:** backup success is not restore success. RTO measures recovery duration; RPO measures the acceptable lost-data interval. Encryption, restricted access and retention are operational requirements. Restored mutation state may need reconciliation with Meta, because remote objects are not rolled back with the local database.

**Depends on:** PostgreSQL authority, migration/deployment procedure and [approved recovery constants](../../BUSINESS_CONSTANTS.md#9-recovery-objectives-p23-dr01).

**Convincing verification:** restore into disposable isolated infrastructure, inspect exact seller/resource relationships and workflow evidence, record measured recovery and loss window, and verify access to protected credentials is managed separately. Where a later prompt's illustrative recovery target conflicts with owner-approved constants, the centralized constants govern.

## P24 — Final documentation and intern handoff

**Business goal:** let a new engineer operate, modify and explain the system without undocumented tribal knowledge.

**Flow:** verified implementation/contracts → accurate developer/API guide → runbooks, evaluation guide, setup/release procedures → reproducible handoff exercise.

**What to understand:** documentation must reflect deployed behavior and known gaps, not simply copy desired prompt text. An intern should trace ownership, approval, transactions and recovery, reproduce setup, and know which dependency owner to contact. The current learning regeneration is useful preparation; it does not complete a future production handoff gate by itself.

**Depends on:** earlier implemented phases and their operational evidence.

**Convincing verification:** a fresh reader follows documented commands, confirms route/schema/worker contracts and handles a controlled incident through the runbook. Links, environment references and startup instructions should agree with the actual repository.

## P25 — Fulfilled-commerce conversion events (optional)

**Business goal:** send approved server-side events representing authoritative fulfilled commerce outcomes.

**Flow:** owned order lifecycle evidence → approved event mapping → stable event identity → bounded idempotent provider delivery → durable delivery evidence.

**What to understand:** provider-reported purchase and delivered-order truth are different. Event deduplication needs a stable business event ID, not a new random ID on retry. Minimize customer data and obey the approved privacy/consent contract. A retry must not create repeated logical conversions.

**Depends on:** trustworthy order outcomes, gateway boundaries, audit/idempotency and production hardening.

**Convincing verification:** duplicate event delivery, late order transitions, unsupported lifecycle, cross-seller order references, controlled provider failure and absence of unnecessary customer data. This is an extension, not a prerequisite to P15 observations.

## P26 — Recommendation-first automation rules (optional)

**Business goal:** consistently suggest actions when trustworthy metrics match a configured rule.

**Flow:** approved rule configuration → owned sufficiently confident metrics → deterministic rule evaluation → recommendation/proposed action → human approval before a sensitive mutation.

**What to understand:** automation can automate detection and recommendation without authorizing automatic spend. Cooldowns, duplicate suppression and confidence prevent noisy repeated recommendations. A configured threshold must remain traceable to centralized business policy.

**Depends on:** P16 analytics, diagnosis/recommendation vocabulary, exact approval, audit and kill-switch dispatch.

**Convincing verification:** boundary conditions, insufficient data, repeated evaluations, cooldown and foreign seller data. Prove no rule bypasses required approval or directly invokes a financial write.

## P27 — Temporal when justified (optional)

**Business goal:** introduce durable long-running orchestration only if measured workflow requirements justify it.

**Flow:** justified workflow decision → durable deterministic orchestration → bounded activities using existing use cases → observed recovery/cancellation/approval behavior.

**What to understand:** Temporal and Celery have different roles. Durable workflow replay requires determinism and careful activity boundaries. A new orchestrator must not become a second authority for financial policy or discard existing database/key/approval evidence. Migration has operational cost and should have an ADR supported by real need.

**Depends on:** the existing safe workflows and a documented durable-orchestration requirement. It is not an MVP dependency simply because it appears in the library.

**Convincing verification:** worker restart/replay, long approval waits, cancellation, duplicate activities and compatibility with original operation keys. Existing Meta safety and PostgreSQL evidence must survive.

## P28 — Additional provider boundary (optional)

**Business goal:** prepare an abstraction for other advertising channels while preserving the proven Meta behavior.

**Flow:** owned provider-specific account → registered allowed capability → shared central authorization/policy/approval → typed provider adapter → durable outcome.

**What to understand:** providers need not have identical currency, status, object, idempotency or reporting semantics. Generalization must express those differences instead of erasing safety requirements. The prompt asks for a boundary and contract evidence, not installation of future channel SDKs.

**Depends on:** stable Meta contracts and central safety behavior.

**Convincing verification:** existing Meta regressions unchanged, unauthorized provider selection blocked, unsupported capability rejected, and contract tests showing the new boundary cannot bypass central approval/audit/policy.

## Whole-system review gates

| Prompt | What it establishes | Useful evidence |
|---|---|---|
| S01 | Authorized security testing across identities, tenant references, OAuth, tools, prompts, data and artifacts | Finding, attack scenario, impact, reproduction, mitigation, detection and regression test |
| P01-PERF | Measured performance/load behavior under isolated provider latency and realistic concurrency | Latency percentiles, throughput/error rates, pools, queue age, memory, provider tokens/cost and bounded workload |
| R01 | Recovery under injected database/broker/provider/process failures | Durable evidence before/after, preserved original key, no blind duplicate mutation, recovery time |
| A01 | AI grounding, safety, uncertainty and quality beyond schema validity | Curated cases, expected criteria, numeric consistency, injection resistance and versioned evaluation |
| D01 | A deployment meets its actual migration/config/image/smoke/rollback contract | Versioned artifacts, safe authenticated reads, worker capability and failure-stop evidence |
| DR01 | Backup restoration actually satisfies centralized recovery objectives | Isolated restored data, measured elapsed time/loss, integrity and access checks |
| E2E01 | One complete seller workflow behaves correctly across integrations | Owned context, generated proposal, exact human decision, paused creation, controls, snapshots and later analytics |
| PRR01 | A documented launch decision based on all required evidence | Gate results, unresolved risks with owners, operational ownership and explicit release decision |

These exercises belong in authorized test/staging environments with controlled provider behavior. They are not instructions to attack third parties, load-test production, generate real spend, or erase a developer's volumes.

## How to use these prompts while learning

For each phase, write down its inputs, authoritative outputs and sensitive side effects. Identify who checks seller scope, which policy protects money, where approval binds intent, what is committed before external dispatch, and how a failure is classified. Then name the evidence that would prove the behavior.

Keep three statements distinct: “the prompt requires this,” “the repository implements this,” and “the integrated deployment has verified this.” This distinction is essential to explaining the project honestly.
