# P20 security controls and operating checks

## Admission order and limits

Request context establishes canonical request/correlation UUIDs. Security
middleware rejects disallowed/duplicate browser origins, malformed lengths,
oversized actual bodies and compressed input before the route runs. Allowed
preflight uses explicit methods/headers; disallowed preflight returns the safe
canonical forbidden envelope. ASGI handling buffers at most the configured body
ceiling and streams responses, including SSE.

Identity verification precedes rate keys. The resolved route template identifies
AI generation, campaign analysis and assistant message requests. Every verified
request consumes both the authenticated seller bucket and seller/principal
bucket using `RATE_LIMIT_AUTHENTICATED_PER_MINUTE`; AI requests additionally
consume both AI buckets using `RATE_LIMIT_AI_ENDPOINTS_PER_MINUTE`. IDs come from
verified claims, never a seller header, body, query or correlation ID. A seller's
quota is shared across users and endpoints. Another seller is independent.

One Redis Lua script uses Redis TIME, checks all capacities, increments all
admitted buckets and sets expiry to the end of the UTC calendar minute. Rejected
requests increment none. This is a fixed minute, so a boundary burst can reach
two windows' allowance. Configured socket and whole-operation deadlines bound
Redis waits. Cancellation propagates; a sent command may consume ephemeral quota.

Stored counters must be canonical nonnegative decimal integers (`0` or an
unprefixed positive integer). Negative, padded, signed, fractional or nonnumeric
values fail before any increment. Lua execution isolates the script from other
clients but does not roll back writes on errors; validating before writes avoids
partial quota consumption when a later counter is malformed.

Missing/unavailable Redis, corrupt counters, timeout or malformed replies return
`DEPENDENCY_UNAVAILABLE` (503) before any authenticated handler. Capacity returns
`RATE_LIMITED` (429) with a request ID. All authenticated reads also fail closed;
there is no silent in-memory production fallback. Liveness needs no limiter.
Replays still consume HTTP capacity; durable idempotency remains in PostgreSQL.
The P14 action hook checks common admission rather than charging pause/resume
twice. Trusted deployments may add a stricter action hook, never remove common
admission. Worker/provider quotas remain separate from HTTP admission.

## Central configuration

Duplicate compression headers, unsupported transfer encodings and simultaneous
Content-Length/Transfer-Encoding are rejected as ambiguous framing. Duplicate
Origin cannot reflect the first value in a denied response.

| Setting | Contract |
|---|---|
| `MAX_REQUEST_BODY_BYTES` | Required positive byte ceiling, no default; unset/invalid fails startup. Owner deployment value is pending |
| `CORS_ALLOW_ORIGINS` | JSON array of exact origins; default empty. No wildcard, credentials, path, query or fragment; HTTPS in shared environments |
| `CONTENT_HUB_APPROVED_STORAGE_HOSTS` | Exact lowercase canonical DNS names; reject IPs, wildcard/local/reserved names and ambiguous authorities |
| `REDIS_URL` | Required for actual authenticated admission; shared environments require protected TLS/ACL URL |
| `REDIS_SOCKET_TIMEOUT_SECONDS` | Required explicit positive client and whole-admission deadline with Redis integration |
| Existing text/token/cost limits | Kept in the centralized settings and P09/P10/P17/P18 application policies |

Body overflow, bad length and compressed input use the existing canonical
`INVALID_REQUEST` (400) vocabulary. P20 does not invent a second error schema.
JSON schema and text constraints retain existing 400/422 conventions. Byte
limits and character/token limits protect different resources. Seller text above
`MAX_SELLER_INSTRUCTION_CHARS` is rejected without silent truncation; token and
cost policies remain independently authoritative.

## Browser authentication and response headers

The API authenticates only `Authorization: Bearer ...`. Cookies cannot establish
identity or permission. An untrusted browser cannot set a valid bearer header
without obtaining a token; CORS preflight/origin denial additionally blocks
foreign browser origins. Allowed Origin does not grant permission. Requests
without Origin, such as CLI clients, still require verified identity and quotas.
There is no cookie CSRF token mechanism because the API has no cookie session.
Before introducing cookies, design and test CSRF tokens, cookie attributes,
origin checks and logout/session lifecycle rather than enabling CORS credentials.

API success and error responses, including outer 500 responses, carry nosniff,
frame denial, no-referrer, no-store and disabled camera/microphone/geolocation.
SSE additionally retains no-transform and its existing buffering control.
Allowed browser origins can read request/correlation and assistant operation
headers. API headers do not substitute for frontend HTML CSP, escaping, safe
token storage, dependency policy or ingress HSTS/TLS/slow-client controls.

## SSRF and outbound traffic

`security/ssrf.py` is the only media-reference policy. Content Hub translates its
safe failure into `UPSTREAM_INVALID_RESPONSE` (502). URLs must use HTTPS, an exact
approved DNS host and the standard TLS port. Reject literals, local hostnames,
userinfo, fragments, backslashes, control/non-ASCII characters, percent-encoded
authority, alternate ports and suffix/trailing-dot tricks. Signed query strings
may remain in a reference but never enter logs.

This service reads creative **metadata**, never fetches the media URL. It does not
claim DNS pinning or redirect enforcement for a downloader that does not exist.
Any future fetcher must use this validator plus resolve/revalidate each hop,
reject nonpublic IPv4/IPv6 including mapped forms, connect only to validated
addresses with correct TLS hostname verification, disable implicit proxies and
automatic redirects, and use separately approved byte/time/hop ceilings.
Configured internal commerce/MCP origins are deployment inputs, not seller media
destinations; do not apply a public-media policy that breaks authorized internal
service connections.

## Dependency and secret gates

Run from the repository root:

```bash
uv sync --locked --group security
uv run --locked --group security python scripts/security_check.py
```

The gate scans source, docs and tests, including untracked files. It excludes
generated/tool directories and ignored local credential files; it includes
`.env.example`. `.secrets.baseline` stores detector metadata and fingerprints,
never plaintext. Its 17 reviewed initial candidates are example URL credentials,
local Docker-only identity/DB values, safe-error/connection/vault canaries and
intentionally malicious SSRF/CORS fixtures. Each has been reviewed as synthetic;
no source/test file is blanket exempted. Moving a line preserves its fingerprint;
another candidate in the same file fails. Missing/unreviewed baseline entries,
scanner failures, audit skips and timeouts fail the gate. Do not automatically
update the baseline to make a new finding pass.

For an individual new candidate, inspect it locally, remove/rotate real secrets,
or document its synthetic purpose before an explicit baseline review. Use the
scanner's interactive audit command when appropriate:

```bash
uv run --locked --group security detect-secrets audit .secrets.baseline
```

The script exports every locked dependency group with hashes and audits it,
including development/scanning tools. It reports controlled package/advisory
identifiers. Advisory-network failure is not a clean audit. Keep `uv.lock`, review
updates, run this command in CI before release and inspect image/OS and Git history
with the appropriate later deployment/security tooling. Do not infer provenance,
zero-day protection or a production certification from zero known advisories.

## Logs, metrics and evidence

Only controlled events/fields are formatted. Admission unavailable/limited events
contain request context, never raw Redis errors, tokens, URLs or caller text.
Outcome fields must be strings in the controlled vocabulary. Mapping/list extras
are omitted safely: a formatter exception would otherwise invoke Python's logging
fallback, which can print raw message arguments to stderr. Tests capture both
the intended handler output and that fallback stream.
`http_admission_total{kind,outcome}` and `http_admission_seconds{kind}` have fixed
labels for request category/outcome, no seller/user/path/key labels. The existing
Prometheus registry holds them; P20 adds no public metrics endpoint. Sensitive
mutation outcome/audit metrics remain in their existing workflows.

Run all gates explicitly:

```bash
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest -q
uv run --locked pytest -q -m database
uv run --locked pytest -q -m container
```

Container-marked P20 tests use disposable real Redis, verify atomic seller-wide
admission/expiry/corruption and exercise default HTTP lifespan composition. SQL
tests use isolated PostgreSQL; no user volume is reset. Detailed manual checks
and remaining deployment requirements are in the [P20 learning chapter](../learning/P20-security-hardening.md).
