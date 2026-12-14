# P17 — AI campaign diagnosis and evidence-based recommendations

Read [the project guide](PROJECT_GUIDE.md), [the P16 analytics chapter](P16-commerce-profitability-analytics.md), [the profitability contract](../architecture/profitability.md), and [P17 validation evidence](../architecture/p17-validation.md) with this chapter. Advice in P17 is not a campaign command.

## 1. What We Built

P17 adds a bounded diagnosis flow for a seller-owned published campaign. It reads P16 performance/profitability evidence, adds only numeric stock and gross-margin facts from configured internal services, determines a signal in code, requests a constrained explanation, validates every output claim, and stores the result and its provenance in PostgreSQL.

The purpose is to make advice useful without letting a language model establish financial truth, invent benchmarks, or mutate an ad account. Advice that could affect spend or campaign delivery is explicitly marked as requiring approval; every API response says `executable: false`.

```text
P16 owned metrics + current campaign + minimal stock/margin facts
    ↓
Deterministic evidence sufficiency and signal classification
    ↓
Bounded structured model explanation, with no tools
    ↓
Exact evidence and policy validation
    ↓
Persisted advisory diagnosis with model/prompt/evidence provenance
```

Before P17, P10 could generate initial campaign proposals and P16 calculated performance, but no diagnosis ledger or recommendation API existed. P17 adds a manager-only analysis request and a read-only list of saved results. It does not implement P18 conversations or automatic campaign actions.

## 2. Objectives of This Phase

| Category | Completed requirement, method and reason |
|---|---|
| Functional | Classify insufficient data, stock/return/cancellation/margin risk, mixed Meta versus delivered evidence, losses and positive contribution deterministically. |
| Functional | Request a strict diagnosis schema with summary, exact evidence, likely causes, recommendation type/change, confidence, caveats and approval requirement; persist the result and AI run provenance. |
| Architecture | Separate domain policy, application context and transactions, LangGraph/provider boundary, PostgreSQL repository and thin API routes. |
| Security | Apply verified seller/actor context, `ads.read`/`ads.manage`, strict numeric evidence allowlists, no raw PII, no model tools, and deterministic output validation. |
| Reliability | Reserve daily run count/cost in a PostgreSQL transaction before model I/O, make idempotent results durable, bound model retries/tokens/time/steps, and conservatively account for uncertain charges. |
| Testing | Exercise semantic scenarios, attacks, authenticated API behavior, concurrent PostgreSQL reservations, source-contract scope and provider failure behavior. |

All thresholds come from `BUSINESS_CONSTANTS.md` through typed settings: campaign age, budgets and seller ceiling, increase/cooldown, stock, margin/return/cancellation limits, model steps/retries/time/tokens, seller daily run/cost limits, idempotency TTL, and page limits. P17 adds no numeric business default.

## 3. Files Created

Paths are relative to the repository root.

| File | Purpose | Layer | Used by |
|---|---|---|---|
| `src/marketing_ai/ai/prompts/campaign_analysis.md` | Versioned advisory instructions | AI | Analysis node |
| `src/marketing_ai/ai/nodes/load_campaign_metrics.py` | Stop before model call when evidence is insufficient | AI | Analysis graph |
| `src/marketing_ai/ai/nodes/analyze_performance.py` | Safe prompt, bounded provider call and usage mapping | AI | Analysis graph |
| `src/marketing_ai/ai/graphs/campaign_analysis.py` | Bounded state machine and output validation | AI | Analyze use case |
| `src/marketing_ai/ai/analysis_schemas.py` | Strict schema and exact grounding validator | AI | Graph and persistence |
| `src/marketing_ai/domain/advertising/diagnosis.py` | Allowlisted facts, signals and action policy | Domain | Context and graph |
| `src/marketing_ai/application/recommendations/__init__.py` | Application package | Application | Python imports |
| `src/marketing_ai/application/recommendations/contracts.py` | Typed limits, run and repository/context ports | Application | Use cases/adapters |
| `src/marketing_ai/application/recommendations/context.py` | Owned P16 and numeric product context | Application | Analyze use case |
| `src/marketing_ai/application/recommendations/analyze_campaign.py` | Reserve, run, recheck and finalize use case | Application | POST route |
| `src/marketing_ai/application/recommendations/list_recommendations.py` | Bounded owned keyset read use case | Application | GET route |
| `src/marketing_ai/infrastructure/database/models/recommendations.py` | AI-run/advice ledger schema | Infrastructure | Migration/repository |
| `src/marketing_ai/infrastructure/database/repositories/recommendations.py` | Seller-scoped SQL, quota locking and finalization | Infrastructure | Use cases |
| `src/marketing_ai/infrastructure/integrations/diagnosis.py` | Numeric Catalog/Inventory adapter | Infrastructure | Context loader |
| `src/marketing_ai/api/schemas/recommendations.py` | Strict request/non-executable response schemas | Presentation | API routes |
| `src/marketing_ai/api/v1/recommendations.py` | Authorized API composition and routes | Presentation | API router |
| `migrations/versions/0009_create_recommendations.py` | Recommendation ledger migration | Migration | Alembic |
| `tests/support/analysis.py` | Synthetic context/provider/ledger | Test support | P17 tests |
| `tests/unit/ai/test_campaign_analysis.py` | Policy, graph, usage and failure behavior | Unit tests | Pytest |
| `tests/ai_evals/test_campaign_analysis_eval.py` | Defined semantic and adversarial cases | Evaluation | Pytest |
| `tests/api/test_recommendations.py` | Authenticated HTTP and replay behavior | API tests | Pytest |
| `tests/integration/recommendations/test_repository.py` | PostgreSQL migration/quota/concurrency behavior | Integration | Pytest |
| `tests/contract/internal/test_diagnosis_context.py` | Service scope and no-PII contract | Contract tests | Pytest |
| `docs/learning/P17-campaign-diagnosis-recommendations.md` | Phase teaching guide | Documentation | Developer |
| `docs/architecture/p17-validation.md` | Senior review evidence and decision | Documentation | Reviewer |

The domain/schema files own facts and deterministic advice limits, not I/O or ad mutation. Application files own orchestration through protocols, not SQL or provider transports. Infrastructure owns SQL and typed internal reads, not business classification. AI files own bounded prompt/graph behavior, not permissions or executable tools. API files parse/authorize/map, not financial decisions.

## 4. Files Modified

| File | Change | Why |
|---|---|---|
| `src/marketing_ai/api/v1/router.py` | Include recommendation routes | Register the API |
| `migrations/env.py` | Import recommendation model | Include metadata in schema checks |
| `src/marketing_ai/core/logging.py` | Admit controlled analysis lifecycle events | Log outcomes without provider content or seller IDs |
| `tests/unit/test_database.py` | Expect table and migration head | Keep schema inventory assertions current |
| `tests/unit/test_imports.py` | Expect analysis/list routes | Keep OpenAPI inventory assertions current |
| `tests/integration/database/test_migrations.py` | Expect the new table | Verify real upgrade state |
| `tests/integration/test_container.py` | Expect packaged analysis/list paths | Verify image route inventory |
| `README.md` | Describe API/provider requirements and safety | Keep setup documentation accurate |
| `docs/learning/README.md` | Add the P17 chapter/current phase | Make the learning set navigable |
| `docs/learning/PROJECT_GUIDE.md` | Describe current diagnosis capability | Separate implemented and future phases |
| `docs/learning/PROMPT_ROADMAP.md` | Move P17 from planned to implemented | Keep the roadmap truthful |

Pre-existing P00–P16 work and working-tree changes were preserved. No package, service or ad-write integration was added.

## 5. Architecture Explanation

```text
POST /api/v1/campaigns/{id}/analyze       GET .../{id}/recommendations
    │ ads.read + ads.manage                        │ ads.read
    ▼                                               ▼
AnalyzeCampaign                              ListRecommendations
    │                                               │
    ├── CampaignMetricsContext                       └── repository
    │      ├── owned P16 analytics                         │
    │      └── numeric Catalog/Inventory                   ▼
    ├── PostgreSQL reservation/commit               PostgreSQL ledger
    └── CampaignAnalysisGraph                              ▲
           ├── deterministic sufficiency/classifier        │
           ├── StructuredLlmProvider (empty tool registry)  │
           └── strict schema + grounding check ─────────────┘
```

Application protocols let the use case depend on capabilities rather than SQL or HTTP classes. Infrastructure implements those ports. The graph receives already-authorized evidence, not permission to find arbitrary resources. The route supplies trusted seller/actor identity and maps a safe response. PostgreSQL is authoritative; Redis is not used. No model node can call Meta or another write tool.

## 6. Request / Data Flow

1. Middleware adds request/correlation IDs. Identity validation supplies trusted actor and seller context.
2. Router requires `ads.read`; analysis additionally requires `ads.manage`. A strict body allows only `date_start` and exclusive `date_end`; a required idempotency header keys the operation.
3. `AnalyzeCampaign` validates the configured analytics window and resolves current seller-owned campaign facts; foreign/missing IDs map to 404.
4. `CampaignMetricsContext` reads P16 metrics and adds campaign age and fixed policy facts. If the data is complete and old enough, existing internal Catalog/Inventory clients may add numeric margin and stock. No titles, instructions, customer/order rows or credentials enter context.
5. A deterministic classifier short-circuits insufficient/young/unpublished evidence without a model call.
6. The repository checks seller/day run and cost limits under a PostgreSQL advisory transaction lock, records the unique idempotency reservation and the use case commits before any network wait.
7. LangGraph sends the bounded prompt, exact facts, allowlist, constraints and schema to the injected provider with an empty tool registry.
8. Strict parsing checks signal, exact evidence values, fixed summary/causes, permitted advice, approval flags, campaign state and budget/stock/margin/cooldown constraints.
9. The use case rechecks campaign fingerprint/binding. It persists result, evidence snapshot/digest, prompt/model versions and usage; cancellation/failure stores safe failure state and uncertain charges conservatively.
10. The API returns `executable: false`. Replays return the prior result. GET returns only completed or insufficient results through bounded UUID cursor pagination.

## 7. Theory You Need to Understand

### Deterministic policy plus model explanation

**Definition:** application/domain code determines the signal; a model explains it in constrained language. **Why:** models can reverse signals or invent numbers. **Here:** `classify()` selects the signal and evidence required. **Without it:** different responses could reach incompatible financial conclusions from the same facts.

### Grounding and allowlists

**Definition:** every claim maps to an approved fact, and only explicitly permitted fields/actions can be emitted. **Why:** valid JSON can still be false or dangerous. **Here:** context has fixed metric IDs/units, and output evidence must exactly match source evidence. **Without it:** fabricated values or targeting syntax might look schema-valid.

### Human approval and capability separation

**Definition:** a recommendation and authority to execute it are different capabilities. **Why:** advice quality is not authorization. **Here:** response is literal non-executable, sensitive types mark `requires_approval`, and no write tool/Meta mutation route exists. **Without it:** model output could directly spend or pause.

### Idempotency and atomic resource reservation

**Definition:** the same logical request creates one run; a limited budget is reserved durably before paid work. **Why:** client retries and concurrency are normal. **Here:** unique `(seller_id, idempotency_key)` plus a seller-wide PostgreSQL transaction lock protects count/cost totals. **Without it:** concurrent requests could overrun the AI budget or charge twice.

### Transaction boundaries around network calls

**Definition:** persist local intent, commit, then call the slow external service and persist its result. **Why:** waiting on the model while holding SQL locks/connection wastes capacity. **Here:** the daily reservation is committed before the provider call; finalization uses a separate locked update. **Without it:** analyses block one another and state becomes ambiguous.

### Uncertain provider cost

**Definition:** a timeout after sending a paid request does not prove the provider did no work. **Why:** the response can be lost after billing. **Here:** uncertainty consumes the full reserved remainder and never creates advice. **Without it:** repeated retries could exceed the configured seller/day cap.

### Evaluation versus live model-quality measurement

**Definition:** a deterministic evaluation drives the real graph/validator with controlled responses; live quality studies use actual provider behavior over representative data. **Why:** a JSON schema check alone misses unsafe semantics. **Here:** eval cases cover known signals, evidence and attacks. **Without it:** “parseable” could be mistaken for “grounded.” Synthetic evals do not claim general hosted-model quality.

## 8. Practical Implementation Explanation

`DiagnosisContext` carries a fixed tuple of exact P16 metrics, campaign facts, dates, source provenance and completeness. It cannot carry names, customer identity, seller instructions or arbitrary provider responses. `canonical_evidence()` keeps ratios as exact rational numerator/denominator data.

`classify()` requires a published, sufficiently old campaign and complete confident inputs. It evaluates configured stock, returns, cancellations and margin before contribution. It recognizes a mixed result when provider ROAS exceeds delivered breakeven while contribution is negative. Otherwise it yields a positive or loss signal. Missing values result in `INSUFFICIENT_DATA`.

`safe_prompt()` contains fixed instructions, machine signal/summary/cause, exact evidence, caveats, allowed advice types, configured budget limits and the schema. It never includes the seller identity or free text. `analyze_performance()` enforces remaining input/output token budgets, a timeout, provider usage types and a bounded output-size envelope. The tool registry is empty.

`validate_grounding()` rejects extra fields, changed evidence values/status, unsupported signal/summary/cause, unapproved recommendation types, unsupported action claims and invalid approval flags. Budget proposals require known provider/seller totals and last-change time. Increases additionally need the permitted step size, stock and margin; both directions obey minimum/maximum individual budget, seller ceiling, active campaign and cooldown.

The application fingerprints campaign/execution identity and checks it again after slow provider work. The persisted evidence snapshot and digest describe the exact values considered. A timeout or cancellation does not return partial advice; unknown charges are recorded conservatively.

## 9. Important Classes, Functions, Interfaces, and Schemas

| Name | Type | File | Responsibility |
|---|---|---|---|
| `DiagnosisPolicy` | Domain value | `domain/advertising/diagnosis.py` | Configured decision limits |
| `DiagnosisContext` | Domain value | Same | Strict evidence and source provenance |
| `classify` | Domain function | Same | Deterministic diagnosis signal |
| `budget_suggestion_allowed` | Domain function | Same | Budget feasibility/approval precheck |
| `CampaignDiagnosis` | Strict Pydantic model | `ai/analysis_schemas.py` | Structured result schema |
| `validate_grounding` | Validator | Same | Exact evidence and policy enforcement |
| `CampaignAnalysisGraph` | LangGraph graph | `ai/graphs/campaign_analysis.py` | Bounded node/validation/retry flow |
| `StructuredLlmProvider` | Protocol | `infrastructure/llm/provider.py` | No-tool model capability |
| `AnalysisRun`/`AnalysisLimits` | Application values | `application/recommendations/contracts.py` | Ledger data and configured bounds |
| `CampaignMetricsContext` | Application service | `application/recommendations/context.py` | Load owned analytics and numeric product facts |
| `AnalyzeCampaign` | Use case | `application/recommendations/analyze_campaign.py` | Reserve, run, recheck and persist |
| `ListRecommendations` | Use case | `application/recommendations/list_recommendations.py` | Bounded owner read |
| `CampaignRecommendationModel` | SQLAlchemy model | `database/models/recommendations.py` | Durable AI run/result |
| `CampaignRecommendationRepository` | Repository | `database/repositories/recommendations.py` | Scoped storage, daily quota and replay |
| `DiagnosisProductReader` | Integration adapter | `integrations/diagnosis.py` | Numeric stock/margin only |
| `AnalysisRunOut` | API schema | `api/schemas/recommendations.py` | Non-executable response |

## 10. Database Changes

Revision `0009_recommendations` follows P16's `0008_analytics_snapshots`. It creates `campaign_recommendations`: UUID run primary key; seller/campaign/actor and idempotency key; request/evidence digests and evidence JSON snapshot; status and timestamps; reserved/actual centime cost; uncertainty flag; input/output tokens; prompt/model versions; optional diagnosis JSON and controlled failure code.

The composite `(seller_id, campaign_id)` foreign key anchors the record to the seller's campaign. A unique seller/idempotency key prevents duplicate logical runs. Checks constrain status, nonnegative usage and valid result states. Seller/campaign/run and seller/request-time indexes support listing and daily quota checks.

```text
campaign_drafts (seller_id, draft_id)
     └──< campaign_recommendations (seller_id, campaign_id, run_id)
```

The repository flushes but never commits. The use case explicitly commits reservation and final result. Seller-level advisory locking covers concurrent daily reservations; a row lock guards finalization. No database transaction spans provider I/O.

## 11. API Changes

Both routes require verified identity and `ads.read`; POST also requires `ads.manage`. Seller identity is never a query/body override.

| Method and path | Request and use case | Result |
|---|---|---|
| `POST /api/v1/campaigns/{campaign_id}/analyze` | Strict dates/exclusive end, required `Idempotency-Key`; `AnalyzeCampaign` | 201 new finished run, 200 replay, 202 in progress; canonical 401/403/404/409/422/429/502/503/504 failures |
| `GET /api/v1/campaigns/{campaign_id}/recommendations` | Optional UUID cursor/page size; `ListRecommendations` | 200 owned completed/insufficient records; canonical 401/403/404/422/503 errors |

Output includes prompt/model versions, evidence digest/snapshot and diagnosis. It contains `executable: false`. The list uses UUID keyset pagination and hides foreign campaign/cursor references. There is no P17 Meta action endpoint.

## 12. Security Considerations

The verified principal supplies the actor, and verified seller context scopes SQL lookup/reservation/finalization/list. POST requires both read and manage permissions; GET only requires read. Composite database identity prevents foreign-seller attachment.

The model receives numeric metrics, fixed policy values and machine evidence only. Catalog/Inventory adapters select numeric margin/stock, verify seller/product IDs and discard product names. Raw orders, customer PII, seller instructions, secrets and credentials never enter context. Strict schemas reject extra properties; evidence values must match exactly; no tools are registered.

Policy validation rejects impossible status/budget changes and marks sensitive suggestions for approval. The route only persists/reports advice. Structured logs omit prompt/provider content, seller and actor IDs, and raw exceptions; metrics use bounded success/failure outcomes.

## 13. Error Handling

| Failure | Behavior | Reason |
|---|---|---|
| Malformed identifier/date/body/key | Canonical 422 | Bounded, unambiguous request |
| Missing identity / permission | 401 / 403 | Authentication and least privilege |
| Missing/foreign campaign | 404 | Avoid tenant disclosure |
| Key conflict / expired replay | 409 | Do not change the meaning of an idempotent request |
| Daily run/cost ceiling | 429 or safe budget error | Reject before another paid call |
| Young/incomplete/low-confidence evidence | Persist `INSUFFICIENT_DATA` without model call | Honest uncertainty |
| Provider timeout/outage/rate limit/malformed response | Safe canonical 504/503/429/502; no advice | External response is not authority |
| Unsupported/invented output | Reject and persist failure, no diagnosis | Valid JSON can still be unsafe |
| Campaign changed during model call | 409; no stale advice | Recheck identity/state after slow work |
| Cancellation/unknown provider cost | Persist conservative usage/failure where DB remains available | Do not claim success or permit uncontrolled replay |
| PostgreSQL failure | Canonical 503 | Hide driver detail |

## 14. Testing Strategy

**Unit tests:** signal and budget rules, exact evidence, output attacks, timeout/retry/token bounds, usage validation, cancellation, changed campaign and key replay/conflicts.

**AI evaluations:** controlled graph/provider cases cover good/bad campaigns, stock risk, high returns, contradictory provider/delivered results, insufficient/young input and prompt injection, including fake benchmarks, fabricated evidence, tools, targeting and missing approval.

**API tests:** 401 without identity, 403 for viewer analysis, authorized manager POST, viewer GET, foreign seller 404, idempotent replay, 202 in-flight duplicate, bounded cursor/limit, invalid inputs, timeout envelope and explicit non-executable output.

**PostgreSQL integration:** full Alembic chain, composite tenant constraint, result/evidence/model persistence, exact replay, same-key and different-key concurrent reservations, daily usage accounting and unknown-cost failure state.

**Contract/security tests:** actual existing Catalog/Inventory clients over controlled HTTP validate seller/product scope and prove malicious product text/credential canaries do not enter the LLM prompt. P17 adds no Meta write path. Budget/stock mutations and admin APIs are not applicable because none is introduced. Expired Meta credential checks remain covered by the existing P08/P15 regressions.

## 15. Commands Used

From the project root, use the locked project environment:

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest -q
uv run --locked pytest -q tests/unit/ai/test_campaign_analysis.py tests/ai_evals/test_campaign_analysis_eval.py tests/api/test_recommendations.py
uv run --locked pytest -q -m database tests/integration/recommendations/test_repository.py
uv run --locked pytest -q -m container
```

The full default suite includes unit, API, AI evaluation and security tests. Infrastructure-marker tests are run separately. PostgreSQL tests use disposable databases; container tests are isolated and do not reset the local development volume.

## 16. How to Test It Manually

Use the existing local Docker configuration and local identity instructions in [the manual walkthrough](MANUAL_WALKTHROUGH.md). Preserve existing volumes. A development `TOKEN` must represent a manager for POST. Set `BASE_URL` and `campaign_id` to a campaign UUID owned by that token's seller.

```bash
cd ~/Documents/marketing_ai
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app up -d --build --wait postgres redis app
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app exec app alembic upgrade head
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app exec app alembic current
export BASE_URL=http://127.0.0.1:8000
export campaign_id='YOUR_OWNED_CAMPAIGN_UUID'
read -r date_start date_end < <(uv run --locked python - <<'PY'
from datetime import UTC, datetime, timedelta
end = datetime.now(UTC).date()
print(end - timedelta(days=3), end)
PY
)
export diagnosis_key="$(uv run --locked python -c 'from uuid import uuid4; print(uuid4())')"
curl -i -X POST "$BASE_URL/api/v1/campaigns/$campaign_id/analyze" \
  -H "Authorization: Bearer $TOKEN" -H "Idempotency-Key: $diagnosis_key" \
  -H 'Content-Type: application/json' \
  -d "{\"date_start\":\"$date_start\",\"date_end\":\"$date_end\"}"
curl -i -H "Authorization: Bearer $TOKEN" \
  "$BASE_URL/api/v1/campaigns/$campaign_id/recommendations?limit=20"
```

Expect migration head `0009_recommendations`. A sufficiently complete run needs a trusted `app.state.llm_provider` and verified internal service configuration. The repository defines the provider port but ships no live provider implementation; without one, diagnosis fails safely with a dependency-unavailable response. Young or incomplete evidence returns insufficient data without a provider call.

Check status (`201` new, `200` replay, `202` in progress), `executable: false`, evidence/caveats, approval flags, prompt/model versions and `next_cursor`. Repeat with the same key; no second model call or ledger row should appear. A viewer can GET but receives 403 on POST; a foreign seller receives 404. Inspect `campaign_recommendations` with an administrator session for the saved evidence digest/snapshot and usage. A health check or empty ledger is not a successful real diagnosis.

## 17. Design Decisions

**Classify in deterministic code.** It makes signal and required evidence reproducible; a model-led classifier could reverse financial meaning.

**Give the model no tools.** All authorized evidence is loaded first. Arbitrary reads and mutations add capabilities the explanation does not need.

**Match exact evidence fields.** Checking only that an ID exists would allow the model to change the value; exact equality rejects that.

**Persist a ledger in PostgreSQL.** Durable snapshots and usage support replay/review. Redis/cache could lose authority on restart.

**Commit allowance before model I/O.** This shares a durable budget across concurrent calls while releasing SQL locks during network waits.

**Reserve unknown timeout cost conservatively.** The provider may have completed after the response was lost. Charging zero would make retry spending unsafe.

**Return insufficient data without AI.** Missing attribution or low confidence cannot be repaired with fluent language. A model call would add cost without adding evidence.

## 18. What I Should Learn From This Phase

- [ ] Trace seller and actor identity from HTTP into the ledger.
- [ ] Explain why deterministic classification precedes the model.
- [ ] Name exactly which facts may enter `DiagnosisContext`.
- [ ] Explain why schema validity is weaker than evidence grounding.
- [ ] Distinguish approval metadata from permission to execute.
- [ ] Trace reservation commit, provider call and finalization commit.
- [ ] Explain concurrent seller/day quota locking and idempotency.
- [ ] Describe conservative cost accounting after timeout.
- [ ] Explain model/prompt/evidence provenance.
- [ ] Distinguish synthetic evaluation from live model-quality evidence.

## 19. Interview Questions From This Phase

**Q1: Why doesn't the model decide whether the campaign is losing money?**

**Answer:** The deterministic classifier uses P16 facts and configured policy. The model can explain the signal but the validator rejects a conflicting one.

**Q2: How does validation prevent a changed metric value?**

**Answer:** It compares evidence ID, value, unit, status, reason and exact rational components to the machine-provided source.

**Q3: Why isn't strict JSON validation enough?**

**Answer:** It checks structure and types, not truth or policy. A grounded policy pass is also required.

**Q4: Why does the graph have no tools?**

**Answer:** Required context is preloaded. The model does not need arbitrary retrieval or mutation capability.

**Q5: What does `executable: false` guarantee?**

**Answer:** The API is advisory and contains no campaign-write path. A separate authorized human-approved workflow must perform a sensitive action.

**Q6: How do concurrent requests share a daily allowance?**

**Answer:** A seller-keyed PostgreSQL transaction lock protects count/cost checks and reservation; a unique key protects replay.

**Q7: Why commit before calling the provider?**

**Answer:** The allowance is visible to concurrent requests, and no database lock is held while waiting on the network.

**Q8: Why count a timeout as an uncertain charge?**

**Answer:** The provider may have billed before the reply was lost; reserving the remaining allowance avoids budget overrun on retry.

**Q9: Which errors can trigger an LLM retry?**

**Answer:** Only malformed structured output retries, under configured retry and graph-step limits. Policy rejection and dependency failures stop.

**Q10: What information reaches the model?**

**Answer:** Allowlisted aggregate metrics, exact policy values and fixed evidence identifiers. Customer/order data, instructions, credentials and product free text are excluded.

**Q11: What does the semantic evaluation prove?**

**Answer:** The tested graph/validator scenarios behave correctly with controlled provider output; it does not measure a live model's general quality.

**Q12: Why retain a digest and full evidence snapshot?**

**Answer:** The digest identifies the captured facts, and the snapshot allows later explanation of what was considered along with model and prompt version.

## 20. Common Mistakes

**Equating valid JSON with safe advice:** shape does not prove evidence. Always validate exact values and policy.

**Sending titles or seller instructions as context:** these may contain prompt injection or sensitive text and are not needed for numeric diagnosis.

**Registering provider tools:** this crosses the explicit read/permission boundary and is unnecessary for the preloaded context.

**Holding a transaction open during the model call:** this wastes pool connections and serializes unrelated requests. Commit the reservation first.

**Retrying every provider/policy error:** failures have different cost and security semantics. Only bounded malformed-output retry is intended.

**Treating `requires_approval` as approval:** it states what a later workflow must require; it is not itself an approval record.

**Regenerating on idempotent replay:** replay returns the original durable evidence/result; quietly using today's prompt would change what the same key means.

## 21. Debugging Guide

| Problem | Possible cause | Diagnosis | Fix |
|---|---|---|---|
| POST 403 | Identity lacks `ads.manage` | Inspect local verified role/permission | Use an authorized manager |
| Insufficient data | Young campaign, missing date coverage/attribution, low rate sample | Review saved evidence status/reasons | Obtain authoritative facts; never invent zeros |
| Dependency unavailable | Provider missing or configured read service down | Inspect safe status/configuration, not raw logs | Configure the trusted adapter/provider |
| Policy rejection | Changed evidence value, unsupported type, approval or budget violation | Reproduce with a local synthetic fixture | Fix prompt/output mapping; preserve validator |
| Budget/rate limit | Daily usage/reservations reached configured ceiling | Inspect controlled ledger totals | Wait for reset or reconcile uncertain usage |
| Key conflict | Range/prompt digest changed or old key expired | Compare request to original run | Replay the original request or create a new intentional key |
| Run stuck at RUNNING | Process was hard-killed beyond handled cancellation | Inspect operator-only run ledger/process history | Treat as uncertain usage; this phase adds no stale-run recovery worker |
| Empty GET | No finished/insufficient runs; active/failed rows are hidden | Inspect administrator-only status | Resolve failure or complete a valid run |

## 22. Connection to Previous Phases

P00 supplies binding limits and profitability definitions. P02 supplies safe errors/logs/request IDs. P03 supplies PostgreSQL transactions and Alembic. P04 supplies actor, permission and seller scope. P05 supplies exact money and policy discipline. P06 supplies internal Catalog/Inventory read patterns. P10 supplies the structured provider port and bounded graph conventions. P12–P14 supply campaign ownership and management capabilities. P15 supplies observations. P16 supplies exact delivered-profitability evidence and confidence/provenance.

P17 consumes these read boundaries without changing proposal approvals, publication or campaign controls.

## 23. Preparation for the Next Phase

P18 may present owned diagnoses through conversations and a bounded stream. It must preserve seller ownership, minimal numeric context and the advisory boundary. Conversation text cannot authorize changes, and reconnects must not duplicate paid analysis.

P17 adds no threads, SSE, notifications or automatic mutation. Recovery of a row left `RUNNING` by an abrupt process kill remains future operational work; operators must treat it as uncertain rather than blindly repeat a paid call.

## 24. Final Phase Summary

P17 adds deterministic evidence-based diagnosis, strict bounded AI explanations, seller-scoped durable run accounting and two authorized APIs. The model has no tools and cannot change the deterministic signal or execute recommendations. Local evaluations and PostgreSQL/API tests support the implementation, while a real model/provider integration and its broader quality review remain separate deployment evidence.
