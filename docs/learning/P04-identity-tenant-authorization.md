# P04 — Identity, Seller Scope, and Authorization

Previous: [P03 persistence](P03-postgresql-persistence.md). Next: [P05 domain](P05-advertising-domain.md). See [the walkthrough](MANUAL_WALKTHROUGH.md) for a signed local identity exercise.

## 1. What We Built

P04 verifies Maroc Affiliate signed identity at the HTTP boundary, constructs an immutable framework-independent principal, maps roles to explicit advertising permissions, and supplies verified seller context to owned resource lookups.

It adds no login/password database and no advertising business endpoint of its own. It is the reusable trust boundary later routes depend on.

## 2. Objectives of This Phase

Reject invalid identity before business work. Distinguish authentication from permission checks. Prevent callers from choosing a different seller through request data. Make foreign and missing owned resources equally absent. Keep JWT/HTTP parsing out of domain rules.

## 3. Files Created

Paths below are relative to `src/marketing_ai/` unless prefixed with `tests/`.

| File | Responsibility |
|---|---|
| `core/security.py` | Identity verifier port and fixed HS256 adapter |
| `domain/identity/principal.py` | Immutable verified principal and seller context |
| `domain/identity/permissions.py` | Approved role/permission vocabulary and mapping |
| `application/identity/authorization.py` | Permission checks and scoped lookup helper |
| `tests/unit/identity/test_permissions.py` | Role mapping and application authorization |
| `tests/api/test_authentication.py` | Token parsing, claims, signatures and safe responses |
| `tests/security/test_tenant_isolation.py` | Owned lookup scope and foreign/missing equivalence |

## 4. Files Modified

`api/dependencies.py` composes verification and exposes authenticated-principal, seller-context and permission dependencies. Central settings, environment template and Compose wiring document required identity configuration. Test fixtures use isolated synthetic keys, not deployment secrets.

## 5. Architecture Explanation

```mermaid
flowchart TD
    H[Bearer token] --> V[Identity verifier]
    V --> P[Verified Principal]
    P --> A[Explicit permission check]
    P --> S[SellerContext]
    A --> U[Application use case]
    S --> U
    U --> R[Repository query with seller and resource ID]
```

The verifier handles cryptographic/parsing details. The principal carries trusted facts. Application authorization decides whether those facts permit a use case. The repository enforces the owned lookup scope before returning resource data.

## 6. Request / Data Flow

The route dependency extracts one bearer identity, verifies fixed-algorithm signature and approved claims, and constructs `Principal`. Effective permissions combine known direct permissions with explicit role mapping. The route requires its declared permission. `SellerContext.from_principal()` supplies one verified seller ID to the use case.

A later lookup uses `get_for_seller(seller_id=..., resource_id=...)`. It never retrieves a foreign resource by ID first and then checks ownership. Missing/foreign results become scoped 404.

## 7. Theory You Need to Understand

### Authentication versus authorization

Authentication establishes who supplied a valid identity. Authorization decides whether that identity may perform an operation. A valid viewer can authenticate yet be forbidden to publish. These failures must not become the same public error.

### JWT signing

A compact signed JWT has encoded header/claims/signature segments. HMAC verification checks integrity and possession of the issuer's shared signing key. It does not encrypt claims. The verifier must select its allowed algorithm independently of the token and verify issuer, audience and time as well as signature.

### Canonical base64url

Some changed final characters can decode to identical bytes because unused padding bits differ. Comparing decoded signatures alone misses that textual ambiguity. The verifier decodes and re-encodes segments and requires a canonical representation before comparing the signature.

### RBAC and explicit permissions

Roles collect permissions; routes should require the permission representing their operation. This avoids scattering assumptions such as “manager always means every mutation” across routes. Unknown roles/permissions are rejected rather than trusted.

### IDOR and tenant isolation

An insecure direct object reference occurs when possession of an ID substitutes for authorization. A UUID is difficult to guess but is not an access-control rule. Seller scope must be part of the query even when IDs are globally unique.

## 8. Practical Implementation Explanation

`HmacSha256IdentityVerifier` accepts the fixed HS256 contract. It validates compact structure, canonical encoding and JSON shape, rejects duplicate keys, checks signature through constant-time comparison, then validates issuer, audience, expiry and UUID/role/permission claims. A present alternate `user_id` must agree with `sub`.

Required claims include `iss`, `aud`, `exp`, `sub`, `seller_id`, `roles` and `permissions`. The active seller membership must come from the trusted issuer. The local verifier does not query remote membership revocation on every request; production integration must define that behavior.

`Principal` is frozen and rejects invalid identifiers/vocabulary. Its admin flag records a fact but does not grant an implicit permission or cross-seller bypass. `authorize()` checks one explicit `Permission`. `get_owned_resource()` supplies trusted scope to the lookup and converts absence to the canonical application error.

## 9. Important Classes, Functions, Interfaces, and Schemas

| Symbol | Responsibility |
|---|---|
| `IdentityVerifier` | Replaceable trusted identity contract |
| `HmacSha256IdentityVerifier` | Current local signed-claims adapter |
| `Principal` | User/seller identity, immutable roles/effective permissions |
| `SellerContext` | Verified tenant boundary |
| `Permission`, `Role` | Closed advertising vocabulary |
| `permissions_for_roles` | Explicit union of mapped permissions |
| `authorize` | Application permission denial |
| `SellerScopedLookup`, `get_owned_resource` | Query scope before resource access |
| `get_authenticated_principal`, `get_seller_context` | FastAPI entry composition |
| `require_permission` | Route dependency factory |

| Role | Effective permissions |
|---|---|
| `ads_viewer` | `ads.read` |
| `ads_manager` | `ads.read`, `ads.manage` |
| `ads_approver` | `ads.read`, `ads.approve` |
| `ads_admin` | All four known advertising permissions |

## 10. Database Changes

None. The service trusts the platform-issued identity contract and does not create its own user/password/membership database. Future owned repositories must include seller predicates; identity validation alone cannot prevent a later unscoped SQL query.

## 11. API Changes

No new P04 business route. Later endpoints declare read/manage/approve requirements using the shared dependencies. Authentication errors use 401, valid identities without the needed permission use 403, and absent owned resources use 404.

## 12. Security Considerations

Never derive tenant scope from untrusted headers/body/query values. Never log bearer tokens, signing keys or raw verifier exceptions. Validate issuer and audience so a token intended for another system cannot be accepted just because its signature is valid.

The HS256 key is shared trust material. Secure distribution, rotation, token lifetime and membership-revocation behavior require a production identity contract. An approved replacement verifier can change the adapter while preserving principal/permission/use-case boundaries.

## 13. Error Handling

Malformed, expired, wrong-signature, wrong-issuer/audience, unsupported-algorithm and unknown-vocabulary inputs become safe authentication failure. Internal verifier details are not returned. A malformed verifier result must fail closed rather than becoming a partially trusted principal.

The adapter performs no network I/O or retries. A future remote identity adapter must apply explicit timeouts, preserve cancellation and reject uncertain identity results.

## 14. Testing Strategy

Use adversarial tokens as well as a valid token: altered bytes, noncanonical final encoding, duplicate JSON keys, missing/expired claims, wrong issuer/audience and unknown permissions. Unit tests verify the role matrix and frozen context. Security tests verify the repository receives both seller/resource IDs and that foreign and missing resources behave alike.

Live verification additionally requires the real platform issuer and membership behavior. A synthetic local key demonstrates the service boundary without proving production key management.

## 15. Commands Used

```bash
uv run --locked pytest -q tests/unit/identity tests/api/test_authentication.py tests/security/test_tenant_isolation.py
```

For real local HTTP identity, use [walkthrough steps 5–6](MANUAL_WALKTHROUGH.md#5-create-a-local-only-development-identity); it generates a token from the running local app's configuration rather than guessing a key.

## 16. How to Test It Manually

Call the real proposal list without a token and with a malformed token: both should return 401. Use a valid local development token: an empty owned list should return 200. Use a signed viewer identity and try a manage operation: authorization should reject it.

With real owned data, use another seller's valid identity against its UUID. Expect scoped 404. Compare a nonexistent UUID under the same identity. Finally, change issuer/audience or expiry in a properly signed local token and verify authentication rejection. Do not use real signing secrets outside the intended identity service.

## 17. Design Decisions

| Decision | Reason |
|---|---|
| Fixed algorithm in verifier | Avoid token-selected cryptographic trust |
| Frozen domain principal | Prevent request code mutating trusted scope |
| Explicit permission dependency | Keep route intent reviewable |
| Query seller scope before loading | Prevent foreign data access/existence disclosure |
| No admin flag bypass | Avoid implicit cross-tenant privileges |
| Replaceable verifier port | Support the finalized platform identity protocol |

## 18. What I Should Learn From This Phase

- [ ] Distinguish 401, 403 and scoped 404.
- [ ] Explain why signed claims are not encrypted claims.
- [ ] Explain canonical base64url validation.
- [ ] Map the four roles to explicit permissions.
- [ ] Trace verified seller scope into SQL lookup.
- [ ] Explain why UUID secrecy and admin flags are not authorization.
- [ ] Identify production membership/rotation requirements.

## 19. Interview Questions From This Phase

1. **Why check issuer and audience after signature?** A valid signature alone does not establish that this issuer/token was intended for this service.
2. **Why fix the algorithm?** Untrusted token metadata must not choose the verifier's security policy.
3. **Why can a viewer get 403 with a valid token?** Authentication succeeded, but authorization for the requested operation did not.
4. **Why include seller ID in repository calls?** Resource possession does not establish ownership, and scope must apply before reading data.
5. **Why treat foreign and missing IDs alike?** It avoids revealing cross-tenant resource existence.
6. **Why is the principal immutable?** Downstream code must not alter verified identity/scope during a request.
7. **Does platform-admin imply cross-seller access?** Not in this implementation; an explicit audited administrative policy would be required.
8. **What does local JWT verification not establish?** Live membership revocation, production key management and remote issuer availability.

## 20. Common Mistakes

Checking only signature, accepting unknown roles, using body seller IDs, loading a foreign row before scope validation, returning verifier text, and treating an admin flag as an implicit bypass all weaken the intended boundary.

## 21. Debugging Guide

For 401, check token shape, canonical encoding, configured issuer/audience, local time/expiry, and whether the intended issuer signed it. Do not print the token/key into logs. For 403, inspect the known permission/role mapping. For 404, compare the verified seller and local resource UUID; do not disable scope to “fix” it.

If bare tools cannot import FastAPI/Pydantic, use `uv sync --locked` and `uv run --locked`; that is an environment issue, not an authentication defect.

## 22. Connection to Previous Phases

P02 supplies typed protected settings, safe errors and trace IDs. P03 supplies later query/transaction boundaries. P04 establishes the trusted seller context those persistence operations must carry.

## 23. Preparation for the Next Phase

P05 defines seller-owned advertising entities and policies. Keep authentication parsing outside those modules while passing explicit seller IDs and enforcing ownership invariants where business facts are combined.

## 24. Final Phase Summary

### In one sentence

P04 turns verified platform identity into explicit permission and seller-owned access boundaries.

### Before this phase

The service had HTTP/database foundations without a trusted tenant identity boundary.

### After this phase

Routes and use cases can declare permissions and query only resources owned by the verified seller.

### Most important engineering lesson

Identity, permission and ownership are separate checks; every owned data path needs all applicable boundaries.
