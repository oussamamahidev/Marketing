# P00 — Architecture, Requirements, Glossary, and Decisions

Start with [the project guide](PROJECT_GUIDE.md). Next: [P01 repository foundation](P01-project-foundation.md). P00 describes the design baseline; later chapters distinguish implemented behavior from remaining requirements.

## 1. What We Built

P00 freezes the project's intended ownership, business constraints, vocabulary, architecture decisions, lifecycle and profitability model before coding. It provides a consistent reference for implementation, tests and review.

The phase itself creates no running web app, database tables, AI workflow or advertising connection. Its output is a set of explicit engineering decisions that later code must implement.

## 2. Objectives of This Phase

Agree on the seller workflow and module boundaries. Resolve all initial business-limit placeholders with owner-approved MVP assumptions. Define safe approval and uncertain-write behavior. Prevent different prompts from giving different meanings to money, stock, profitability, or campaign state.

## 3. Files Created

| Document | Responsibility |
|---|---|
| [Architecture overview](../architecture/overview.md) | Components, layers, authority and data flow |
| [Domain glossary](../architecture/domain-glossary.md) | Shared business vocabulary |
| [Non-functional requirements](../architecture/non-functional-requirements.md) | Measurable reliability/security/operational expectations |
| [Campaign state machine](../architecture/campaign-state-machine.md) | Design lifecycle and controlled transitions |
| [Profitability model](../architecture/profitability.md) | Cohorts, provenance and accounting edge cases |
| [ADR 001](../adr/ADR-001-modular-monolith.md) | Modular monolith |
| [ADR 002](../adr/ADR-002-postgresql.md) | PostgreSQL authority |
| [ADR 003](../adr/ADR-003-langgraph-state-machine.md) | Bounded LangGraph workflow |
| [ADR 004](../adr/ADR-004-celery-before-temporal.md) | Celery first, Temporal only when justified |
| [ADR 005](../adr/ADR-005-meta-gateway-abstraction.md) | Fixed Meta boundary |
| [ADR 006](../adr/ADR-006-human-approval.md) | Human approval bound to exact payload |
| [ADR 007](../adr/ADR-007-no-vector-db-mvp.md) | No MVP vector database |

These documents are the architecture checkpoint. [The P00 validation report](../architecture/p00-validation.md) records its validation evidence.

## 4. Files Modified

[PROJECT_CONTEXT.md](../../PROJECT_CONTEXT.md) records product ownership and binding architecture. [BUSINESS_CONSTANTS.md](../../BUSINESS_CONSTANTS.md) records finalized initial business assumptions. The root README links the design references and later developer workflows.

Numeric values live in the centralized specification/configuration system. Documentation explains them without creating a competing set of policy defaults.

## 5. Architecture Explanation

The MVP is one modular application with four responsibilities: entry/presentation, application orchestration, pure domain rules, and infrastructure adapters. PostgreSQL stores durable workflow facts. Redis/Celery eventually deliver background work. LangGraph eventually orchestrates constrained AI proposal steps.

```mermaid
flowchart LR
    User[Verified seller] --> API[HTTP boundary]
    API --> App[Application use case]
    App --> Rules[Deterministic domain rules]
    App --> DB[(PostgreSQL authority)]
    App --> Reads[Commerce reads]
    App --> AI[Bounded AI proposal]
    App --> Approval[Exact human decision]
    Approval --> Gateway[Fixed advertising gateway]
```

These are dependency boundaries. They do not require separate microservices. Internal commerce systems keep their own authoritative facts; the marketing app consumes narrow read projections.

## 6. Request / Data Flow

The intended lifecycle is: verified identity → owned product context → proposal → deterministic validation → exact human approval → renewed execution checks → durable intent → external operation → durable outcome or reconciliation → performance observation → later commerce-aware diagnosis.

Every arrow is an engineering responsibility. AI proposal does not imply approval. Approval does not skip current stock/budget checks. A lost external response does not imply failed creation. Performance reads do not establish delivered-order profit.

## 7. Theory You Need to Understand

### Requirements versus implementation

A requirement states intended behavior. Code and verification establish whether it exists. A design diagram can include planned components; a learning document must not claim that diagram is already deployed.

### Bounded contexts and ownership

Different modules may use the same word differently. Explicit ownership prevents marketing from modifying inventory or inventing delivered orders. A shared glossary narrows that ambiguity.

### Architecture decision records

An ADR explains a decision, its context, alternatives and consequences. It lets a later engineer reconsider a choice when evidence changes without guessing why it was made. An ADR is useful when it records a real tradeoff, not just a preferred library name.

### Functional and non-functional requirements

“A seller can approve a proposal” is functional. “An ambiguous external mutation is recoverable without blind retry” is a reliability requirement that also changes the design. Timeout, retention and recovery objectives must be traceable to approved configuration and measured evidence.

### Single source of truth

One centralized numeric specification avoids drift across prompts, configuration, policy and tests. Runtime typed settings should reject unresolved required values. Configuration is data passed to policy, not permission for policy to become optional.

## 8. Practical Implementation Explanation

Read the context first and write down what the marketing service owns. Read the glossary and assign consistent terms to local drafts, approval records, execution attempts and external objects. Follow the lifecycle and identify every financially sensitive transition.

Then read each ADR's consequences. PostgreSQL must hold durable evidence; ephemeral queues cannot become the only workflow record. LangGraph must remain bounded and separated from publication. A gateway must allow fixed capabilities rather than arbitrary model-selected tools. Human approval must bind the exact material payload, not a vague intent such as “advertise this product.”

Finally, compare requirements with approved constants. All business placeholders were resolved by the product owner's initial MVP decision. Later operational settings such as database sizing still need environment-specific approval and measurement; a resolved business policy is not a finalized production infrastructure plan.

## 9. Important Classes, Functions, Interfaces, and Schemas

P00 defines contracts conceptually; it does not implement runtime classes. The later concrete counterparts are:

| Concept | Later implementation |
|---|---|
| Tenant identity | `Principal`, `SellerContext` in P04 |
| Exact money and policy | `Money`, `AdvertisingPolicyConfig` in P05 |
| Trusted context | Reader protocols in P06 |
| Provider boundary | `MetaAdsGateway` in P08 |
| Durable proposal | Draft model/repository in P09 |
| Controlled AI | Graph state and strict proposal schema in P10 |
| Exact approval | Approval policy/repository in P11 |
| Mutation evidence | Execution/key records in P12 |
| Recovery | `ReconcileCampaign` in P13 |

## 10. Database Changes

None in P00. PostgreSQL is selected as an architectural authority, but session setup begins in P03 and business tables arrive in later migrations. Do not confuse selecting a database with deploying its schema.

## 11. API Changes

None in P00. The design establishes authenticated, seller-scoped use cases and error conventions. P01/P02 introduce the app and health behavior; later phases introduce business endpoints. The current OpenAPI document is the transport reference for the implemented checkpoint.

## 12. Security Considerations

The baseline forbids caller-selected seller scope, plaintext advertising tokens in ordinary storage/logs, unapproved financial writes, and AI-controlled arbitrary mutations. It requires exact approval, revalidation before dispatch, protected credential references and safe errors.

These requirements need implementation evidence. An ADR's existence is not a proof of encryption, tenant isolation, immutable audit, or production hardening.

## 13. Error Handling

The architecture defines stable public errors and honest uncertainty. Missing required configuration should block startup. Missing commerce facts should not become fabricated eligibility. An ambiguous provider write should be recoverable rather than blindly retried.

Later phases implement the canonical API envelope and individual error mappings. Read those implementations before claiming a particular current status code.

## 14. Testing Strategy

P00 documentation tests verify required files/sections, resolved named constants, links, policy references, state-machine constraints, profitability consistency and forbidden architecture bypasses. They make the design reviewable and catch specification drift.

They cannot execute features that do not exist yet. Later pure, contract, API, real database, resilience, AI and deployment checks provide the evidence for each implementation layer.

## 15. Commands Used

From the repository root, after the toolchain exists:

```bash
uv run --locked pytest -q tests/test_p00_documentation.py
rg --files docs/architecture docs/adr docs/learning
```

These commands inspect and validate documentation. They do not start Meta advertising or run a complete campaign.

## 16. How to Test It Manually

Choose one proposal-to-publication scenario. Explain who supplies seller identity, product facts, approval and provider credentials. Trace which component owns each step using the architecture overview. Verify every numerical threshold resolves to the centralized specification.

Try a changed budget after approval, expired approval, foreign seller product, unavailable inventory, and lost create response. For each, identify the required safe behavior in the design. Compare with the detailed current chapters to find implemented behavior and gaps. P00 manual validation is a design review; running-stack instructions begin in [the walkthrough](MANUAL_WALKTHROUGH.md).

## 17. Design Decisions

| Decision | Why now | When to reconsider |
|---|---|---|
| Modular monolith | Shared rules and simple operational footprint | Measured team/load/isolation need |
| PostgreSQL authority | Transactions and durable structured records | New requirement with demonstrated mismatch |
| LangGraph for AI steps | Explicit constrained state/control | Workflow requirements beyond its role |
| Celery before Temporal | Bounded background tasks first | Long-lived durable orchestration justifies complexity |
| Fixed gateway | Centralized authorization/transport contract | New provider through a preserved safe boundary |
| Exact human approval | Control financial side effects | Preserve approval even as UX evolves |
| No vector database | Owned structured context suffices | Validated retrieval need and evaluation evidence |

## 18. What I Should Learn From This Phase

- [ ] Explain the business problem without naming frameworks first.
- [ ] Name each source of truth and what marketing must not own.
- [ ] Explain every ADR and its tradeoff.
- [ ] Distinguish approved MVP assumptions from measured production values.
- [ ] Trace approval, intent, remote outcome and recovery separately.
- [ ] Identify planned features without presenting them as implemented.

## 19. Interview Questions From This Phase

1. **Why freeze architecture before coding?** Shared ownership, constraints and vocabulary prevent conflicting implementations and unsafe shortcuts.
2. **Why use a modular monolith?** It gives explicit boundaries while avoiding unnecessary distributed deployment complexity in the MVP.
3. **What makes a useful ADR?** Context, alternatives, decision, consequences and a reason to revisit it.
4. **Why is PostgreSQL authoritative?** Durable workflow facts require transactional storage independent of queue or model memory.
5. **Why is Meta ROAS insufficient for this product?** Reported conversions do not establish delivered, nonreturned commerce revenue or its true costs.
6. **Why must policy values be centralized?** Different copies drift and can weaken financial protection at different boundaries.
7. **Does design documentation prove a feature is secure?** No. Code behavior and adversarial/live verification are needed.
8. **Why avoid Temporal and vector storage initially?** Their additional complexity needs a concrete durable-orchestration or retrieval requirement.

## 20. Common Mistakes

Reading a future prompt as evidence of a current feature misrepresents the project. Treating approved MVP limits as measured production truth hides assumptions. Duplicating thresholds creates drift. Designing AI first and approval/recovery later leaves the highest-risk boundary undefined.

## 21. Debugging Guide

For conflicting definitions, find the owning context/glossary entry. For numerical disagreement, use BUSINESS_CONSTANTS and owner-approved configuration. For a lifecycle mismatch, compare design vocabulary with actual runtime enums. For claimed completeness, separate phase validation, provider composition, live evidence and later production gates.

## 22. Connection to Previous Phases

P00 is the prerequisite. It consumes the supplied product context, approved business decisions and complete prompt system. There is no earlier runtime phase to depend on.

## 23. Preparation for the Next Phase

P01 turns the architecture into a repeatable repository/toolchain. Keep imports side-effect free, establish package boundaries, lock dependencies, and create a reproducible Docker foundation. That makes later implementation and evidence review practical.

## 24. Final Phase Summary

### In one sentence

P00 defines the project's ownership, constraints and engineering decisions before implementation.

### Before this phase

The prompt library described work without one frozen local design reference.

### After this phase

Engineers can trace requirements and approved assumptions through consistent documents and ADRs.

### Most important engineering lesson

Explicit decisions and shared vocabulary make safe implementation possible; verified behavior is still required afterward.
