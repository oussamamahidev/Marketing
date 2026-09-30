# P09: Campaign proposal persistence and REST API

P09 stores a seller’s manually authored campaign proposal. It creates a draft only; it does not generate AI content, request approval, publish a Meta campaign, or make a financial mutation.

```text
verified identity + ADS_MANAGE
        -> POST /api/v1/campaign-proposals
        -> application validation and seller-scoped reference reads
        -> PostgreSQL proposal row

verified identity + ADS_READ
        -> GET one proposal or cursor list
        -> seller-scoped PostgreSQL query
```

`CreateDraft` receives three limits from typed `Settings`: the configured minimum and maximum daily budgets converted to centimes, and `MAX_SELLER_INSTRUCTION_CHARS`. It rejects a value below or above the budget range, oversized instructions, blank identifiers, or malformed direct use-case input before it calls an external reader or database repository. The HTTP schema handles UUID and primitive-shape parsing; the use case remains the authoritative business-limit check.

Before storing anything, `DraftReferences` asks the P06 Catalog and Content Hub read adapters for the selected product and creative and asks the tenant-scoped Meta repository for an active linked ad account. Every returned ID and seller ID is checked again. A foreign or missing input is a controlled 404; an account with a currency inconsistent with the configured platform currency is rejected. Adapter timeout, unavailable dependency, malformed response, rate-limit, and expired-credential behaviour is already tested at the P06/P08 boundary and propagates as a canonical error. A failed reference read writes no proposal.

The proposal table stores only normalized IDs, safe draft metadata, a SHA-256 digest of the canonical request contents, timestamps, version, and an optional idempotency key. It never stores product payloads, creative media, OAuth tokens, authorization headers, or Meta credentials. `(seller_id, idempotency_key)` is unique in PostgreSQL, so one seller cannot create two drafts with one key, while different sellers may safely reuse the same key.

A matching repeated key returns the same proposal and HTTP 200. A repeated key whose canonical payload differs returns `STATE_CONFLICT` (HTTP 409). The repository uses a savepoint around the unique insert; if another request wins the race, it reads the winner through the same seller scope and lets the application compare its digest. This makes concurrent same-payload calls converge on one logical draft. The route commits only after successful validation and persistence. Session cleanup rolls back failures.

List order is `(created_at, draft_id)` ascending. The cursor is looked up within the seller scope and the next page applies the same lexicographic order, which prevents duplicate or unstable cursor pages. Unknown and foreign cursors produce an empty page, revealing no cross-seller row. The configured `DEFAULT_PAGE_SIZE` and `MAX_PAGE_SIZE` are enforced by the application use case.

The API has three endpoints:

| Method | Path | Permission | Result |
|---|---|---|---|
| POST | `/api/v1/campaign-proposals` | `ads.manage` | Create a validated draft; `Idempotency-Key` is optional. |
| GET | `/api/v1/campaign-proposals/{draft_id}` | `ads.read` | Read only the caller’s draft. |
| GET | `/api/v1/campaign-proposals` | `ads.read` | Read the caller’s deterministic cursor page. |

When the Catalog/Content Hub adapter configuration is absent, proposal creation returns the canonical 503 `DEPENDENCY_UNAVAILABLE`; it does not accept an unvalidated draft. There is no P09 administrator route, so no administrator bypass or new admin capability applies.

Run the P09 checks with:

```bash
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest -q
uv run --locked pytest -q tests/api/test_campaign_proposals.py tests/unit/proposals
uv run --locked pytest -q -m database tests/integration/proposals/test_campaign_draft_repository.py
uv run --locked pytest -q tests/security tests/api
uv run --locked pytest -q -m container
```

The unit tests exercise boundary values from named settings, text limits, invalid input, dependency failure, idempotency equality/conflict, and page limits. API tests prove 401/403 permission handling, tenant context propagation, 404 IDOR protection, response status for duplicate requests, and fail-closed missing adapter configuration. The disposable PostgreSQL tests prove migrations, tenant predicates, unique-key behaviour, deterministic pagination, and a two-session concurrent idempotency race.
