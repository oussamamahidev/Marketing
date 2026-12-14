# P08 — The Meta gateway, typed reads, and integration contracts

[Learning index](README.md) · [Project guide](PROJECT_GUIDE.md) · [Previous: P07](P07-meta-connection-lifecycle.md) · [Next: P09](P09-campaign-proposals.md)

## 1. What We Built

P08 adds a controlled way to discover Meta advertising accounts and retrieve campaign metrics. Application code asks for a named business operation, such as account discovery. Infrastructure translates that operation into the repository's fixed MCP-over-HTTP contract and maps its response into typed internal values.

```text
P07 seller connection and protected reference
    -> P08 authorized account/insight reads
    -> typed MetaAdAccount / MetaCampaignInsights
    -> proposal account validation and later performance synchronization
```

P08 introduced reads. The same gateway file now also contains P12 publication, P13 lookup, and P14 status actions; those additions belong to their own chapters. A protocol listing a write method does not mean the P08 read client originally exposed it.

## 2. Objectives of This Phase

| Category | Requirement | How and why |
| --- | --- | --- |
| Functional | List accounts and obtain insights | Typed gateway methods hide provider transport details |
| Architecture | Keep MCP outside domain/application behavior | A `MetaAdsGateway` protocol and infrastructure adapter separate intent from execution |
| Security | Fixed operations and isolated tokens | No public arbitrary-tool method; resolver supplies the authorization header locally |
| Reliability | Distinguish integration failures | Bounded reads translate timeout, denial, rate limit and malformed output into stable errors |
| Testing | Validate the contract, not just mocked return values | Tests inspect actual request shapes and schema mapping through mock HTTP transport |

## 3. Files Created

| File | Purpose | Layer | Used By |
| --- | --- | --- | --- |
| `src/marketing_ai/domain/advertising/meta_gateway.py` | Gateway protocol and provider-neutral records | Domain boundary | Application use cases |
| `src/marketing_ai/infrastructure/integrations/meta/mcp_client.py` | Fixed read operations, credentials, deadlines/retries | Infrastructure | Gateway |
| `src/marketing_ai/infrastructure/integrations/meta/gateway.py` | Validate and map provider data | Infrastructure | Application composition |
| `src/marketing_ai/infrastructure/integrations/meta/schemas.py` | Explicit external response schemas | Infrastructure | Gateway |
| `src/marketing_ai/application/meta/list_ad_accounts.py` | Discover accounts via owned connections | Application | Accounts endpoint |
| `src/marketing_ai/application/meta/get_campaign_insights.py` | Verify accessible account before reading insights | Application | Insights endpoint |
| `tests/unit/meta/test_gateway_mapping.py` | Mapping and account ownership behavior | Tests | Default suite |
| `tests/contract/meta/test_meta_gateway_contract.py` | Transport/failure/schema contract | Tests | Default suite |
| `tests/api/test_meta_ad_accounts.py` | Authenticated read endpoints | Tests | Default suite |

### `meta_gateway.py`

**Purpose:** give application code a typed provider boundary. **Responsibility:** name supported operations and their input/output values. **Must NOT do:** define HTTP paths, tool names or token resolution. **Main components:** `MetaAdsGateway`, `MetaAdAccount`, `MetaCampaignInsights`. **Dependencies:** standard library only. **Used by:** use cases and infrastructure implementation.

### `mcp_client.py`

**Purpose:** implement the transport contract. **Responsibility:** choose private fixed tools, resolve a credential reference, send one bounded read attempt at a time, translate failures and record metrics. **Must NOT do:** accept arbitrary user tool names or claim a read authorized a future write. **Main components:** `MetaMcpClient`, `MetaReadClientConfig`, `CredentialResolver`. **Dependencies:** `httpx2`, canonical errors, metrics. **Used by:** `MetaMcpGateway`.

### `gateway.py` and `schemas.py`

**Purpose:** keep raw external data out of business behavior. **Responsibility:** parse response structure, verify requested IDs/dates and construct internal records. **Must NOT do:** silently accept another account's result or return raw JSON. **Main components:** `MetaMcpGateway`, `AdAccountsResponse`, `CampaignInsightsResponse`. **Dependencies:** typed domain values, Pydantic, read client. **Used by:** authorized application reads.

## 4. Files Modified

| File | What Changed | Why |
| --- | --- | --- |
| `src/marketing_ai/api/v1/meta_connections.py` | Adds account and insights endpoints plus gateway dependencies | Reuse the existing authenticated Meta surface |
| `src/marketing_ai/core/config.py` | Optional MCP endpoint | HTTP-only startup remains possible; actual reads require configured composition |
| `.env.example`, Compose configuration | Describe/pass endpoint configuration | Avoid hard-coded integration addresses |

## 5. Architecture Explanation

```text
GET insights
    -> ads.read + SellerContext
    -> GetCampaignInsights
         -> owned connection repository
         -> MetaAdsGateway protocol
                 ^ implemented by MetaMcpGateway
                 -> response schemas
                 -> MetaMcpClient
                 -> protected resolver + /tools/call
```

Dependency inversion means business callers depend on the operation contract, while the adapter implements it. The domain protocol does not import an MCP package. Switching to a different verified provider transport should change the adapter, not permission rules or application intent.

The concrete gateway currently ignores its `seller_id` parameter internally and operates on the credential reference. Seller-to-reference authorization is therefore enforced by the calling use case/repository. Passing a seller ID into an adapter is not, by itself, proof the adapter validates that seller.

## 6. Request / Data Flow

### Account discovery

1. HTTP identity must grant `ads.read`.
2. `ListAdAccounts` loads only connection rows for the verified seller.
3. `credential_references` selects nonempty references from rows marked `CONNECTED` and deduplicates them.
4. The gateway asks the MCP client to discover accounts for each reference.
5. The resolver obtains token plaintext locally; only the outbound authorization header contains it.
6. Pydantic validates the account response; the gateway maps account ID, name, currency and active status.
7. The use case deduplicates account IDs and returns safe records.

This older discovery helper filters status/reference, not token-expiry timestamps itself. An expired/unresolvable credential can fail at resolution/provider access. Later publication/sync paths use the stricter unexpired linked-account repository query.

### Insights

`GetCampaignInsights` validates identifiers and date ordering, then discovers accounts for owned references. It calls the insights method only after finding the requested account in that discovered set. The gateway also verifies the response account, campaign, start date and end date exactly match the request. Merely supplying an external account ID is insufficient.

## 7. Theory You Need to Understand

### Gateway and adapter

**Definition:** a gateway names business-facing operations; an adapter translates them into external technology. **Why:** provider details change independently of business rules. **Here:** `get_campaign_insights` is the gateway operation, and the fixed MCP tool is the transport detail. **Without it:** routes, AI nodes and domain policies would all depend on provider JSON and tool spelling.

### Anti-corruption boundary

**Definition:** map another system's model into an internal model before using it. **Why:** successful transport does not guarantee valid data. **Here:** response schemas reject unexpected structure and the gateway checks identity/date correspondence. **Without it:** a malformed count, wrong account or extra field might enter persistence or AI context.

### Read retry versus write retry

**Definition:** repeating a read typically observes data; repeating a creation can produce another object. **Why:** network failure says little about remote acceptance. **Here:** the read transport permits bounded retries, while later mutation transport makes no automatic attempted-write retry. **Without the distinction:** a temporary timeout could create duplicate ads.

### Allowlisting

**Definition:** expose only explicitly supported capabilities. **Why:** arbitrary tool invocation expands the authority of every caller. **Here:** fixed methods select private tool constants. **Without it:** user text or model output could choose an unreviewed mutation tool.

## 8. Practical Implementation Explanation

`MetaReadClientConfig` requires a credential-free HTTP(S) origin, positive timeout and nonnegative retry count. It rejects embedded username/password, query, fragment and nonroot path. Settings normalization removes a trailing slash before composition. These checks validate shape; they are not a complete network egress/DNS policy.

The read request is the repository's integration contract:

```json
{
  "tool": "meta.ads.campaigns.insights.get",
  "arguments": {
    "account_id": "act_example",
    "campaign_id": "campaign_example",
    "date_start": "2026-10-01",
    "date_end": "2026-10-01"
  }
}
```

It is sent to `/tools/call`; token plaintext is not in `arguments`. These names/shapes describe this repository's expected MCP service, not a claim that every MCP server or Meta Graph API accepts them.

Timeouts, request failures and provider 5xx can retry within the configured bound. A provider 429 can retry only when a numeric `Retry-After` is usable, no greater than the configured request deadline, and attempts remain. Authorization denial, absence and invalid response do not get blindly retried. Redirect following is disabled.

After HTTP success, the payload must be a JSON object. External schemas forbid extra fields; insight counters use strict nonnegative integers, rejecting booleans and fractional values. Schema validation is followed by semantic matching of account/campaign/dates. The result is `MetaCampaignInsights`, not an untrusted dictionary.

Metrics record operation and outcome plus duration. Seller/account/campaign IDs are deliberately not metric labels.

## 9. Important Classes, Functions, Interfaces, and Schemas

| Name | Type | File | Responsibility |
| --- | --- | --- | --- |
| `MetaAdsGateway` | Protocol | `domain/advertising/meta_gateway.py` | Stable operation contract |
| `MetaAdAccount`, `MetaCampaignInsights` | Dataclasses | Same | Safe normalized outputs |
| `CredentialResolver` | Protocol | `infrastructure/integrations/meta/mcp_client.py` | Resolve a protected reference locally |
| `MetaMcpClient` | Adapter | Same | Fixed MCP transport |
| `MetaMcpGateway` | Adapter | `infrastructure/integrations/meta/gateway.py` | Validate/map responses |
| `ListAdAccounts` | Use case | `application/meta/list_ad_accounts.py` | Owned account discovery |
| `GetCampaignInsights` | Use case | `application/meta/get_campaign_insights.py` | Authorized account/period read |

`TokenVault` in P07 stores/revokes. `CredentialResolver` here reads usable token material. They are related ports with different responsibilities; implementing one does not automatically implement the other.

## 10. Database Changes

No database changes were introduced in this phase. Reads reuse P07 connection metadata. Direct insights returned by P08 are not durable performance snapshots; P15 later introduces observation storage and deduplication.

## 11. API Changes

| Endpoint | Permission | Input | Result |
| --- | --- | --- | --- |
| `GET /meta/connections/ad-accounts` | `ads.read` | Bearer identity | 200 array: external account ID, name, currency, active flag |
| `GET /meta/connections/ad-accounts/{external_account_id}/campaigns/{external_campaign_id}/insights` | `ads.read` | Path IDs, `date_start`, `date_end` | 200: IDs, dates, spend centimes, impressions, clicks |

Wrong HTTP date syntax is 422. A reversed parsed range is application validation failure. Missing identity is 401; insufficient API permission or denied provider credential is 403; inaccessible account/resource is 404. Missing gateway composition is 503. Provider malformed output is 502; timeout is 504; rate limit is 429.

No Meta write endpoint was introduced in P08.

## 12. Security Considerations

The use case first establishes ownership of the connection/reference and access to the requested account. The adapter does not accept raw token input from the frontend or LLM. A resolver failure prevents HTTP transport. Response shape and identity checks prevent accidental cross-account results from being accepted.

The provider endpoint is a trusted deployment setting; sellers cannot supply it through the API. Redirect denial and credential-free origins reduce accidental leakage, but deployment still needs appropriate network restrictions and TLS. Tool names remain private fixed adapter constants. This chapter intentionally shows a synthetic transport example, never a real token.

## 13. Error Handling

| Failure | Expected Behavior | Why |
| --- | --- | --- |
| Resolver fails/returns empty | `FORBIDDEN`, no provider request | Credential unavailable/unusable |
| Provider 401/403 | `FORBIDDEN` | Authenticated platform access does not grant provider access |
| Provider 404 or undiscovered account | `RESOURCE_NOT_FOUND` | No accessible resource |
| Timeout after bounded read attempts | `UPSTREAM_TIMEOUT` | Preserve failure type |
| Connection error/5xx exhausted | `DEPENDENCY_UNAVAILABLE` | Controlled temporary failure |
| 429 without permitted bounded retry | `RATE_LIMITED` | Respect upstream quota |
| Nonobject JSON, schema mismatch, wrong IDs/dates | `UPSTREAM_INVALID_RESPONSE` | Invalid external evidence must not become facts |

The path is transport failure -> `ApplicationError` -> shared HTTP envelope. Raw provider response bodies and transport exception text do not become public errors.

## 14. Testing Strategy

Unit mapping tests prove account conversion and rejection of inaccessible account references. Contract tests inspect fixed tool names, authorization-header placement, disabled redirects, bounded attempts, response shape and error translation. API tests exercise 401/403, seller context, date parsing and accessible account/insight responses.

For example, `test_allowlisted_accounts_read_uses_fixed_transport_shape` proves what is actually sent, while `test_expired_or_unresolvable_credential_never_reaches_transport` proves a failure happens before any request. `test_rate_limit_hint_above_timeout_fails_without_retry` prevents an unbounded provider delay.

Mock HTTP transport is appropriate for provider contracts. It does not prove a live provider deployment supports the synthetic contract. P07 database tests remain relevant regressions for ownership metadata.

## 15. Commands Used

```bash
uv run --locked pytest -q tests/unit/meta/test_gateway_mapping.py
uv run --locked pytest -q tests/contract/meta/test_meta_gateway_contract.py tests/api/test_meta_ad_accounts.py
uv run --locked ruff check .
uv run --locked mypy src tests
```

See the walkthrough for Docker services and migrations. Do not use a nonexistent `compose.yaml` or the global Python environment.

## 16. How to Test It Manually

After [local setup](MANUAL_WALKTHROUGH.md), try account discovery:

```bash
curl -i -H "Authorization: Bearer $TOKEN" "$BASE/meta/connections/ad-accounts"
```

A configured usable connection/gateway is required. A stock local app can correctly return 503 because `create_app` does not automatically install a provider gateway. To test real reads, the deployment entrypoint must assign `app.state.meta_ads_gateway` using a bounded client and protected resolver.

With synthetic/sandbox account and campaign IDs from that environment:

```bash
curl -i -G -H "Authorization: Bearer $TOKEN" \
  "$BASE/meta/connections/ad-accounts/$AD_ACCOUNT_ID/campaigns/$EXTERNAL_CAMPAIGN_ID/insights" \
  --data-urlencode 'date_start=2026-10-01' \
  --data-urlencode 'date_end=2026-10-01'
```

Inspect IDs/dates/centime counts; repeat with an account outside this seller's discovered set and expect scoped 404. Repeat with malformed date syntax and expect canonical validation. No operation here activates a campaign.

## 17. Design Decisions

**Typed gateway:** isolates application intent from transport. Calling MCP directly from every route would duplicate ownership, validation and error handling.

**Read-first integration:** establishes credential resolution and response contracts before adding financially sensitive writes. A generic arbitrary-tool wrapper would expose more authority than the application requires.

**Explicit response mapping:** preserves a small internal model. Returning upstream JSON would couple API consumers to provider changes and risk excess data exposure.

**Bounded rather than indefinite read retries:** limits latency and traffic. The current simple read loop does not implement a comprehensive provider adaptive quota scheduler; P15 adds distributed request budgeting for sync.

## 18. What I Should Learn From This Phase

- [ ] Draw the use case -> gateway -> client -> provider boundary.
- [ ] Explain why the use case must authorize the credential reference.
- [ ] Distinguish schema correctness from response identity correctness.
- [ ] Explain safe read retries and bounded rate-limit hints.
- [ ] Distinguish a storage vault from a credential resolver.
- [ ] Explain what contract tests do and do not prove about live Meta.

## 19. Interview Questions From This Phase

**Q: Why not return raw provider JSON?** A small typed model limits coupling and validates untrusted external evidence.

**Q: Is HTTP 200 enough?** No; the response must satisfy schema and identity/date constraints.

**Q: Who authorizes seller-to-credential access?** Application use cases and seller-scoped connection queries.

**Q: Can an LLM choose a tool name here?** No public application method accepts arbitrary tool names.

**Q: Why retry an insights read but not a creation timeout?** Repeating a read does not create another campaign; a timed-out write may already have succeeded.

**Q: Does P08 persist observations?** No; P15 introduces snapshots.

## 20. Common Mistakes

Accepting the right-looking campaign ID without matching account/date creates misleading evidence. Sending a token in tool arguments risks exposing it to logs and intermediate systems. Treating the gateway's seller parameter as a built-in authorization check misses the actual caller-owned scope boundary. Giving callers a generic `call_tool(name, args)` breaks the allowlist.

## 21. Debugging Guide

**Problem:** read returns 503. **Cause:** missing gateway/endpoint or exhausted transient attempts. **Diagnose:** distinguish composition failure from safe provider outcome metrics. **Fix:** install the correct gateway/resolver or restore the upstream service.

**Problem:** 403 with a valid Maroc Affiliate JWT. **Cause:** missing API permission or unusable Meta credentials. **Diagnose:** inspect permission checks and provider outcome without printing tokens. **Fix:** grant the appropriate platform permission or reconnect provider credentials.

**Problem:** provider returns 200 but API returns 502. **Cause:** schema or identity/date mismatch. **Diagnose:** use sanitized contract fixtures and adapter tests. **Fix:** align the deployed MCP response with the expected contract.

## 22. Connection to Previous Phases

P07 supplies owned connection references. P04 supplies caller permissions/seller context. P06 established the typed adapter pattern and authoritative internal facts. P02 supplies safe errors/configuration/logging. P08 applies those patterns to advertising reads.

## 23. Preparation for the Next Phase

P09 can validate a selected active account link together with product/creative ownership. P12 extends the same typed boundary with an explicitly authorized paused write. P15 reuses insight records for durable observations while controlling distributed traffic.

## 24. Final Phase Summary

### In one sentence

P08 translates authorized Meta reads into validated internal records through a fixed gateway contract.

### Before this phase

The service had local connection metadata but no provider read boundary.

### After this phase

Account discovery and insight reads are available when a deployment composes the gateway and resolver.

### Most important engineering lesson

External data becomes trustworthy only after access, schema and requested-resource checks all succeed.
