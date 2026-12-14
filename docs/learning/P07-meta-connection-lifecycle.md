# P07 — Meta connections, OAuth state, and protected credentials

[Learning index](README.md) · [Project guide](PROJECT_GUIDE.md) · [Previous: P06](P06-read-only-core-adapters.md) · [Next: P08](P08-meta-read-gateway.md)

This chapter describes the code present through P15. The prompt describes the intended connection lifecycle; the repository currently exposes start/list/disconnect HTTP endpoints and a server-side completion use case. The browser callback, provider authorization URL, code exchange, and production KMS adapters must be supplied by deployment integration. A healthy Docker stack does not supply those pieces automatically.

## 1. What We Built

P07 gives the marketing service a durable record saying which seller has connected which Meta identity and advertising account. The record contains an opaque credential reference rather than the Meta access token. That reference is a handle used by trusted infrastructure to locate protected credential material.

Before P07, the service could authenticate a Maroc Affiliate principal and evaluate advertising rules. It had no persistent Meta connection. After P07, a seller can begin a local connection, inspect safe connection summaries, and revoke application access. A trusted integration can complete the pending connection using validated provider facts.

```text
Verified Maroc Affiliate seller
    -> pending connection + signed state
    -> trusted OAuth integration obtains provider facts/token
    -> complete connection + protect token + link account
    -> P08 reads, P12 publication, P15 synchronization
```

A Maroc Affiliate JWT and a Meta OAuth token serve different purposes. The JWT identifies the caller to this service. The OAuth token authorizes the service to access Meta on behalf of the connected identity. One must never be accepted in place of the other.

## 2. Objectives of This Phase

| Category | Requirement | Implementation and purpose |
| --- | --- | --- |
| Functional | Start, complete, list, disconnect | `ConnectMeta`, `ListMetaConnections`, `DisconnectMeta` separate lifecycle operations |
| Architecture | Isolate credential storage | `TokenVault` is a narrow storage/revocation contract; provider storage choices stay outside routes |
| Security | Reject forged or replayed completion | Signed expiring state, persisted digest, pending-state guard, and a row lock |
| Security | Preserve seller isolation | Connection and account queries include verified seller scope |
| Reliability | Local revocation survives vault failure | HTTP disconnect commits local revocation before best-effort vault cleanup |
| Testing | Prove concurrency and secret separation | Pure signer/vault tests, authenticated API tests, and disposable PostgreSQL replay tests |

## 3. Files Created

Paths are relative to the repository root. This is the phase's component map; the shared modules also receive later additions.

| File | Purpose | Layer | Used By |
| --- | --- | --- | --- |
| `src/marketing_ai/infrastructure/crypto/token_vault.py` | Vault contracts, envelope composition, signed state | Infrastructure | Lifecycle services |
| `src/marketing_ai/infrastructure/database/models/meta.py` | Connection and linked-account metadata | Infrastructure | Repository/Alembic |
| `src/marketing_ai/infrastructure/database/repositories/meta_connections.py` | Seller-scoped reads and lifecycle writes | Infrastructure | P07 and later actions |
| `src/marketing_ai/application/meta/connect.py` | Begin and complete a connection | Application | Route/trusted callback integration |
| `src/marketing_ai/application/meta/disconnect.py` | Immediate local revocation and cleanup | Application | Disconnect route |
| `src/marketing_ai/application/meta/list_connections.py` | Safe connection summaries | Application | List route |
| `src/marketing_ai/api/v1/meta_connections.py` | Authenticated lifecycle HTTP boundary | Presentation | API router |
| `migrations/versions/0002_create_meta_connections.py` | Create both metadata tables | Migration | Alembic |
| `tests/unit/meta/test_token_vault.py` | Signer, vault, completion failures | Tests | Pytest |
| `tests/integration/meta/test_meta_connection_repository.py` | Real persistence/locking/tenancy | Tests | Database selection |
| `tests/api/test_meta_connection_api.py` | HTTP permissions, input, redaction | Tests | Default selection |

### `token_vault.py`

**Purpose:** separate credential plaintext from ordinary application storage. **Responsibility:** define `TokenVault`, encryption/storage ports, and state verification. **Must NOT do:** select a seller, perform a Meta request, or commit a transaction. **Main components:** `EnvelopeTokenVault`, `InMemoryTestTokenVault`, `OAuthStateSigner`, `OAuthState`. **Dependencies:** standard library and injected encryption/secret-manager implementations. **Used by:** connection use cases and deployment composition.

### `connect.py`

**Purpose:** enforce the local connection protocol. **Responsibility:** construct pending metadata, verify returned state, reject replay/currency mismatch, and store a credential reference. **Must NOT do:** trust frontend seller IDs or publish advertisements. **Main component:** `ConnectMeta`. **Dependencies:** repository, vault, signer, and platform currency. **Used by:** start endpoint and a trusted server-side completion integration.

### `meta_connections.py` repository

**Purpose:** implement scoped persistence. **Responsibility:** add, retrieve, connect, revoke, and resolve usable linked accounts. **Must NOT do:** silently commit, encrypt tokens, or decide HTTP permissions. **Main components:** `get`, `connect`, `revoke`, `get_connected_for_ad_account`. **Dependencies:** SQLAlchemy/session/models. **Used by:** lifecycle, publication, campaign actions, and synchronization.

### `meta_connections.py` router

**Purpose:** adapt HTTP to application calls. **Responsibility:** parse bodies, require permissions, obtain verified seller context, resolve configured dependencies, and commit successful lifecycle work. **Must NOT do:** accept token plaintext in a public body or fabricate a vault. **Dependencies:** FastAPI, schemas, application services and adapters. **Used by:** `api/v1/router.py`.

## 4. Files Modified

| File | What Changed | Why |
| --- | --- | --- |
| `src/marketing_ai/api/v1/router.py` | Includes the connection router | Make endpoints reachable |
| `src/marketing_ai/core/config.py` | Paired OAuth state secret/TTL settings | Require deliberate signing and expiry configuration |
| `.env.example`, `docker-compose.yml` | Describe/pass optional connection settings | Keep deployment configuration explicit |
| `migrations/env.py` | Registers model metadata | Include connection tables in schema comparisons |
| `src/marketing_ai/infrastructure/crypto/token_vault.py` later in P15 | Requires canonical signature encoding | Close alternate base64 spelling of unchanged signature bytes |

The last change is a later regression fix, included here because learners now read the corrected implementation.

## 5. Architecture Explanation

```text
HTTP start/list/delete
    -> identity and permission dependencies
    -> verified SellerContext
    -> application lifecycle service
          -> MetaConnectionRepository -> PostgreSQL metadata
          -> OAuthStateSigner          -> local cryptography
          -> TokenVault                -> encryption + secret manager

Trusted callback integration -> ConnectMeta.complete
```

The vault is a storage abstraction; it is not an identity verifier. The repository is a metadata adapter; it is not the token store. The route owns HTTP response and commit timing. These boundaries make it possible to replace a secret manager without changing connection semantics.

The current application imports concrete infrastructure types for connection composition. Understand this as the repository's implemented boundary rather than assuming every use case already depends exclusively on domain ports. Domain advertising entities remain independent of OAuth/HTTP/SQLAlchemy.

## 6. Request / Data Flow

### Starting

1. `POST /meta/connections/start` validates `session_id` and a nonempty tuple of scope strings.
2. Bearer identity must grant `ads.manage`; seller context comes from the verified principal.
3. `get_token_vault` and `get_state_signer` resolve explicitly configured dependencies.
4. `ConnectMeta.start` generates a connection UUID and signs seller/session/connection/expiry data.
5. It stores a `PENDING` row with the SHA-256 digest of the returned state and its expiry.
6. The route commits, then returns `connection_id` and `state` with HTTP 201.

### Completing server-side

1. A trusted integration calls `ConnectMeta.complete` with provider token/account facts.
2. The signer verifies format, HMAC and expiry. The service compares the signed seller to the supplied trusted seller.
3. The seller-scoped connection row is locked using `FOR UPDATE`.
4. Status must be `PENDING`, the digest must match, and persisted expiry must remain valid.
5. Currency must match the configured platform currency before the vault stores anything.
6. The vault returns a reference; the repository sets `CONNECTED`, clears state metadata and adds the active account link.
7. The caller commits. A repository failure after vault storage triggers best-effort removal of the new reference.

The state includes a session ID, but `complete` does not accept an independently authenticated session argument to compare against it. The surrounding callback integration must enforce that session binding. Do not mistake a signed field for a separate session check.

### Disconnecting

The route obtains and locks the owned connection, marks it `REVOKED`, deactivates links, commits PostgreSQL, then attempts vault revocation. Credential cleanup failure is swallowed after local access is disabled. This does not pause or delete campaigns already running on Meta.

## 7. Theory You Need to Understand

### OAuth authorization

**Definition:** an external service delegates limited access through a token. **Why it exists:** applications can act with granted scopes without collecting the user's provider password. **How we use it here:** the completion use case stores a token behind a vault reference. **Without it:** storing provider passwords or exposing tokens would greatly expand credential risk. The repository is the local lifecycle portion, not a complete OAuth browser implementation.

### Signed state and CSRF

**Definition:** state correlates an authorization response with the initiating operation; signing detects modifications. **Why it exists:** an attacker must not attach their provider account to another seller's connection. **Here:** HMAC covers canonical state data, and pending-row/digest checks associate completion with one local request. **Without it:** a forged or replayed completion could change account ownership.

Signing is integrity, not encryption. The base64 state can be decoded. It contains identifiers and expiry, not a Meta token.

### Envelope encryption and references

**Definition:** encryption protects plaintext; envelope systems typically protect data keys using a managed key service. **Why it exists:** credential storage needs controlled access and key management. **Here:** an injected `EnvelopeEncryptor` returns ciphertext, a `SecretManager` stores it, and PostgreSQL stores only its returned handle. **Without it:** a routine database query could reveal usable tokens. `EnvelopeTokenVault` does not itself implement a cloud KMS or token decryption resolver.

### Replay protection and row locks

**Definition:** a replay repeats a previously accepted message; a row lock serializes competing state changes. **Why it exists:** valid signatures can be replayed. **Here:** a completed row is no longer pending and its state digest is cleared. Two callbacks cannot both complete the same row when they use the locking repository. **Without it:** two concurrent callbacks could store conflicting credentials/account links.

## 8. Practical Implementation Explanation

The state has two textual segments: encoded JSON and encoded HMAC. Verification decodes the signature and re-encodes it to require a canonical spelling, then compares bytes using `hmac.compare_digest`. This prevents the last-character alias failure reproduced in regression testing.

```python
# Relevant fragment, not a full callback implementation:
model = await repository.get(
    seller_id=seller_id,
    connection_id=parsed.connection_id,
    lock_for_update=True,
)
```

Both the identifier and seller predicate matter. A UUID's unpredictability is not authorization. The lock matters only while the caller's transaction remains open.

`EnvelopeTokenVault.store` accepts a nonempty string, encodes it as bytes, encrypts it, and passes only ciphertext to secret storage. `InMemoryTestTokenVault` stores plaintext in an in-memory test dictionary; it exists to make controlled tests explicit, and `create_app` does not compose it.

`DisconnectMeta.execute` is a convenience wrapper, but the HTTP route deliberately calls `revoke_local`, commits, then calls `revoke_credential`. That ordering is the durability guarantee. A caller reusing the wrapper must still understand transaction ownership.

## 9. Important Classes, Functions, Interfaces, and Schemas

| Name | Type | File | Responsibility |
| --- | --- | --- | --- |
| `OAuthStateSigner` | Class | `infrastructure/crypto/token_vault.py` | Issue and verify signed expiring state |
| `TokenVault` | Protocol | Same | Store/revoke protected credential references |
| `EnvelopeEncryptor`, `SecretManager` | Protocols | Same | Deployment encryption and secret storage |
| `ConnectMeta` | Use case | `application/meta/connect.py` | Start/complete connection protocol |
| `DisconnectMeta` | Use case | `application/meta/disconnect.py` | Disable local use and clean up credentials |
| `MetaConnectionModel` | SQLAlchemy model | `infrastructure/database/models/meta.py` | Connection metadata |
| `MetaAdAccountLinkModel` | SQLAlchemy model | Same | Seller/account association |
| `StartBody`, `ConnectionOut` | Pydantic schemas | `api/v1/meta_connections.py` | Safe input/output |

## 10. Database Changes

Migration `0002_create_meta_connections.py` creates:

| Table | Important columns and constraints |
| --- | --- |
| `meta_connections` | UUID primary key; indexed seller UUID; status/scopes; external user ID; unique nullable credential reference; unique nullable state digest; timezone-aware state/token/revocation/timestamp fields |
| `meta_ad_account_links` | UUID primary key; connection foreign key; indexed seller UUID; external account ID; currency; active flag; unique `(seller_id, external_account_id)` |

```text
meta_connections.connection_id
    -> meta_ad_account_links.connection_id

both rows carry seller_id
ordinary rows contain reference/metadata, never token plaintext
```

Seller ownership is enforced in repository/application predicates; the link foreign key itself is on connection ID, not a composite tenant key. Do not claim this schema independently enforces every seller relationship. Repositories flush but do not commit.

## 11. API Changes

| Endpoint | Permission | Request | Successful response |
| --- | --- | --- | --- |
| `POST /meta/connections/start` | `ads.manage` | `session_id`, nonempty `scopes` | 201 with connection UUID and signed state |
| `GET /meta/connections` | `ads.read` | None | 200 array of safe summaries |
| `DELETE /meta/connections/{connection_id}` | `ads.manage` | Owned connection UUID | 204, no body |

Summaries include connection ID, status, scopes, expiry and creation time. They omit token, credential reference and OAuth state digest. Missing identity is 401, missing permission 403, foreign/missing connection 404, bad shape 422, and missing lifecycle dependencies 503. Completion is a use case, not a registered HTTP callback endpoint.

## 12. Security Considerations

The JWT supplies seller scope; request `session_id` identifies the pending authorization context and cannot select another seller. HMAC/expiry/digest/state guards reject forgery and replay. Currency mismatch is rejected before credential storage. Response projection prevents ordinary APIs from returning vault references or tokens.

Scope strings in the start body are requested metadata, not proof of provider-granted privileges. A deployment callback must verify actual granted scopes. The current `complete` method does not perform the provider code exchange or replace requested scopes with separately supplied granted scopes.

Treat state and credential references carefully even though they are not plaintext tokens. No OAuth credential belongs in the LLM context, task payload, support ticket or log. Use the configured protected secret mechanism rather than making a production test vault.

## 13. Error Handling

| Failure | Expected Behavior | Why |
| --- | --- | --- |
| Forged, expired, mismatched persisted state or replay | Completion raises `STATE_CONFLICT` | Cannot complete an unrelated/finished request |
| Signed seller differs | `RESOURCE_NOT_FOUND` | Hide cross-seller resource existence |
| Wrong account currency | `VALIDATION_FAILED`, no vault store | Currency conversion is outside MVP |
| DB operation after vault store fails | Best-effort revoke new reference, propagate failure | Avoid orphaned new credentials where possible |
| Vault unavailable during disconnect cleanup | Local revocation stays committed | Revocation must fail closed locally |
| Vault/signer absent at HTTP composition | Canonical `DEPENDENCY_UNAVAILABLE` | No insecure fallback |

The HMAC verifier reports only safe verification failure. The completion use case translates it to application state conflict. HTTP handlers apply the shared safe envelope. Direct vault failures are not a promise of a fully transactional cloud-secret operation; metadata and external secret storage cannot share one database transaction.

## 14. Testing Strategy

Unit tests exercise vault storage/revocation, ciphertext-only secret-manager input, signer round trip, forgery, expiry and canonical signature aliases. Completion tests prove currency is checked before storage, replay is rejected, and failed metadata persistence attempts reference cleanup.

API tests exercise permission boundaries, malformed start bodies, verified seller propagation and omitted sensitive fields. Database tests migrate a disposable PostgreSQL instance and prove scoped retrieval, account uniqueness, simultaneous completion with one winner and durable local revocation when cleanup fails.

These checks prove the local protocol. They do not prove a real Meta authorization-code exchange, cloud KMS deployment, App Review approval, or a browser callback session implementation.

## 15. Commands Used

```bash
uv run --locked pytest -q tests/unit/meta/test_token_vault.py tests/api/test_meta_connection_api.py
uv run --locked pytest -q -m database tests/integration/meta/test_meta_connection_repository.py
uv run --locked ruff check .
uv run --locked mypy src tests
```

For a real local stack, follow [the manual walkthrough](MANUAL_WALKTHROUGH.md). It uses the existing development Compose overlay and does not erase database volumes.

## 16. How to Test It Manually

First start/migrate the local stack and obtain the development identity as documented in the walkthrough. In the same shell:

```bash
curl -i -H "Authorization: Bearer $TOKEN" "$BASE/meta/connections"
curl -i "$BASE/meta/connections"
```

The authenticated empty database returns 200 and `[]`; the unauthenticated call returns 401. That checks HTTP identity and scoped reading, not OAuth completion.

With a configured signer and deployment-provided vault, start a connection:

```bash
curl -i -X POST "$BASE/meta/connections/start" \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"session_id":"33333333-3333-4333-8333-333333333333","scopes":["ads_read","ads_management"]}'
```

The stock development overlay does not compose a vault; 503 at this step can be the expected missing-dependency result. Successful completion requires the trusted server-side integration. After it completes, list again and verify only safe metadata. Use the returned connection UUID with DELETE, then confirm its status becomes revoked and its account links inactive. Do not invent a callback URL or insert a token into PostgreSQL to bypass the missing integration.

## 17. Design Decisions

**Reference rather than token column:** limits exposure from ordinary DB access. Encrypting a token column is possible, but this implementation delegates protected storage and key management to injected ports.

**Local revocation before cleanup:** prioritizes immediate application denial. A remote revocation-first design would leave a window where external failure prevents disabling local access.

**Persisted pending state plus lock:** makes replay rejection durable across API instances. An in-memory used-state set would disappear on restart and disagree across instances.

**Explicit deployment ports:** allows realistic provider/KMS integration without a pretend local production secret store. It also means basic Compose startup cannot complete every lifecycle operation by itself.

## 18. What I Should Learn From This Phase

- [ ] Explain the difference between platform authentication and provider authorization.
- [ ] Describe why signing does not hide the contents of state.
- [ ] Explain how expiry, pending state and a row lock cooperate against replay.
- [ ] Trace plaintext, ciphertext and opaque reference through the vault boundary.
- [ ] Identify the missing deployment callback/session/granted-scope integration.
- [ ] Explain why disconnect does not stop an existing Meta campaign.

## 19. Interview Questions From This Phase

**Q: Is a signed OAuth state encrypted?** No. Its integrity is protected; its encoded contents remain readable.

**Q: Why store a state digest?** To compare a returned state to the exact pending local request without persisting the returned state text.

**Q: Why can a valid signed state still be unsafe?** It might be expired, already used, bound to another seller, or insufficiently checked against the active callback session.

**Q: How does a row lock prevent two callback winners?** One transaction completes first; the other then observes a nonpending row and rejects replay.

**Q: What happens if secret cleanup fails after disconnect?** Local metadata still prevents application use; cleanup remains an operational concern.

**Q: Does `EnvelopeTokenVault` provide a real cloud KMS?** It composes injected encryption/storage interfaces; deployment supplies concrete implementations.

**Q: Where is the public callback endpoint?** None is registered here; completion is a server-side use case awaiting integration.

## 20. Common Mistakes

Treating requested scopes as granted privileges would let caller text masquerade as authorization. Returning a credential reference in connection output unnecessarily widens a sensitive boundary. Fetching a connection by UUID without seller scope turns random-looking IDs into an insecure authorization mechanism.

Another mistake is assuming database rollback revokes a vault token automatically. The secret manager is outside the transaction, so cleanup must be explicit and may fail. Finally, disconnect is not campaign pause: disabling future API access does not undo remote advertising state.

## 21. Debugging Guide

**Problem:** start returns 503. **Possible cause:** vault missing, signer pair absent. **Diagnose:** inspect dependency wiring and required setting names, never secret values. **Fix:** compose a vault and paired signing/TTL settings through the deployment entrypoint.

**Problem:** completion returns conflict. **Possible cause:** expiry, replay, wrong state digest, row no longer pending. **Diagnose:** inspect safe status/timestamps and request correlation. **Fix:** begin a new connection; do not reset a consumed row manually.

**Problem:** completion fails while credentials remain stored. **Possible cause:** metadata write or cleanup failure. **Diagnose:** use protected vault operational tooling. **Fix:** reconcile orphan references through authorized support procedures.

**Problem:** revoked connection still has campaigns in Ads Manager. **Cause:** revocation disables this application's access, not remote delivery. **Fix:** use an authorized campaign-management path with usable credentials.

## 22. Connection to Previous Phases

P03 provides sessions, transactions and migrations. P04 provides verified identity, permissions and seller context. P05 provides the shared currency/lifecycle vocabulary. P02 supplies configuration/error/logging infrastructure. Those pieces let P07 focus on one local connection protocol.

## 23. Preparation for the Next Phase

P08 can discover a seller's credential references and read Meta through a protected resolver. P12/P14/P15 can require active linked accounts and unexpired connections. The reference is deliberately opaque: later callers must resolve it in infrastructure rather than interpreting it as token text.

## 24. Final Phase Summary

### In one sentence

P07 establishes durable seller-scoped connection metadata and protected credential boundaries.

### Before this phase

There was no persistent relationship between a seller and a usable Meta account.

### After this phase

Local start/completion/revocation semantics exist, with deployment integration still needed for real OAuth and vault access.

### Most important engineering lesson

Credentials, identity, account ownership and lifecycle state are separate facts that must be verified at their own boundaries.
