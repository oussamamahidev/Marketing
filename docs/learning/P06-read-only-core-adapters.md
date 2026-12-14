# P06 — Read-Only Core-Service Adapters and Product Context

Previous: [P05 domain](P05-advertising-domain.md). Next: [P07 Meta lifecycle](P07-meta-connection-lifecycle.md). See [the project guide](PROJECT_GUIDE.md) for source ownership.

## 1. What We Built

P06 adds read-only adapters for Catalog, Inventory, Orders, and Content Hub. It maps each internal response to a narrow typed schema, sends seller and service identity on every request, and combines the four results into `ProductAdvertisingContext`.

## 2. Objectives of This Phase

The phase gives later campaign workflows trusted product, stock, order-risk, and creative facts. It does not add writes to Maroc Affiliate services, Meta integration, AI prompts, database tables, or public API routes.

## 3. Files Created

| Area | Responsibility |
|---|---|
| `infrastructure/integrations/common.py` | Bounded GET transport, error translation, metrics, and seller scope checks. |
| `catalog`, `inventory`, `orders`, `content_hub` | Narrow clients and response schemas. |
| `application/context/product_context.py` | Concurrent aggregation through application-owned reader protocols. |
| `tests/contract/internal/` | Mock-transport contract and adversarial tests. |

## 4. Files Modified

`core/config.py` gains optional typed integration settings. `.env.example` documents the base URLs, service identity, timeout, retry limit, and approved Content Hub storage hosts. A client cannot be constructed with incomplete configuration.

## 5. Architecture Explanation

Infrastructure owns HTTP and raw-payload mapping. The application service depends on structural reader protocols, not concrete infrastructure classes. Domain policy remains separate: P06 provides facts; P05 decides whether those facts allow advertising.

```mermaid
flowchart TD
    U[Owned product and creative IDs] --> A[ProductAdvertisingContextService]
    A --> C[Catalog reader]
    A --> I[Inventory reader]
    A --> O[Orders reader]
    A --> H[Content Hub reader]
    C --> V[Validated narrow facts]
    I --> V
    O --> V
    H --> V
    V --> S[Recheck seller and resource identities]
    S --> P[Complete context for deterministic policy]
```

Each upstream service remains authoritative for its facts. The application owns aggregation, not those services' lifecycle or mutation permissions. A replacement reader still passes through final identity validation; protocols are a dependency boundary, not a way to bypass ownership.

## 6. Request / Data Flow

```text
Application use case
    -> ProductAdvertisingContextService
    -> Catalog / Inventory / Orders / Content Hub reader protocols
    -> seller-scoped bounded GET requests
    -> typed schemas
    -> ProductAdvertisingContext
```

## 7. Theory You Need to Understand

An anti-corruption layer prevents external or internal service payloads from becoming application models directly. A narrow schema keeps only information the marketing service needs. A protocol lets application code depend on behavior instead of a concrete HTTP client.

### Anti-corruption layer in practice

An upstream response may contain dozens of fields or change naming over time. The adapter converts only approved fields into a narrow schema. The rest of the application need not understand upstream transport, authentication headers or error bodies. A malformed response is not accepted because the network call succeeded.

### Concurrency and completeness

The context service starts four independent reads through `asyncio.gather`. This reduces waiting compared with sequential reads. All four are required. One failure does not yield a partial valid context with invented stock or rates; it fails the use case. Parallel I/O still needs individual deadlines and preserved cancellation.

### Safe retries and hidden side effects

GET operations can be retried under a bounded transport contract because this adapter exposes no writes. That does not justify retrying future POST mutations after an unknown result. Redirects are disabled so a configured trusted origin cannot silently forward protected service identity to another origin.

### Media-origin validation and SSRF

Content Hub metadata accepts HTTPS media on configured approved storage hosts without embedded credentials or unsafe ports/fragments. The adapter validates metadata; it does not download media. This check alone is not a complete outbound-fetch SSRF solution covering DNS rebinding and redirect chains for a later fetcher.

## 8. Practical Implementation Explanation

`ReadOnlyInternalClient` sends only GET requests, sets `X-Seller-ID` and `X-Service-Identity`, disables redirect following, applies the configured timeout, and retries only safe reads up to the configured bound. It maps timeout, unavailable dependency, malformed response, not-found, forbidden, and rate-limit outcomes to stable application errors.

### Transport and schema sequence

`CatalogClient.from_settings()` and corresponding clients create the shared transport using a configured credential-free origin. The transport sends `X-Seller-ID` and protected `X-Service-Identity`, applies timeout and bounded safe-read retries, and maps HTTP failures before schema construction.

Then each client validates the payload's UUIDs, seller and requested resource identity. The context service validates these relationships again after aggregation, including when injected replacement readers return objects directly. Never trust a successful response to imply ownership.

| Service schema | Fields relevant to advertising | Validation examples |
|---|---|---|
| `CatalogProduct` | Product/seller IDs, name, price centimes, gross margin | Integer nonnegative price, finite Decimal percentage |
| `InventorySummary` | Product/seller IDs, available units, warehouse count | Nonnegative integer counters; boolean is not a valid count |
| `OrderOutcomeSummary` | Product/seller IDs, sample count, cancellation/return percentages | Required finite rates in range; confidence is separate policy |
| `CreativeMetadata` | Creative/seller IDs, name, URL, media type, status | Approved HTTPS origin and nonblank metadata |

Schematically the application calls `await service.get_context(seller_id=verified_seller, product_id=product_id, creative_id=creative_id)`. The resulting context is an input to policy, not an automatic eligibility approval.

AI composition later expects a loader with a `load()` method. P06 exposes `get_context()`. Runtime composition must adapt these contracts explicitly; passing this service object blindly as the later loader is not sufficient.

## 9. Important Classes, Functions, Interfaces, and Schemas

- `InternalReadClientConfig` holds an origin, service identity, timeout, and retry limit without exposing the identity in `repr`.
- `ReadOnlyInternalClient.get_json()` is the shared safe transport.
- `CatalogProduct`, `InventorySummary`, `OrderOutcomeSummary`, and `CreativeMetadata` are immutable mapped responses.
- `ProductAdvertisingContextService.get_context()` gathers required facts concurrently and rechecks seller/resource identity.

## 10. Database Changes

None. P06 has no repository implementation, schema migration, transaction, idempotency record, or database write.

## 11. API Changes

None. P06 adds no HTTP route. Existing P04 authentication and authorization continue to protect later API use cases that invoke these readers.

## 12. Security Considerations

Every client read has an explicit seller scope. A returned product or creative with another seller ID becomes a scoped `RESOURCE_NOT_FOUND`, preventing resource disclosure. Content Hub media URLs must be HTTPS, have no credentials or fragments, use the default HTTPS port, and match an approved storage host exactly. The adapter never fetches media URLs itself.

## 13. Error Handling

Timeouts produce `UPSTREAM_TIMEOUT`; connection and server failure produce `DEPENDENCY_UNAVAILABLE`; malformed payloads produce `UPSTREAM_INVALID_RESPONSE`; 404 becomes scoped `RESOURCE_NOT_FOUND`; 401/403 becomes `FORBIDDEN`; and 429 becomes `RATE_LIMITED`. Raw provider messages, payloads, and credentials never cross the boundary.

| Failure | Translation/behavior |
|---|---|
| Timeout or connection error | Bounded safe-read retries, then controlled dependency error |
| Upstream server failure | Bounded retry, then controlled unavailability |
| Not found or foreign response | Scoped absence |
| Forbidden service request | Controlled permission/dependency failure |
| Rate limit | Controlled rate-limit result; no hidden retry loop |
| Invalid JSON/schema/resource identity | Invalid upstream response; no invented facts |
| Incomplete one-of-four context | Abort aggregation as a valid proposal input |

Public errors and logs must not contain raw service payloads, service identity or media credentials. Inspect stable error codes and controlled transport events instead.

## 14. Testing Strategy

Contract tests use `httpx2.MockTransport`, which proves the actual request method, headers, paths, retries, response mapping, and failure translation without network access. Tests cover malformed fields, Decimal-safe rates, missing margin, invalid IDs, wrong product IDs, foreign sellers, unsafe URLs, partial aggregation failure, rate limits, identity rejection, and connection/time-out failures.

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

P06 adds no public endpoint of its own. A real exercise requires accessible internal services, approved service identity, seller-owned product/creative IDs, and configured storage hosts. The development Compose stack starts PostgreSQL/Redis/app only; it does not create Catalog, Inventory, Orders or Content Hub.

Read `CatalogClient`, `InventoryClient`, `OrdersClient`, and `ContentHubClient` and confirm each emits GET only. Compose their `from_settings()` adapters around a bounded `httpx2.AsyncClient`, then provide them to `ProductAdvertisingContextService`. Invoke `get_context()` with a verified seller and actual product/creative UUIDs. Inspect selected IDs/counts, not raw JSON or secrets.

For the successful scenario, verify all four services were contacted with matching seller scope and the returned product/creative IDs match. For a negative scenario, use a foreign or nonexistent product and expect controlled failure. Make Inventory unavailable and verify no partial context becomes a valid proposal. Use invalid Content Hub media metadata and verify rejection before later advertising use.

These are dependency-driven real checks. The later proposal exercise in [the manual walkthrough](MANUAL_WALKTHROUGH.md#8-know-what-is-required-for-a-complete-real-campaign-exercise) runs this context through an HTTP use case once runtime composition is available. Adapter contract tests complement it by exercising malformed responses reproducibly.

## 17. Design Decisions

The base service URLs are optional settings because deployment endpoints and operational timeout/retry values were not supplied as business constants. Once a client is selected, its factory requires all related values. All aggregation inputs are required because no P05 policy allows an unavailable inventory, order, or creative dependency to be ignored.

## 18. What I Should Learn From This Phase

Never pass an upstream payload directly into business logic. Validate it at the boundary, keep the minimum fields, bind it to tenant scope, and convert technical failures into stable application-level errors.

- [ ] Name the authoritative owner of each commerce fact.
- [ ] Trace seller/service identity through every outgoing read.
- [ ] Explain schema validation versus business confidence policy.
- [ ] Describe why four reads are concurrent but all required.
- [ ] Distinguish metadata URL validation from a complete safe-fetch system.
- [ ] Explain why a loader adapter is needed for later AI composition.

## 19. Interview Questions From This Phase

1. **Why can these reads retry?** The boundary exposes GET-only behavior with bounded attempts; unknown-outcome writes have different safety requirements.
2. **Why use narrow schemas?** They constrain accepted facts and isolate business code from upstream payload shape and transport.
3. **Why recheck ownership after aggregation?** Replacement readers can bypass HTTP adapters, so the application must still enforce seller/resource identity.
4. **Why not keep a partial context when Inventory fails?** Missing stock is not valid eligibility evidence; defaulting it invents a fact.
5. **Why disable redirects?** Protected service identity must not be forwarded to an unintended origin.
6. **Does a valid media host prove complete SSRF safety?** No. A later fetcher also needs DNS, redirect and destination controls.
7. **Why can valid order rates still fail eligibility?** Schema validity does not imply a sample large enough for business confidence.
8. **Why use protocols?** Application orchestration depends on required behavior, allowing HTTP adapters and controlled replacements without importing infrastructure details.

## 20. Common Mistakes

Do not expose raw internal JSON, follow attacker-controlled media redirects, use a caller-supplied seller ID as authority, retry writes after uncertain outcomes, log service credentials, or allow missing financial inputs to look valid.

## 21. Debugging Guide

Check the stable `ApplicationError.code` first. Then check whether the failure came from transport, HTTP status, schema mapping, tenant scope, or aggregation identity verification. Do not log or copy raw upstream payloads while debugging.

| Symptom | Check first |
|---|---|
| All reads fail | Configured origins and protected service identity |
| One reader fails | That service's timeout/status/schema contract |
| Foreign facts rejected | Seller and requested resource IDs at both validation layers |
| Creative URL rejected | HTTPS, configured approved host, port and credentials |
| Context seems valid but policy denies | Confidence sample, stock, margin and rate reason codes |
| AI loader method missing | `get_context()` versus later `load()` adapter contract |

Do not change unavailable facts to zero or remove seller comparisons to clear the failure. Repair data/integration while preserving the boundary.

## 22. Connection to Previous Phases

P02 supplies typed configuration and canonical errors. P04 supplies verified seller context and scoped lookup conventions. P05 supplies the deterministic advertising policies that consume the product, inventory, order, and creative facts provided by P06.

## 23. Preparation for the Next Phase

A future application use case must build these clients from protected settings, use verified `SellerContext` rather than client input, and pass the resulting context through P05 policies before it creates a proposal or any external mutation.

## 24. Final Phase Summary

### In one sentence

P06 supplies complete, validated, seller-owned commerce facts through read-only adapters.

### Before this phase

Domain rules existed without real service boundaries for their product/stock/order/creative inputs.

### After this phase

Application code can gather narrow trusted facts concurrently and fail safely when any required source is invalid.

### Most important engineering lesson

A successful transport response is not automatically a valid, owned or sufficient business fact.

Historical testing hardened service origins, identity representation, missing margin and ownership checks for replacement readers. Live internal connectivity remains a separate integration exercise.
