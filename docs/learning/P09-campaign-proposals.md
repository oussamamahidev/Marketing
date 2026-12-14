# P09 — Campaign drafts, REST APIs, and creation idempotency

[Learning index](README.md) · [Project guide](PROJECT_GUIDE.md) · [Previous: P08](P08-meta-read-gateway.md) · [Next: P10](P10-ai-campaign-proposals.md)

## 1. What We Built

A campaign proposal is a local record of intent: advertise this product, using this creative/account, with this goal and daily budget. Creating it does not create an advertisement on Meta. P09 implements this durable draft before AI generation and approval are added.

```text
Owned product + creative + active account link
    -> validated creation command
    -> PostgreSQL DRAFT
    -> later AI/approval/publication workflows
```

Before P09, the service could read facts and provider accounts. After P09, the seller can create, retrieve and page through manual proposals. The current shared draft model additionally contains P10 AI metadata and later lifecycle changes; those are identified in their chapters.

## 2. Objectives of This Phase

| Category | Requirement | Implementation and reason |
| --- | --- | --- |
| Functional | Persist manual intent | `CreateDraft`, `GetDraft`, `ListDrafts` provide a usable non-AI surface |
| Architecture | Separate HTTP, rules and persistence | Transport schemas, application commands, repository protocol and SQLAlchemy adapter |
| Security | Validate every selected reference | Product/creative/account must resolve in the verified seller boundary |
| Reliability | Converge repeated creation requests | Optional seller-scoped idempotency key plus canonical request digest and DB uniqueness |
| Testing | Prove limits and races | Pure use-case tests, API tests and real two-session PostgreSQL checks |

## 3. Files Created

| File | Purpose | Layer | Used By |
| --- | --- | --- | --- |
| `src/marketing_ai/infrastructure/database/models/campaigns.py` | Draft table | Infrastructure | Repository/Alembic |
| `src/marketing_ai/infrastructure/database/repositories/campaign_drafts.py` | Scoped CRUD/paging/idempotent insertion | Infrastructure | Proposal services |
| `src/marketing_ai/application/proposals/create_draft.py` | Command/limits/digest/create semantics | Application | Create endpoint |
| `src/marketing_ai/application/proposals/reference_validation.py` | Owned reference validation | Application | Manual/AI/approval flows |
| `src/marketing_ai/application/proposals/get_draft.py` | Scoped retrieval | Application | Detail endpoint |
| `src/marketing_ai/application/proposals/list_drafts.py` | Configured page validation | Application | List endpoint |
| `src/marketing_ai/api/v1/campaign_proposals.py` | Thin proposal routes/composition | Presentation | API router |
| `src/marketing_ai/api/schemas/campaign_proposals.py` | HTTP request/output fields | Presentation | Routes |
| `migrations/versions/0003_create_campaign_drafts.py` | Initial draft schema | Migration | Alembic |
| `tests/unit/proposals/test_create_draft.py` | Use-case behavior | Tests | Default suite |
| `tests/integration/proposals/test_campaign_draft_repository.py` | Real repository invariants | Tests | Database selection |
| `tests/api/test_campaign_proposals.py` | Authenticated HTTP behavior | Tests | Default suite |

### `create_draft.py`

**Purpose:** enforce creation semantics independently of HTTP. **Responsibility:** validate command/limits, compute digest, recognize replay, validate references, request insertion. **Must NOT do:** publish, generate copy or commit a session. **Main components:** `CreateDraft`, `CreateDraftCommand`, `DraftProposalLimits`, `CreateDraftResult`. **Dependencies:** canonical errors and repository/reference ports. **Used by:** proposal creation route.

### `reference_validation.py`

**Purpose:** prove selected inputs belong to one seller. **Responsibility:** gather product/creative/account reads and compare returned identifiers/currency. **Must NOT do:** assume an ID implies ownership or generate missing facts. **Main component:** `DraftReferences`. **Dependencies:** narrow Catalog, Content Hub and account-reader ports. **Used by:** manual creation, AI generation and approval policy.

### `campaign_drafts.py`

**Purpose:** implement PostgreSQL draft storage. **Responsibility:** scoped retrieval, deterministic paging, unique-key insertion and later versioned lifecycle updates. **Must NOT do:** commit or validate external product ownership. **Main component:** `CampaignDraftRepository`. **Dependencies:** AsyncSession/model/record types. **Used by:** application services.

## 4. Files Modified

| File | What Changed | Why |
| --- | --- | --- |
| `src/marketing_ai/api/v1/router.py` | Includes proposal endpoints | Make the new surface reachable |
| `src/marketing_ai/domain/advertising/repositories.py` | Proposal command/result/repository contracts | Keep persistence technology outside creation semantics |
| `migrations/env.py` | Registers campaign model | Include drafts in migration metadata |

Later P10 adds AI columns, P11/P12 use versioned status updates, and P15 adds composite seller/draft identity. Distinguish those current additions from the initial P09 schema.

## 5. Architecture Explanation

```text
POST proposal
    -> Pydantic body + ads.manage + SellerContext
    -> CreateDraft
         -> DraftReferences -> Catalog / Content Hub / owned account link
         -> CampaignProposalRepository protocol
                 ^ implemented by CampaignDraftRepository
                 -> PostgreSQL savepoint + insert
    -> route commits -> safe response schema
```

The body validates transport shape; the application validates configured limits and semantic ownership. The database validates relational constraints and uniqueness. These three layers protect different failure modes and are all needed.

## 6. Request / Data Flow

1. The route parses product/creative UUIDs, account/goal text, integer budget centimes and instructions.
2. Identity must grant `ads.manage`. The caller cannot select seller scope through the body.
3. Typed settings supply budget bounds converted to centimes and the instruction-length limit.
4. The use case rejects malformed direct input and computes a SHA-256 digest of canonical request fields.
5. If a supplied key already exists for this seller, same digest returns the existing row; a different digest conflicts.
6. For a new intent, `DraftReferences` concurrently reads product, creative and active account link.
7. Returned resource IDs and seller IDs must match; account currency must match the platform.
8. The repository inserts a new UUID draft with status `DRAFT`, initial version and timestamps.
9. A unique-key race resolves to the winning scoped row; the application compares its digest.
10. The route commits. New creation returns 201; replay returns 200.

Replay intentionally returns the stored logical result without repeating reference reads. It does not mean the product is currently eligible to publish; later approval/publication reload current facts.

## 7. Theory You Need to Understand

### Entity versus command

**Definition:** a command requests an operation; an entity is persistent identity/state. **Why:** incoming data is not already accepted business state. **Here:** `CreateDraftCommand` becomes a draft record only after validation. **Without it:** HTTP dictionaries can be mistaken for trusted persisted entities.

### Idempotency

**Definition:** repeating one logical request yields the same logical result. **Why:** clients retry when responses are lost. **Here:** `(seller_id, idempotency_key)` identifies one creation, and the digest distinguishes matching intent from key misuse. **Without it:** a double click or lost response can create duplicate drafts.

### Savepoints and race-safe uniqueness

**Definition:** a savepoint isolates part of a transaction so a local failure can roll back without invalidating all surrounding work. **Why:** two sessions can both observe no existing row before insertion. **Here:** PostgreSQL uniqueness chooses the winner; `begin_nested()` contains the losing insert error so the repository can read the winner. **Without it:** a check-then-insert race either duplicates data or leaves the session unusable.

### Cursor pagination

**Definition:** the next page starts after an ordered record rather than after an offset. **Why:** large offsets are inefficient and unstable with changing rows. **Here:** `(created_at, draft_id)` is the total ordering. **Without the UUID tie-breaker:** equal timestamps can skip or repeat rows. Stable ordering is not a transactionally frozen snapshot across multiple HTTP requests.

## 8. Practical Implementation Explanation

Budget is sent as integer centimes. Do not put a decimal MAD amount in `budget_centimes`; the name explicitly denotes minor units. Limits come from `Settings.money_centimes`, not duplicated literals in the use case.

The digest includes product, creative, account, goal, budget and instructions. It excludes the idempotency key, timestamps and newly generated draft ID because those identify delivery/storage rather than requested content. Sorting keys and compact JSON remove irrelevant dictionary-order differences.

```python
# Core race boundary in the repository:
async with session.begin_nested():
    session.add(draft)
    await session.flush()
```

On a unique insert failure, the repository queries the same seller/key. An unrelated integrity failure with no matching row is re-raised rather than mislabeled as replay.

The page predicate is logically:

```text
created_at > cursor.created_at
OR (created_at == cursor.created_at AND draft_id > cursor.draft_id)
```

A cursor belonging to another seller or no row gives an empty page. The response is a JSON array; P09 does not return an `items/next_cursor` envelope. To advance, take the final row's `draft_id` and use `after`.

The initial manual goal is nonblank text, not the stricter AI objective enum. Creating a manual draft does not certify it has every field required for approval. In the current approval path, structured AI proposal data is required; there is no public PATCH/edit endpoint or manual-to-AI enrichment endpoint in this repository.

## 9. Important Classes, Functions, Interfaces, and Schemas

| Name | Type | File | Responsibility |
| --- | --- | --- | --- |
| `CreateDraftCommand` | Dataclass | `application/proposals/create_draft.py` | Requested manual intent |
| `DraftProposalLimits` | Value/config object | Same | Centralized creation bounds |
| `CreateDraft` | Use case | Same | Idempotent validated creation |
| `DraftReferences` | Service | `application/proposals/reference_validation.py` | Owned selected inputs |
| `ListDrafts`, `ProposalPagination` | Use case/config | `application/proposals/list_drafts.py` | Page bounds |
| `CampaignDraftModel` | SQLAlchemy model | `infrastructure/database/models/campaigns.py` | Durable row |
| `CreateCampaignProposalBody`, `CampaignProposalOut` | Pydantic schemas | `api/schemas/campaign_proposals.py` | Public fields |

## 10. Database Changes

`campaign_drafts` stores UUID draft/seller/product/creative IDs, external account ID, goal, integer budget, bounded instructions, status/version, request digest, nullable idempotency key and timezone-aware timestamps.

The initial constraints require positive budget and version, plus unique seller/idempotency-key pairing. Multiple null keys remain allowed, so omitting the key intentionally permits separate creations. The table does not copy entire Catalog or Content Hub records. Those are external platform resources, so their UUIDs are references rather than local foreign keys.

Later lifecycle updates use an expected-version predicate and increment the version. Repositories flush; routes own commits. A validation/reference failure before insertion stores no draft.

## 11. API Changes

| Endpoint | Permission | Success | Application service |
| --- | --- | --- | --- |
| `POST /api/v1/campaign-proposals` | `ads.manage` | 201 new / 200 replay | `CreateDraft` |
| `GET /api/v1/campaign-proposals/{draft_id}` | `ads.read` | 200 safe draft | `GetDraft` |
| `GET /api/v1/campaign-proposals?after=...&limit=...` | `ads.read` | 200 array | `ListDrafts` |

Creation body: `product_id`, `creative_id`, `ad_account_id`, `goal`, `budget_centimes`, optional `instructions`. `Idempotency-Key` is an optional header. Output includes accepted intent, status, version and timestamps, omitting seller ID, digest/key and credential fields.

Errors: 401 unauthenticated, 403 permission denial, 404 missing/foreign reference or draft, 409 conflicting key/payload, 422 shape or application validation, and controlled dependency errors. Product/creative adapter composition can return 503 when configuration is absent.

## 12. Security Considerations

Every repository lookup is seller-scoped. Every returned external resource is checked again so a broken/replacement adapter cannot substitute foreign data. Instructions are bounded untrusted text, not commands or tool names. Money remains exact integer storage. A UUID or external account string never grants permission by itself.

Manual persistence contains only the identifiers and content needed for intent; no OAuth token, raw product payload or media bytes. Do not query by ID and filter by seller afterward: that fetches foreign data before the boundary check.

## 13. Error Handling

| Failure | Expected Behavior | Why |
| --- | --- | --- |
| Invalid budget/text/IDs | `VALIDATION_FAILED` before reference calls | Avoid needless external work |
| Foreign/missing selected input | `RESOURCE_NOT_FOUND` before insertion | Preserve ownership |
| Wrong account currency | `VALIDATION_FAILED` | No implicit FX conversion |
| Matching key and digest | Existing draft, 200 | Safe client replay |
| Matching key, changed digest | `STATE_CONFLICT`, 409 | A key cannot authorize a different intent |
| Losing concurrent insert | Read winner after savepoint rollback | Race-safe convergence |
| Missing adapter configuration | `DEPENDENCY_UNAVAILABLE`, 503 | Do not accept unvalidated references |

## 14. Testing Strategy

Unit tests validate below/at/above configured budget boundaries, instruction length, invalid direct inputs, dependency propagation, replay and key conflict. API tests verify 401/403, seller propagation, response status, scoped detail and page limits. Real PostgreSQL tests prove unique constraints, seller reuse of the same key, deterministic cursor ordering and concurrent insert convergence.

The important proof is not merely that a mocked repository returns a row: actual PostgreSQL decides the unique-key race. Conversely, external Catalog/Content Hub tests use realistic transport fixtures rather than requiring real commerce data.

## 15. Commands Used

```bash
uv run --locked pytest -q tests/unit/proposals tests/api/test_campaign_proposals.py
uv run --locked pytest -q -m database tests/integration/proposals/test_campaign_draft_repository.py
uv run --locked ruff check .
uv run --locked mypy src tests
```

Use [the manual walkthrough](MANUAL_WALKTHROUGH.md) to start the service and migrate.

## 16. How to Test It Manually

Read and unauthenticated denial work on an empty local database:

```bash
curl -i -H "Authorization: Bearer $TOKEN" "$BASE/api/v1/campaign-proposals"
curl -i "$BASE/api/v1/campaign-proposals"
```

For successful creation, use real IDs from configured test Catalog/Content Hub and an owned active account link. The walkthrough shows generating the budget from centralized settings and a request file. Submit that same file/key twice: the first should be 201, the second 200 with identical draft ID. Change instructions and reuse the same key: expect 409.

Retrieve the returned draft ID and list using `after`. Try a UUID belonging to a different seller: expect scoped 404 on detail. Inspect safe database columns using the walkthrough's read-only SQL. A stock Compose environment lacking internal adapters can correctly deny creation with 503; inventing IDs does not make a successful end-to-end test.

## 17. Design Decisions

**Separate draft from execution:** draft is editable intent; execution is an external-operation record. Combining them would make it difficult to represent approval and uncertain provider results.

**Optional creation key:** allows callers to create distinct proposals deliberately while supporting retry-safe clients. Publication later requires a key because external effects have greater consequence.

**Digest comparison plus DB constraint:** the digest defines equality and PostgreSQL resolves races. A preliminary lookup alone is insufficient.

**Versioned row:** supports detection of stale lifecycle updates. The current version field does not imply an edit API exists; public editing remains absent.

## 18. What I Should Learn From This Phase

- [ ] Explain draft intent versus remote campaign existence.
- [ ] Trace transport, application and database validation separately.
- [ ] Explain key scope, digest equality and unique-insert races.
- [ ] Draw the savepoint/winner-read flow.
- [ ] Advance the array list using `after`, not P14's `cursor` envelope.
- [ ] Explain why a manual draft is not currently publishable without structured proposal data.

## 19. Interview Questions From This Phase

**Q: Why compute a digest as well as storing a key?** To distinguish a matching replay from conflicting content using the same key.

**Q: Can two sellers reuse a key?** Yes; uniqueness includes seller identity.

**Q: Why use a savepoint?** Recover from a losing unique insert and still read the winner in the enclosing transaction.

**Q: Who commits?** The route/application orchestration, not the repository.

**Q: Why order by timestamp and UUID?** UUID provides a deterministic tie-breaker for equal timestamps.

**Q: Does draft creation validate current publish stock?** It validates selected references and creation limits; subsequent workflows reload stock and eligibility facts.

## 20. Common Mistakes

Sending MAD units to a centime field misstates the budget. Comparing only idempotency keys accepts changed intent. Fetching a draft without its seller predicate leaks tenant data. Adding a commit inside a repository breaks larger transaction composition. Calling the proposal list's cursor parameter `cursor` instead of `after` confuses two different APIs.

## 21. Debugging Guide

**Problem:** create returns 503. **Cause:** Catalog/Content Hub/shared read config incomplete. **Diagnose:** inspect configured dependency names and safe error code. **Fix:** connect authorized test services and approved creative hosts.

**Problem:** replay returns 409. **Cause:** request content changed. **Diagnose:** compare normalized material fields, including whitespace in instructions. **Fix:** keep the same content for replay or use a new key for a new intent.

**Problem:** list after a cursor is empty. **Cause:** no later rows, nonexistent cursor or foreign cursor. **Diagnose:** inspect only this seller's prior page. **Fix:** use the last ID from that seller's actual response.

## 22. Connection to Previous Phases

P03 supplies transactions/migrations. P04 supplies verified seller/permissions. P06 supplies Catalog and Content Hub reads. P07 supplies account links. P05/P02 provide exact money and named limits. P09 turns those building blocks into durable intent.

## 23. Preparation for the Next Phase

P10 reuses the draft record/repository and adds validated structured strategy plus generation metadata. P11 binds an exact approval to the structured proposal. P12 gives that approved intent a separate durable execution.

## 24. Final Phase Summary

### In one sentence

P09 creates durable, seller-scoped manual draft intent with retry-safe creation.

### Before this phase

Product and account reads had no corresponding persisted campaign proposal.

### After this phase

Sellers can create/read/page drafts without contacting a Meta mutation operation.

### Most important engineering lesson

Idempotency requires both a definition of identical intent and a database-enforced race boundary.
