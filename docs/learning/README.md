# Learning Documentation — P00 to P23 and the Full Project Roadmap

Read [Understanding the Project](PROJECT_GUIDE.md) first. Use [the real manual walkthrough](MANUAL_WALKTHROUGH.md) to run the stack, verify authentication/database behavior, and understand the prerequisites for a real approved campaign. For installation details, see [the root README](../../README.md).

The [remaining prompts and global gates companion](PROMPT_ROADMAP.md) explains P24–P28 in more detail: goals, data flows, prerequisites, risks and the evidence required by their tests/reviews.

This learning set is based on the complete supplied prompt library and the current source code. P00–P23 have dedicated chapters. P22 delivery tooling is implemented with explicit acceptance blockers; P23 recovery tooling has local proof with production evidence still required; P24–P28 remain future roadmap items. The expanded P07–P14 chapters replace short summaries with actual code flows, theory, diagrams, tables, failure cases, testing, debugging, design decisions, interview answers, and limitations.

## Read the chapters in order

| Phase | Learning document                                                                     | Main question                                                                                                           |
| ----- | ------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| P00   | [Architecture and requirements](P00-architecture-requirements.md)                     | What are we building and which decisions constrain it?                                                                  |
| P01   | [Repository foundation](P01-project-foundation.md)                                    | How do packaging, tools, Docker and checks fit together?                                                                |
| P02   | [Configuration, logging and errors](P02-configuration-logging-errors.md)              | How does the app start safely and report failures?                                                                      |
| P03   | [PostgreSQL persistence](P03-postgresql-persistence.md)                               | Who owns sessions, transactions and schema changes?                                                                     |
| P04   | [Identity and tenant authorization](P04-identity-tenant-authorization.md)             | Who is calling and which seller resources can they use?                                                                 |
| P05   | [Advertising domain](P05-advertising-domain.md)                                       | Which deterministic rules protect money and lifecycle?                                                                  |
| P06   | [Commerce read adapters](P06-read-only-core-adapters.md)                              | Where do trusted product, stock, order and creative facts come from?                                                    |
| P07   | [Meta connection lifecycle](P07-meta-connection-lifecycle.md)                         | How do OAuth state and protected credential references work?                                                            |
| P08   | [Meta read gateway](P08-meta-read-gateway.md)                                         | How do fixed tools, schema mapping and bounded reads work?                                                              |
| P09   | [Campaign proposals](P09-campaign-proposals.md)                                       | How are seller-owned drafts persisted and replayed safely?                                                              |
| P10   | [AI campaign proposals](P10-ai-campaign-proposals.md)                                 | How is a model constrained to structured, read-only proposal work?                                                      |
| P11   | [Exact-payload approvals](P11-exact-payload-approvals.md)                             | What exactly does a human decision authorize?                                                                           |
| P12   | [Idempotent publication](P12-idempotent-campaign-publication.md)                      | When do we commit intent and call Meta?                                                                                 |
| P13   | [External mutation reconciliation](P13-external-mutation-reconciliation.md)           | How do we recover without blindly repeating a write?                                                                    |
| P14   | [Campaign management API](P14-campaign-management-api.md)                             | How do sellers inspect, pause and resume campaigns?                                                                     |
| P15   | [Background performance sync](P15-background-performance-sync.md)                     | How do Redis, Celery and PostgreSQL observations cooperate?                                                             |
| P16   | [Commerce-aware profitability analytics](P16-commerce-profitability-analytics.md)     | Which delivered financial facts are known, estimated or unavailable?                                                    |
| P17   | [Campaign diagnosis and recommendations](P17-campaign-diagnosis-recommendations.md)   | How is model advice grounded, bounded and persisted?                                                                    |
| P18   | [Seller assistant threads and SSE](P18-assistant-threads-sse.md)                      | How do bounded conversations reuse approved capabilities and survive disconnect?                                        |
| P19   | [Immutable audit, admin controls and notifications](P19-audit-admin-notifications.md) | How do SQL evidence, emergency write admission and owned dashboard messages cooperate?                                  |
| P20   | [Security hardening](P20-security-hardening.md)                                       | How do bounded bodies, verified Redis quotas, browser/media policies and supply chain gates protect existing workflows? |
| P21   | [Tracing, metrics and alerts](P21-observability.md)                                   | How do controlled spans, bounded labels, scrubbed errors and owned alert policies explain incidents safely?             |

| P22 | [Docker-host production delivery](P22-production-delivery.md) | How do exact-image checks, protected promotion, compatible migrations and rollback fit together? |
| P23 | [Backup, restore and recovery](P23-backup-restore-recovery.md) | How do consistent snapshots, real isolated restore, PITR and external reconciliation establish recovery evidence? |

## How to study a chapter

Each chapter has the mandatory 24 learning sections. Start with what was built, its objectives, architecture and data flow. Then read theory alongside implementation and important symbols. Finish with database/API/security/error behavior, verification, design tradeoffs, debugging, interview answers and the phase summary.

For each phase, trace at least one concrete example through the actual files. For an error, identify the first layer that should reject it. For a mutation, identify every local commit and the external side effect. Use the checklists to explain the flow in your own words.

Historical chapters describe the system at their phase checkpoint. Read their current-checkpoint notes and the project guide before using older setup commands. Phase completion evidence and deployment readiness are different: real provider composition and the future production gates are still necessary.

## Where to go for a specific topic

| Topic                                                   | Read                                                                                                                                                             |
| ------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Full feature roadmap and current gaps                   | [Project guide](PROJECT_GUIDE.md#complete-prompt-roadmap)                                                                                                        |
| Password-free local Docker and correct commands         | [Walkthrough steps 1–4](MANUAL_WALKTHROUGH.md#1-prepare-the-repository-and-shell)                                                                                |
| Local JWT, permissions and seller scope                 | [P04](P04-identity-tenant-authorization.md) and [walkthrough](MANUAL_WALKTHROUGH.md#5-create-a-local-only-development-identity)                                  |
| Money, policy and lifecycle                             | [P05](P05-advertising-domain.md)                                                                                                                                 |
| OAuth and vault/resolver distinction                    | [P07](P07-meta-connection-lifecycle.md) and [P08](P08-meta-read-gateway.md)                                                                                      |
| Prompt injection and structured validation              | [P10](P10-ai-campaign-proposals.md)                                                                                                                              |
| Hash, version and approval expiry                       | [P11](P11-exact-payload-approvals.md)                                                                                                                            |
| Commit timing and duplicate prevention                  | [P12](P12-idempotent-campaign-publication.md) and [P13](P13-external-mutation-reconciliation.md)                                                                 |
| Last known status versus uncertainty                    | [P14](P14-campaign-management-api.md)                                                                                                                            |
| Task retries, leases, quotas and snapshots              | [P15](P15-background-performance-sync.md)                                                                                                                        |
| Profitability and why Meta conversions are insufficient | [P16](P16-commerce-profitability-analytics.md), [Profitability contract](../architecture/profitability.md) and [guide](PROJECT_GUIDE.md#money-and-profitability) |
| Assistant streaming, idempotency and history            | [P18](P18-assistant-threads-sse.md) and [validation](../architecture/p18-validation.md)                                                                          |
| Evidence-based diagnosis and safe recommendations       | [P17](P17-campaign-diagnosis-recommendations.md) and [validation](../architecture/p17-validation.md)                                                             |

The files explain existing code and planned requirements separately. They do not authorize publishing campaigns, changing operational policy, or implementing every later prompt merely because the prompt library contains those instructions.

## Docker and external integration setup

Read [Docker local stack and live setup](DOCKER-local-stack-and-live-setup.md) for the dependency graph, protected configuration, real worker checks and the distinction between infrastructure health and live business readiness. The [manual integration checklist](../manual-integrations.md) lists active environment keys and remaining provider/vault/OAuth/context composition work.

## Frontend learning chapters

- [F01 — Atlas Studio foundation](../../frontend/docs/learning/F01-foundation.md): host identity, transport, tenant isolation, design and initial connection/campaign reads.
- [F02 — Proposals, exact review, approval and gated publication](F02-proposals-approvals-publication.md): corrected creation sequence, memory-only input/review, real version offsets, unknown-outcome recovery and manual verification. Paid generation/publication and independent canonical review remain live prerequisites.

Use the [frontend readiness receipt](../../frontend/docs/frontend-readiness.md) to distinguish executed engineering checks, real browser integration and production acceptance.

- [F03 — Campaigns, truthful analytics and advisory diagnosis](F03-campaigns-analytics-diagnosis.md): actual filters/cursors, UTC reporting, per-metric units/availability, daily chart gaps, provenance, explicit gated actions and local real empty-data evidence. Populated arithmetic/diagnosis LIVE remains blocked.

- [F04 — Four-intent assistant, notifications and restricted administration](F04-assistant-notifications-admin.md): exact request variants, immutable keyed POST SSE, UTF-8/framing validation, nested results, durable recovery diagram, identity/visibility cleanup, real notification targets and versioned global-control confirmation. Local thread/feed/control reads passed; successful campaign SSE and provider-backed generation remain live prerequisites.

- [F05 — Browser acceptance, static deployment and honest PFE demonstration](F05-browser-acceptance-static-deployment.md): final route/adverse-case audit, offline queue prevention, CSP-safe validation, static image/CI, digest pairing/rollback, actual local browser evidence and production/security blocks.
