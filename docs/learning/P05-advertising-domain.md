# P05 — Advertising Domain Model, Policies, and Campaign Lifecycle

Previous: [P04 identity](P04-identity-tenant-authorization.md). Next: [P06 commerce reads](P06-read-only-core-adapters.md). Start with [the project guide](PROJECT_GUIDE.md) for the full flow.

## 1. What We Built

P05 adds the framework-independent advertising bounded context. It models seller-owned marketing facts, immutable money and payload values, deterministic eligibility and budget rules, approval checks, and the campaign lifecycle. It does not add HTTP routes, database tables, Meta calls, AI calls, or repository implementations.

## 2. Objectives of This Phase

The phase makes the rules that protect spend explicit and testable before an application use case or external gateway exists. A later phase must call these policies before it persists or dispatches a financially sensitive action.

## 3. Files Created

| File | Responsibility |
|---|---|
| `domain/advertising/enums.py` | Stable lifecycle, policy, approval, and domain-error codes. |
| `domain/advertising/value_objects.py` | Immutable `Money`, `DailyBudget`, and `PayloadHash`. |
| `domain/advertising/entities.py` | Seller-scoped advertising facts and immutable aggregates. |
| `domain/advertising/policies.py` | Deterministic eligibility, budget, ownership, publication, CTA, and approval decisions. |
| `domain/advertising/services.py` | Explicit state transitions and approval-request construction. |
| `domain/advertising/repositories.py` | Seller-scoped persistence protocols only. |
| `docs/architecture/campaign-state-machine.md` | The lifecycle contract. |
| `tests/unit/domain/` | Pure, adversarial domain tests. |

## 4. Files Modified

P05 does not alter routes, migrations, configuration loading, database code, or identity behavior. This learning document and the README checkpoint document the completed phase.

## 5. Architecture Explanation

The domain depends only on Python standard-library types and other domain modules. It has no FastAPI, SQLAlchemy, Meta, MCP, Redis, database, or LLM import. Application code will compose typed settings into `AdvertisingPolicyConfig`, call domain policies, then use repository and gateway ports.

```mermaid
flowchart LR
    S[Typed application configuration] --> C[AdvertisingPolicyConfig]
    F[Validated commerce facts] --> P[Pure policy]
    C --> P
    P --> D[Allowed or stable reason codes]
    D --> U[Application decides the next operation]
```

A pure rule is reusable in HTTP, workers and recovery. If it imported a database client, a simple stock decision would also need transaction/network setup. Dependencies point toward the business model, while adapters implement its outside needs.

## 6. Request / Data Flow

```text
HTTP or worker
    -> application use case
    -> AdvertisingPolicyConfig + domain policy
    -> seller-scoped repository / Meta gateway
    -> durable execution and audit record
```

The domain stops at the decision. It does not fetch stock, call Meta, or write a database.

## 7. Theory You Need to Understand

A domain model expresses business facts and invariants without knowing where data is stored or how requests arrive. A value object represents a validated value. An entity represents a seller-owned fact with an identity. A policy evaluates deterministic rules and returns a stable, machine-readable decision.

### Invariants versus policy

An invariant makes a value meaningful: centimes must be an integer, a daily budget must be positive, and a hash must have the approved digest representation. A policy applies configurable business boundaries: a positive daily budget can still exceed the permitted campaign maximum. Keeping these separate makes error causes explainable.

### Exact monetary conversion

Binary floating-point cannot represent many decimal fractions exactly. Even Decimal multiplication can depend on ambient precision. `Money.from_decimal()` uses an exact integer ratio and rejects a remainder after conversion to centimes. It does not round unsupported fractions into apparently valid money. `Money` can represent a negative contribution; `DailyBudget` cannot contain a nonpositive amount.

### Insufficient data

A low cancellation rate based on too few orders is weak evidence. Policy uses the configured confidence sample; missing/low-confidence rates deny eligibility with a stable reason rather than pretending the rate is zero. This is fail-closed business behavior, not a model opinion.

### Finite state machine

A transition table defines legal `(current state, trigger)` pairs. It captures why a draft cannot jump to executing without the required sequence. Immutable entities plus explicit transitions make changes reviewable; arbitrary ORM status assignments can bypass that rule if application code fails to use it.

## 8. Practical Implementation Explanation

`CampaignDraft` starts in `DRAFT`, is immutable, and can change state only through `transition_campaign`. The service looks up a `(state, trigger)` pair in `CAMPAIGN_TRANSITIONS`; absent pairs raise `INVALID_STATE_TRANSITION`. This makes an ambiguous external result an explicit `RECONCILIATION_REQUIRED` state.

### Product eligibility sequence

`ProductEligibilityInput` contains stock units, gross margin, order sample and cancellation/return rates. `product_eligibility()` combines independently evaluated rules and de-duplicates reason codes. Stock uses the advertising minimum, margin uses its floor, and rates use their configured ceilings only with enough data.

Budget validation separately checks currency, the configured campaign minimum/maximum and seller aggregate reservation. A negative active-budget aggregate is invalid input, not additional headroom. CTA policy uses an injected explicit objective-to-CTA mapping; it does not let the model invent a supported combination.

`validate_stock_before_publish()` currently requires **positive** stock. It is distinct from `stock_eligibility()` and does not enforce the full advertising minimum. The learning guide identifies the intended production-threshold/resume gap; documentation does not change this implementation.

### Canonical payload and exact approval

`canonical_execution_payload()` recursively accepts supported primitives, UUIDs, sequences and string-key mappings; it produces sorted compact UTF-8 JSON. Floats and arbitrary objects are rejected. `execution_payload_hash()` hashes those bytes. Equivalent key order yields one digest; a material changed value yields another.

`validate_exact_payload_approval()` checks seller, campaign, approved status, aware current time/expiry and digest equality. It never fetches an approval or consumes it: repository/use-case code handles those effects. The hash protects material intent, while versions protect lifecycle/concurrent updates.

## 9. Important Classes, Functions, Interfaces, and Schemas

- `Money` stores integer centimes and accepts only finite `Decimal` inputs for conversion.
- `DailyBudget` requires positive `Money`.
- `PayloadHash` is a SHA-256 digest of canonical bytes.
- `AdvertisingPolicyConfig` receives same-named typed business constants.
- `product_eligibility()` combines stock, margin, cancellation, and return decisions.
- `validate_daily_budget()` enforces the per-campaign and seller-total ceiling.
- `validate_exact_payload_approval()` binds approval to seller, campaign, expiry, and one hash.
- Repository protocols make every lookup accept `seller_id`.

## 10. Database Changes

None. P05 defines repository protocols but deliberately does not create an advertising persistence model, migration, or transaction implementation. PostgreSQL remains the future authoritative implementation boundary.

## 11. API Changes

None. There are no new routes or request schemas. HTTP parsing, authentication, and canonical error mapping remain outside this domain package.

## 12. Security Considerations

Financial rules are deterministic code, not AI output. Seller ownership is checked by UUID equality. Approval requires an approved, unexpired record for the same seller, campaign, and exact payload digest. A payload change cannot reuse an old approval. The domain stores only an opaque Meta identity reference, never an OAuth token.

## 13. Error Handling

Domain failures use stable `DomainErrorCode` values, including invalid value objects, policy configuration, ownership violations, invalid approvals, and invalid state transitions. Application or presentation code later translates them to canonical API errors with request IDs.

## 14. Testing Strategy

The domain tests use no network, database, Redis, Meta gateway, FastAPI route, or LLM. They exercise allowed and forbidden lifecycle transitions, Decimal conversion, minimum/maximum/above-maximum budgets, seller ceilings, product reason codes, low-confidence samples, tenant mismatch, CTA denial, expiry, and exact-payload approval.

## 15. Commands Used

```bash
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest -q
uv run --locked pytest -q tests/security tests/api
uv run --locked pytest -q -m database
uv run --locked pytest -q -m container
```

## 16. How to Test It Manually

P05 has no HTTP endpoint of its own. You can exercise real value objects directly without running pytest or services:

```bash
uv run --locked python - <<'PY'
from decimal import Decimal
from marketing_ai.domain.advertising.value_objects import Money, DailyBudget
from marketing_ai.domain.advertising.policies import execution_payload_hash

money = Money.from_decimal(Decimal('12.34'), 'MAD')
print('centimes:', money.centimes, 'major units:', money.as_decimal())
print('positive value object:', DailyBudget(money))
first = execution_payload_hash({'creative': 'asset-a', 'amount': money.centimes})
same = execution_payload_hash({'amount': money.centimes, 'creative': 'asset-a'})
changed = execution_payload_hash({'amount': money.centimes + 1, 'creative': 'asset-a'})
print('same intent:', first == same, 'changed intent:', first != changed)
try:
    Money.from_decimal(Decimal('12.345'), 'MAD')
except Exception as error:
    print('fractional centime rejected:', type(error).__name__)
PY
```

The illustrative amount is a value-conversion example, not an approved campaign budget. Expect exact centimes, equal canonical hashes for reordered keys, a different changed hash, and rejection of a fraction of a centime.

For policy boundaries, compose `AdvertisingPolicyConfig` from the running app's settings, use stock just below/at the configured advertising minimum, and inspect `PolicyDecision.reason_codes`. Do not duplicate the limits as literals. Follow [the running walkthrough](MANUAL_WALKTHROUGH.md) to see these rules applied in a real proposal/publication flow once integrations are composed.

## 17. Design Decisions

The state table is immutable and separate from entities so it is easy to audit. Policy configuration uses field names matching centralized business constants but does not import `Settings`; composition remains an application concern. CTA combinations are supplied as an explicit mapping because no business-constant table yet defines product-wide combinations.

## 18. What I Should Learn From This Phase

Keep business decisions near the data they protect, make state transitions finite and explicit, preserve exact monetary values, and represent uncertainty honestly. A timeout after a write is not evidence of either success or failure; it requires reconciliation.

- [ ] Distinguish value invariants from configurable policy.
- [ ] Explain why Money can be negative but DailyBudget cannot.
- [ ] Derive policy examples from centralized configuration.
- [ ] Explain insufficient-data denial and reason-code combinations.
- [ ] Trace canonicalization, hash comparison and expiry checks.
- [ ] Identify the current difference between advertising and publish stock checks.

## 19. Interview Questions From This Phase

1. **Why integer centimes?** Exact persisted amounts avoid floating-point drift in equality, thresholds and payload hashes.
2. **Why reject fractions of a centime?** Silent rounding changes intent before approval/execution; invalid precision must be explicit.
3. **Why separate Money from DailyBudget?** Money models signed amounts; a budget adds the positive-value invariant and policies add business ceilings.
4. **Why use an explicit transition table?** It makes allowed and forbidden lifecycle changes reviewable instead of accepting arbitrary status assignment.
5. **What makes approval exact?** Matching seller, campaign, approved status, unexpired time and hash of the material execution payload.
6. **Why not accept a low cancellation rate from one order?** Its sample does not meet configured confidence; uncertainty must not be presented as reliable evidence.
7. **Why inject policy configuration?** Domain code stays independent of environment/settings libraries while using the approved boundaries.
8. **Why does a timeout need reconciliation?** The external system may already have acted; a failed response is not proof of no effect.

## 20. Common Mistakes

Do not compare money with binary floats, permit low-order samples to pass rate checks by default, accept changed payloads under an existing approval, combine proposal and execution status into one ambiguous field, or let an LLM decide stock, budget, or permission rules.

## 21. Debugging Guide

For a rejected policy, inspect `PolicyDecision.reason_codes`; do not infer a reason from display text. For a lifecycle failure, inspect the current `CampaignState` and requested `CampaignTrigger` against the documented table. For approval failure, separately check scope, approval status, expiry, and `PayloadHash` equality.

| Symptom | Inspect | Interpretation |
|---|---|---|
| Positive budget is rejected | Currency, bounds, seller reservations | Value validity differs from policy eligibility |
| Rates look acceptable but product is denied | Sample count and missing-data reason | Insufficient confidence is a separate failure |
| Approval hash differs | Material payload and supported canonical types | Changed intent cannot reuse approval |
| Transition raises domain error | Current state and trigger pair | Required lifecycle step is missing |
| Publish stock behavior differs from proposal | The two distinct stock functions | Current checks are not identical thresholds |

## 22. Connection to Previous Phases

P02 supplies the typed, centralized settings from which the policy configuration will be composed. P03 supplies the future PostgreSQL transaction and migration foundation. P04 supplies verified seller context and authorization; P05’s repository protocols preserve that seller scope for advertising resources.

## 23. Preparation for the Next Phase

A subsequent application/persistence phase must map `Settings` into `AdvertisingPolicyConfig`, implement the seller-scoped repository protocols with PostgreSQL, enforce optimistic/concurrent updates, persist canonical payloads and approval evidence, and revalidate policy immediately before any Meta mutation.

## 24. Final Phase Summary

### In one sentence

P05 establishes pure, deterministic advertising values, eligibility rules and lifecycle transitions.

### Before this phase

Financial and workflow rules had architecture definitions but no reusable domain implementation.

### After this phase

Application code can evaluate typed rules and change immutable domain state through explicit contracts.

### Most important engineering lesson

AI and transport may supply data; deterministic policy owns the decision protecting financial intent.

Historical validation found and fixed negative active-budget and malformed sample-count guards. See the phase tests for the actual boundary scenarios; historical counts are not a claim of new live campaign verification.
