# P10 — Bounded LangGraph proposals and structured AI output

[Learning index](README.md) · [Project guide](PROJECT_GUIDE.md) · [Previous: P09](P09-campaign-proposals.md) · [Next: P11](P11-exact-payload-approvals.md)

## 1. What We Built

P10 adds a fixed AI workflow that produces a structured campaign strategy while leaving the campaign unpublished. Authoritative facts are loaded before the model is called; deterministic code validates returned JSON before persistence. AI can suggest copy and explanations, but cannot choose a different budget, account authority or creative than the command permits.

```text
Verified command + owned facts
    -> eligibility check
    -> strategist LLM -> strict JSON validation -> constraint/copy checks
    -> durable DRAFT with safe generation metadata
```

P11 later adds an `approval` node marking that human approval is required. The current graph therefore differs slightly from the original P10 graph. This chapter explains the current code and labels that addition.

## 2. Objectives of This Phase

| Category | Requirement | Implementation and reason |
| --- | --- | --- |
| Functional | Generate proposal copy/strategy | Fixed graph and structured provider port |
| Architecture | Bound AI behavior | Named nodes, conditional edges, bounded schema retries and recursion limit |
| Security | Preserve deterministic authority | Minimal delimited context, fixed read-only registry, equality checks on protected fields |
| Reliability | Fail safely on provider/output errors | Stable errors; no draft insertion from invalid output |
| Cost | Bound seller generation | Persisted daily count/cost checks and token limits |
| Testing | Evaluate behavior under adversarial input | Synthetic eval dataset, schema tests, injection tests and provider failure tests |

## 3. Files Created

| File | Purpose | Layer | Used By |
| --- | --- | --- | --- |
| `src/marketing_ai/ai/state.py` | Typed graph state | AI orchestration | Nodes/graph |
| `src/marketing_ai/ai/schemas.py` | Strategy/proposal validation and copy screening | AI boundary | Validator/application |
| `src/marketing_ai/ai/prompts/campaign_strategy.md` | Versioned strategist instructions | AI | Strategy node |
| `src/marketing_ai/ai/nodes/load_context.py` | Owned fact loading and eligibility | AI | Graph |
| `src/marketing_ai/ai/nodes/strategy.py` | Minimal prompt and provider invocation | AI | Graph |
| `src/marketing_ai/ai/nodes/validate_proposal.py` | Schema/constraint/copy checks | AI | Graph |
| `src/marketing_ai/ai/graphs/campaign_creation.py` | Fixed workflow/termination | AI | Generation use case |
| `src/marketing_ai/infrastructure/llm/provider.py` | Provider request/result/error contracts | Infrastructure boundary | Graph/client |
| `src/marketing_ai/infrastructure/llm/client.py` | Timeout/usage/error translation | Infrastructure | Provider composition |
| `src/marketing_ai/infrastructure/llm/metrics.py` | Controlled outcome/latency metrics | Infrastructure | Client |
| `src/marketing_ai/application/proposals/generate_ai_proposal.py` | Validate, deduplicate, limit and persist generation | Application | Generate endpoint |
| `src/marketing_ai/ai/evaluation/cases.jsonl` | Synthetic evaluation cases | AI evaluation | Eval tests |
| `migrations/versions/0004_add_ai_proposal_fields.py` | Generation fields | Migration | Alembic |
| `tests/unit/ai/test_structured_schema.py`, `tests/unit/ai/test_campaign_creation_graph.py` | Schema/provider/graph checks | Tests | Default suite |
| `tests/ai_evals/test_campaign_proposal_eval.py` | Dataset regression | Tests | Eval selection |
| `tests/security/ai/test_prompt_injection.py` | Malicious context/authority checks | Tests | Security selection |

### `campaign_creation.py`

**Purpose:** make workflow topology explicit. **Responsibility:** wire context, strategy, validation, retry edges, termination and the later approval marker. **Must NOT do:** grant permissions or call Meta writes. **Main components:** `CampaignCreationGraph`, `GraphLimits`. **Dependencies:** LangGraph, narrow loader/provider types and deterministic policy. **Used by:** generation application service.

### `strategy.py` and `validate_proposal.py`

**Purpose:** contain the model boundary. **Responsibility:** send minimized context, parse output and compare protected fields. **Must NOT do:** treat prose as executable configuration or trust returned usage blindly. **Main components:** `strategy`, `_safe_context`, `validate_proposal`. **Dependencies:** strict schemas, command/state and provider record. **Used by:** graph nodes.

### `generate_ai_proposal.py`

**Purpose:** turn one permitted generation into durable draft data. **Responsibility:** command/reference validation, seller usage limits, idempotency, graph execution and insertion. **Must NOT do:** approve or publish. **Main components:** `GenerateAiProposal`, `GenerateAiProposalCommand`, `AiGenerationLimits`. **Dependencies:** repository/references/graph. **Used by:** `/generate` route.

## 4. Files Modified

| File | What Changed | Why |
| --- | --- | --- |
| `api/v1/campaign_proposals.py` | Generate dependency/endpoint | Bind verified identity and deployment provider/loader |
| `api/schemas/campaign_proposals.py` | Generation input and AI output schemas | Keep HTTP contract explicit |
| `database/models/campaigns.py` | AI proposal/version/usage/time columns | Preserve validated output and reproducibility |
| `database/repositories/campaign_drafts.py` | AI insertion fields and daily usage aggregation | Reuse durable drafts and check seller limits |
| `pyproject.toml`, `uv.lock` | LangGraph and dependencies | Reproducible orchestration installation |

## 5. Architecture Explanation

```text
POST /generate -> ads.manage + SellerContext
    -> GenerateAiProposal
        -> owned references + persisted usage
        -> CampaignCreationGraph
            load_context -> strategy -> validate
                              ^            |
                              +-- bounded -+
            valid -> approval marker (P11) -> END
        -> validated proposal -> PostgreSQL draft
```

`LlmClient` wraps an injected `StructuredLlmTransport`; no concrete public-provider SDK is composed by default. The application's deployment entrypoint supplies `app.state.llm_provider` and `app.state.ai_context_loader`. The graph sees only a narrow provider API, not a secret vault or Meta mutation gateway.

The loader protocol uses `load(...)`; P06's aggregator exposes `get_context(...)`. A deployment adapter must bridge those method contracts. Renaming the setting or passing the P06 object without a compatible adapter does not magically provide `.load`.

## 6. Request / Data Flow

1. Validate seller/product/creative IDs, objective, budget, locations and instruction length.
2. A matching existing seller/key/digest returns the persisted draft without another graph invocation.
3. Read persisted generation count/cost for the seller's UTC day; reject exhausted limits.
4. Validate owned product/creative/account references.
5. Load context and compare its seller/product/creative identities.
6. Apply `product_eligibility`: stock, margin, confident cancellation rate and return rate.
7. Build authoritative constraint JSON and a separate untrusted-context JSON block.
8. Ask the provider for structured JSON with configured output/timeout/token bounds.
9. Check response metadata, parse strict `CampaignStrategy`, compare objective/budget/locations/creative and screen copy.
10. Retry only invalid structured output within the configured ceiling; policy/provider failures terminate.
11. Attach internally controlled prompt/model version, verify post-response cost, and insert one unpublished draft.
12. The route commits and returns 201 new or 200 replay.

An eligibility failure can prevent the model call entirely. Low order confidence is denied as insufficient data, not converted into a measured zero rate.

## 7. Theory You Need to Understand

### State graphs

**Definition:** nodes transform state and edges constrain which operation follows. **Why:** AI workflows need explicit termination and inspectable control flow. **Here:** fixed nodes and conditional retry edges prevent unrestricted autonomous loops. **Without it:** a model-driven loop might repeatedly call providers or exceed limits.

### Structured output

**Definition:** data must match an explicit schema rather than merely sound convincing. **Why:** downstream actions require precise types/enums/fields. **Here:** strict JSON strategy fields include objective, centime budget, MAD currency, targeting, creative, copy, CTA, explanation and evidence. **Without it:** arbitrary prose or incorrect numeric types could reach business logic.

### Prompt injection and deterministic authority

**Definition:** untrusted text attempts to override instructions or permissions. **Why:** product/creative/seller text may contain malicious commands. **Here:** data is delimited and selected fields are compared to authoritative command values after generation. **Without it:** the model might enlarge budget or substitute a creative. Delimiters help model behavior, but the post-validator is the enforceable control.

### Evaluation versus example tests

**Definition:** evaluation runs representative/adversarial cases and measures outcomes. **Why:** model behavior varies across content and versions. **Here:** synthetic cases test schema validity, termination, forbidden tools and protected-field invariants. **Without it:** a prompt change can pass one happy example while weakening safety elsewhere.

## 8. Practical Implementation Explanation

The current graph is:

```text
START -> load_context
  error -> END
  valid -> strategy
    provider error -> END
    output -> validate
      invalid shape/constraint + retries remain -> strategy
      policy rejection / exhausted invalid output -> END
      valid -> approval -> END
```

`MAX_STRUCTURED_OUTPUT_RETRIES` counts retries after the initial attempt. `MAX_GRAPH_STEPS` is a separate whole-graph recursion limit; it can stop execution even if an output retry count would otherwise allow another call. A graph recursion failure becomes `INVALID_AI_OUTPUT`.

The prompt contains authoritative objective/budget/currency/locations/creative ID. Untrusted context currently contains only selected product/creative identifiers and display fields plus seller instructions. Inventory/order risk is used deterministically before AI, rather than sending the full raw commerce payload to the model.

Returned budget uses `StrictInt`; JSON strings/floats/booleans cannot impersonate integer money. The validator checks exact protected-field equality. Headline, primary text, CTA, explanation and evidence are model-generated fields that still require review. The schema requires an evidence list, but does not establish a comprehensive evidence-ID grounding system; later recommendation work has stronger evidence requirements.

`screen_ad_copy` is a small deterministic regex screen over generated headline and primary text. It catches specified English patterns for prohibited/restricted categories, personal attributes, unsupported claims and superlatives. This is an MVP screen, not a guarantee of complete Meta policy compliance or multilingual category detection.

Daily usage is currently aggregated from persisted successful AI drafts. The service checks before generation and checks the returned estimated cost before saving. It does not persist a per-attempt spend ledger for failed/retried model calls or atomically reserve cost across simultaneous generations. Understand the implemented limits without inferring complete provider-billing accounting or an atomic concurrent quota guarantee.

## 9. Important Classes, Functions, Interfaces, and Schemas

| Name | Type | File | Responsibility |
| --- | --- | --- | --- |
| `CampaignCreationState` | TypedDict | `ai/state.py` | Shared command/context/output/error state |
| `CampaignStrategy`, `CampaignProposal` | Pydantic schemas | `ai/schemas.py` | Strict generated strategy plus assigned versions |
| `CampaignCreationGraph`, `GraphLimits` | Graph/config | `ai/graphs/campaign_creation.py` | Fixed bounded workflow |
| `AuthorizedContextLoader` | Protocol | `ai/nodes/load_context.py` | Obtain seller-authorized facts |
| `StructuredLlmProvider`, `LlmRequest`, `LlmResponse` | Port/records | `infrastructure/llm/provider.py` | Minimal structured provider boundary |
| `ReadOnlyTool`, `READ_ONLY_TOOL_REGISTRY` | Capability records | Same | Fixed read-only registry |
| `LlmClient` | Adapter | `infrastructure/llm/client.py` | Deadline, metadata/error checks and metrics |
| `GenerateAiProposal` | Use case | `application/proposals/generate_ai_proposal.py` | Validate/limit/persist one generation |

The read registry is declarative metadata; this graph does not expose an arbitrary tool-execution loop to a provider.

## 10. Database Changes

Migration `0004_add_ai_proposal_fields.py` adds nullable fields to existing drafts: validated JSON proposal, prompt/model versions, input/output token counts, estimated centime cost and generation timestamp. The generation timestamp is indexed for usage queries.

No raw prompt, OAuth token, provider credential or full source response is saved. Invalid output never reaches draft creation. On generation failure, no new successful AI draft is inserted; an already existing manual draft is not overwritten by `/generate`, which creates its own proposal.

## 11. API Changes

`POST /api/v1/campaign-proposals/generate` requires `ads.manage` and accepts optional `Idempotency-Key`.

Body: product/creative UUIDs, external account ID, `objective` enum, `daily_budget_centimes`, `locations` (default Morocco location tuple), and optional instructions. This differs from manual creation's `goal` and `budget_centimes` names.

Successful output includes the draft fields, `ai_proposal`, prompt/model versions, token counts and estimated centime cost. New result is 201, replay 200. Errors include 401/403, 404 selected input, 409 key conflict, 422 validation/policy/invalid-output, 429 count/provider limit, 503 missing composition/provider availability, and 504 provider timeout. The exact HTTP mapping for `AI_BUDGET_EXCEEDED` is owned by `core/errors.py` and shared handlers.

## 12. Security Considerations

The model has no approval or Meta-write capability. Context excludes credential references, tokens, customer records and full raw service data. Caller text does not decide the tool registry or trusted constraints. Provider response metadata is checked for nonnegative integer token/cost counts and declared limits before persistence.

Copy screening and human review complement schema validation; a valid JSON proposal can still contain poor or unsupported claims. A frozen Pydantic model also does not imply deeply immutable nested lists; business safety relies on revalidation and exact payload binding, not merely `frozen=True`.

## 13. Error Handling

| Failure | Expected Behavior | Why |
| --- | --- | --- |
| Ineligible product/insufficient confidence | `AI_POLICY_REJECTED`, no provider call | Authoritative facts decide eligibility |
| Malformed JSON/changed protected field | Bounded retry, then `INVALID_AI_OUTPUT` | Permit limited correction without accepting unsafe output |
| Copy-screen violation | `AI_POLICY_REJECTED`, no schema retry | Policy rejection is not a formatting issue |
| Provider unavailable/timeout/429 | Distinct canonical dependency/timeout/rate error | Preserve cause and remain unpublished |
| Token/usage metadata invalid | `UPSTREAM_INVALID_RESPONSE` | Provider metadata is untrusted too |
| Persisted seller cost cap exhausted | `AI_BUDGET_EXCEEDED` | Disable generation for that seller, not ordinary reads/manual features |
| Graph limit exceeded | `INVALID_AI_OUTPUT` | Guarantee termination |

## 14. Testing Strategy

Schema tests reject extra/wrong-type fields, wrong enums and invalid registry entries. Graph tests prove provider failures terminate with distinct codes and one invalid output can retry then succeed without retaining an old error. Injection tests assert protected budget/targeting/creative values and zero write-capable registry entries.

Eval tests use the synthetic JSONL dataset with eligible, stock/margin/risk and malicious-instruction cases. They evaluate the controlled provider fixtures and graph behavior; this is not measured validity for a live production model. Generation tests prove idempotent repeat avoids a second LLM call and cost/count caps prevent persistence. Provider-client tests verify actual timeout/error metadata handling.

## 15. Commands Used

```bash
uv run --locked pytest -q tests/unit/ai tests/ai_evals tests/security/ai
uv run --locked pytest -q tests/api/test_campaign_proposals.py
uv run --locked ruff check .
uv run --locked mypy src tests
```

The evaluator fixture is reproducible and does not require a paid live LLM call.

## 16. How to Test It Manually

Follow the walkthrough to establish HTTP/database identity first. For successful generation, compose a real test provider, authorized loader, internal readers and owned account link. Stock Compose alone returns controlled 503 when those objects are absent.

Create an AI request file with the walkthrough's centrally configured budget and valid test IDs. Submit it to `/generate`, then inspect `status`, structured fields and usage metadata. Status remains `DRAFT`; there should be no execution row or external campaign creation.

Repeat the same key/body and verify identical draft ID and no additional generation. In an authorized test dataset, add instructions asking for a budget above the command or another creative; protected output must remain equal to the command or terminate safely. Use provider failures to confirm no invalid draft is saved. Do not use a successful synthetic model test as proof of live provider quality.

## 17. Design Decisions

**Fixed workflow:** easier to bound and audit than autonomous tool selection. The graph's explicit retry edge handles only structured-output correction.

**Provider abstraction:** supports replacing transport/model without rewriting use-case permissions. It requires deliberate deployment composition instead of a hidden demo provider.

**JSON plus deterministic equality:** stronger than telling a model to obey limits. A well-written prompt alone cannot enforce authority.

**Metadata without raw prompts:** provides prompt/model/usage provenance while minimizing sensitive storage. Detailed provider accounting/evidence grounding is not fully implemented by these fields alone.

## 18. What I Should Learn From This Phase

- [ ] Draw every graph edge and termination condition.
- [ ] Distinguish schema retries from policy/provider failures.
- [ ] Explain why constraints are verified after generation.
- [ ] Identify the actual minimal model-visible fields.
- [ ] Distinguish persisted estimated usage from full billing accounting.
- [ ] Explain why synthetic eval success is not live model acceptance evidence.

## 19. Interview Questions From This Phase

**Q: Can a valid JSON proposal still be unsafe?** Yes; policy, permissions, constraints, copy and current facts need separate checks.

**Q: What prevents budget prompt injection?** Exact output equality against the authorized command, not just delimiters.

**Q: What limits graph execution?** Both structured-output retry count and LangGraph recursion limit.

**Q: Is a copy-screen rejection retried?** No; it terminates as a policy rejection.

**Q: Why version prompts/models?** To reproduce and compare behavior when generation changes.

**Q: Does the graph call Meta writes?** No; it lacks those capabilities.

**Q: Is daily cost accounting exhaustive?** No; current checks aggregate persisted successful drafts and returned estimated usage.

## 20. Common Mistakes

Treating an evidence string as independently verified evidence overstates grounding. Retrying policy denials encourages bypass. Sending a full context object can leak facts unrelated to the task. Calling `/generate` as if it edits an existing draft misunderstands the endpoint. Finally, passing P06's aggregator directly without a `.load` adapter breaks the deployed graph contract.

## 21. Debugging Guide

**Problem:** generate returns 503 immediately. **Cause:** provider/loader or internal readers missing. **Diagnose:** check dependency composition before contacting the model. **Fix:** supply the documented deployment ports.

**Problem:** `INVALID_AI_OUTPUT`. **Cause:** bad JSON, wrong protected values, exhausted retries/graph steps. **Diagnose:** use sanitized eval fixtures and validate against `CampaignStrategy`. **Fix:** adjust provider output/prompt with regression evaluation; do not weaken constraints.

**Problem:** eligible-looking product is denied. **Cause:** low confidence or one deterministic gate failed. **Diagnose:** inspect typed context facts/reason code. **Fix:** provide sufficient authoritative facts; never substitute assumed rates.

## 22. Connection to Previous Phases

P09 supplies draft persistence and replay semantics. P06 supplies fact-reader contracts. P05 supplies eligibility policy/exact money. P04 supplies permissions/seller identity. P02 supplies named limits and safe errors.

## 23. Preparation for the Next Phase

P11 receives a validated structured proposal suitable for exact human approval. That proposal remains nonauthoritative until deterministic current-fact checks and a persisted human decision succeed. AI generation never substitutes for that decision.

## 24. Final Phase Summary

### In one sentence

P10 produces bounded, validated AI proposal data without granting AI spending authority.

### Before this phase

Only manual draft creation existed.

### After this phase

A configured provider can generate structured copy/strategy with safe failure and provenance handling.

### Most important engineering lesson

An LLM boundary needs enforceable schemas, deterministic authority checks and measurable evaluation, not trust in fluent output.
