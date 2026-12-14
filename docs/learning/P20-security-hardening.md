# P20 — HTTP Security Hardening and Supply Chain Checks

## 1. What We Built

P20 adds admission around the existing application: bounded HTTP bodies,
explicit browser origins, verified seller/principal Redis quotas, safe API
headers, a shared Content Hub media-reference policy and repeatable dependency
and secret checks. These controls supplement the existing ownership, exact
approval, idempotency, reconciliation, daily AI cost and audited write barriers.

The new HTTP byte ceiling has **no invented default**. Its initial owner value
is pending; tests use synthetic configuration. Unset cap fails startup, empty
CORS denies browser Origin requests and missing Redis denies authenticated work.
These are deliberate safe states, not reasons to disable controls.

## 2. Objectives of This Phase

| Objective | Mechanism | Benefit |
|---|---|---|
| Distributed admission | Atomic seller and seller/principal Redis counters | Multiple instances/users share capacity |
| AI abuse control | Additional shared allowance for generation, diagnosis and messages | Expensive requests use the approved stricter rate |
| Browser boundary | Exact origins, no CORS credentials, bearer-only identity | Browser access never supplies authority |
| Bounded transport | Declared and actual byte checks before JSON | Huge/chunked input cannot reach business processing |
| Safe responses | Security headers on success and errors, including outer 500s | Controlled cache/render/referrer behavior |
| Consistent media policy | One pure HTTPS exact-host validator | Adapters cannot drift into different checks |
| Supply chain gate | Locked scanner group and reviewed hash baseline | New candidates/advisories fail review |

## 3. Files Created

Paths below are relative to the repository root. Abbreviated security modules
belong under `src/marketing_ai/security/`.

| File | Responsibility and dependencies | Caller / tests |
|---|---|---|
| `security/__init__.py` | Import-only package, no configuration/network I/O | Composition |
| `security/rate_limit.py` | Typed port, Redis script, bounded failure mapping, fixed-label metrics; core errors/Redis/Prometheus | Identity dependency; rate and real Redis tests |
| `security/headers.py` | ASGI body/origin admission, CORS vocabulary and API headers; Starlette/presentation errors | Main; header/browser tests |
| `security/ssrf.py` | Pure canonical DNS/media validation; standard library only | Config/Content Hub; SSRF and P06 contracts |
| `scripts/security_check.py` | Developer/CI scanner gate, JSON and subprocess/temp-file handling | Documented command; fingerprint test and executed checks |
| `.secrets.baseline` | Hash-only reviewed synthetic candidates; no plaintext | Secret gate |
| `docs/security/threat-model.md` | Assets, boundaries, attacks, evidence and residual responsibilities | Developers/reviewers |
| `docs/security/security-controls.md` | Configuration, operational failure behavior and commands | Operators |
| `tests/security/test_rate_limits.py` | Replies/outages, classification, sensitive routes, concurrency and default HTTP Redis composition | Default/container suites |
| `tests/security/test_headers.py` | Success/error headers, byte boundaries, chunks and false lengths | Default suite |
| `tests/security/test_cors_csrf.py` | Allow/deny, preflight, cookie denial and production settings | Default suite |
| `tests/security/test_ssrf.py` | Host/URL attacks and canonical adapter translation | Default suite |
| `tests/security/test_secret_redaction.py` | Sensitive canaries in all allowed events/unknown records/exceptions | Default suite |
| `tests/security/test_scan_gate.py` | Candidate-specific baseline, never whole-file exemption | Default suite |
| `tests/security/conftest.py` | Disposable Redis, random loopback port, bounded readiness and cleanup | Container suite |
| `tests/support/rate_limit.py` | Explicit quota-preserving admission double; no runtime selection | Isolated HTTP and SQL tests |
| `docs/architecture/p20-validation.md` | Executed evidence and applicability review | Phase review |

## 4. Files Modified

`main.py` owns Redis/client lifetime and installs the middleware. Its optional
typed limiter port is trusted composition, not an HTTP option or environment
bypass. `api/dependencies.py` verifies bearer before selecting keys, rejects
duplicate Authorization and records completed admission once per request.
`api/error_handlers.py` decorates outer framework errors that cannot pass back
through user middleware. `api/v1/campaigns.py` replaces the old no-op with proof
of common admission; injected action limits remain additional restrictions.

`core/config.py` validates the required byte cap, JSON origin allowlist and
canonical media hosts. `core/logging.py` admits two fixed denial/outage events.
Content Hub's schema reuses the pure media policy and translates errors safely.
`pyproject.toml`/`uv.lock` add a separate security group excluded from runtime.
The environment template, binding constants and Compose expose centralized
operational settings without selecting an unapproved body value.

Test fixtures and two SQL HTTP-composition tests use explicit admission ports;
their actual database behavior stays real. README, learning navigation and the
manual walkthrough reflect P20 and required deployment configuration.

## 5. Architecture Explanation

```mermaid
sequenceDiagram
  participant Client
  participant Context as Request context
  participant HTTP as Origin and body admission
  participant Identity as Verified bearer dependency
  participant Redis
  participant App as Authorized application
  participant SQL as PostgreSQL
  Client->>Context: HTTP request
  Context->>HTTP: Canonical request/correlation UUIDs
  HTTP->>Identity: Allowed origin and bounded body
  Identity->>Identity: Verify signed identity
  Identity->>Redis: Atomic seller/principal admission
  Redis-->>Identity: Admitted, limited or unavailable
  Identity->>App: Verified principal and seller context
  App->>SQL: Existing owned policy/approval transaction
  SQL-->>App: Durable result
  App-->>Client: Safe response and security headers
```

Context is the outer user middleware so early denials have IDs. Security
admission precedes CORS so simple foreign-origin requests cannot execute a
handler. Allowed preflight is unauthenticated transport permission; it cannot
approve the later endpoint call. Domain/application layers continue receiving
typed principals, commands and ports, never raw bearer tokens.

Redis owns ephemeral admission; PostgreSQL owns permission-related state,
approved payloads, executions, AI reservations and audit. Workers retain their
separate provider quotas and SQL controls. HTTP admission does not become a
background provider quota or financial policy.

## 6. Request / Data Flow

1. Normalize safe request/correlation IDs or generate replacements.
2. Validate Origin multiplicity/allowlist, length grammar and compression.
3. Count actual chunks into a bounded buffer before parsing; stop on disconnect.
4. Resolve the route template and verify the bearer through existing identity.
5. Check two ordinary or four AI capacities in one Redis script.
6. Run existing RBAC, seller ownership and application policy/transaction work.
7. Stream the controlled response through security and request-ID headers.

A replay consumes HTTP capacity because it consumes resources; PostgreSQL
idempotency separately prevents duplicate logical work. A Redis timeout might
consume ephemeral quota, but does not imply any campaign was dispatched. Quota
admission never waives exact approval, stock, budget or SQL emergency control.

## 7. Theory You Need to Understand

**Rate limiting** bounds requests in a time window. Seller-wide capacity prevents
user rotation from multiplying a seller's allowance. Seller/principal keys make
the actor boundary explicit. IPs/request IDs are not trusted tenant identities.

**Atomicity** means all checks and increments occur as one Redis operation.
Separate GET/INCR calls race under concurrency; a Python lock protects one
process only. The script rejects before incrementing any counter at capacity.

Redis script atomicity means another client cannot interleave operations; it
does **not** mean failed scripts roll back earlier writes. A string such as `1.5`
is a Lua number but is not a Redis integer counter. If INCR rejects the last
bucket after incrementing the first three, those three increments remain. Check
every stored counter's canonical integer grammar before starting writes. Reject
negative counters too: accepting `-1` would silently grant extra allowance.

**Fixed versus sliding windows:** Redis UTC calendar minutes expire at the next
minute. Adjacent windows permit a boundary burst. A sliding window or token
bucket would require different traffic semantics. Sixty seconds is a minute's
unit conversion, not an invented business cadence.

**Fail closed:** unavailable security coordination denies admission. Redis
failure denies authenticated reads and writes with safe 503; liveness remains
available. A process-local fallback would multiply capacity across instances.
PostgreSQL separately fails closed on financially sensitive authority.

**CORS** governs browser cross-origin response access, not identity or a firewall.
The service also rejects unapproved Origin before execution. A CLI can omit or
spoof Origin and still must verify identity, permission, scope and quotas.

**CSRF** exploits credentials browsers send automatically, usually cookies. This
API has no cookie auth; bearer is explicitly supplied. Introducing cookies
requires fresh CSRF token/session/origin design, not merely enabling CORS
credentials. XSS/token theft remains a separate frontend concern.

**SSRF** makes a server contact an attacker-selected destination. Here the service
validates media metadata but does not download it. An approved DNS string is
insufficient for an actual fetch: DNS can resolve privately or change; redirects
can point elsewhere. Future retrieval must validate/pin public addresses and
revalidate every hop with bounded reads and correct TLS hostname verification.

**Defense in depth:** body bytes, instruction characters, model tokens, daily
spending, ownership, exact approval and write admission protect distinct resources.
Passing one bound never passes the other rules.

**Secret baselines** approve a reviewed candidate fingerprint, not a file. Line
movement preserves the fingerprint; a new candidate in that file fails. Scanner
coverage and advisory databases are incomplete/time-bound; a clean result is
evidence under their rules, not a certification of security.

**Safe logging must also avoid failure:** dropping secrets from normal output is
insufficient if a malformed extra can crash the formatter. Python's logging
error handler may print the original message and arguments to stderr. For example,
testing a dictionary `outcome` for membership in a set raises TypeError because a
dictionary is unhashable. Validate the field's type before its allowed values;
capture both output streams when proving that sensitive arguments stay private.

## 8. Practical Implementation Explanation

`RedisRateLimiter.check` builds fixed key prefixes from verified UUIDs. Redis
TIME determines the calendar bucket, avoiding application clock differences.
The script checks all required counters first, then increments and expires
admitted keys. Stored values must be `0` or canonical positive decimal integers;
signed, padded, fractional and nonnumeric counters fail before writes. A denial
changes none. Only exact integer success/denial replies
are accepted; malformed responses, poisoned counters and dependency exceptions
map to unavailable. A whole-call deadline supplements socket deadlines.

`is_ai_request` recognizes POST templates for proposal generation, campaign
analysis and assistant messages. User text/UUIDs cannot select a category. All
other verified endpoints share ordinary capacity, including approval and Meta
mutation routes. Pause/resume assert the common charge rather than charging twice.

`SecurityMiddleware` handles ASGI messages directly: it checks declared size
without converting an attacker-sized integer, counts actual chunks even without
a length, rejects false lengths/compression, and supplies only the admitted body.
Duplicate compression and ambiguous transfer/length framing are rejected too.
It buffers requests, not responses; SSE retains no-store/no-transform and its
existing buffering control. Ingress must still bound slow clients and headers.

`validate_media_host` checks lowercase canonical DNS labels and rejects literals,
wildcards/local/reserved names. URL validation rejects credentials, fragments,
encoded authorities, backslashes, control/non-ASCII characters, suffix tricks,
unapproved exact hosts, non-HTTPS schemes and nonstandard TLS ports. No DNS or
network call is performed. Content Hub returns the existing safe upstream error.

## 9. Important Classes, Functions, Interfaces, and Schemas

| Symbol | Inputs / output | Ownership |
|---|---|---|
| `RateLimiter` | Verified UUIDs/category → admit or controlled error | Narrow composition port |
| `RedisRateLimiter` | Client, named capacities, explicit deadline | Concrete distributed admission |
| `UnavailableRateLimiter` | Same inputs → dependency unavailable | Missing integration safe state |
| `is_ai_request` | Method/template → category | Fixed route classification |
| `get_authenticated_principal` | Bearer/verifier/limiter → Principal | Verify then admit |
| `SecurityMiddleware` | ASGI messages/cap/origins → admitted request | HTTP admission and response decoration |
| `error_response` | Request and controlled error → JSON | Canonical envelope/outer errors |
| `validate_media_url` / `validate_media_host` | URL/hosts → valid reference | Pure media policy, never fetcher |
| `SafeFormatter` | LogRecord → allowlisted fields | Sensitive content omission |
| Scan `fingerprints` / `main` | Reports → candidate set / process status | Failing developer gate |

## 10. Database Changes

No tables or migrations are added; head remains `0011_audit_notifications`.
Redis counters expire and can be lost on restart without deleting PostgreSQL
approvals, history or AI spending. There is no SQL mirror of minute quotas.
HTTP rate limits and SQL daily AI limits have different semantics: restarting
Redis restores only ephemeral allowance, never daily SQL financial capacity.

## 11. API Changes

No new product routes are added. Protected routes acquire common admission;
generation, analysis and assistant messages add the AI allowance. A safe 429
contains `RATE_LIMITED` and a request UUID; missing/failed Redis gives 503
dependency unavailable. Foreign/invalid browser admission gives 403 before a
handler; bad body transport uses existing canonical 400 vocabulary.

Authentication remains 401, permissions 403, foreign resources 404, stale state
409 and existing schema/application validation 400/422. Origin denial can precede
missing auth because it is the outer boundary. Cookies cannot establish identity.
Responses expose request/correlation and assistant operation headers only to
configured browser origins. No caller can select seller scope or rate keys.

## 12. Security Considerations

The [threat model](../security/threat-model.md) maps concrete attempts to their
first rejecting boundary. A valid token can lack permission; an allowed frontend
can submit invalid text; a quota-admitted mutation can fail ownership, approval
or the SQL write barrier. The LLM never gains authority through admission.

Frontend HTML CSP, escaping and token storage belong to the frontend. Ingress
owns TLS/HSTS/trusted proxies, header sizes and slow-client/concurrency controls.
Configured internal service origins are trusted deployment inputs and may be
private; untrusted media references never select them. No DNS-safe downloader
claim is made for this metadata-only service.

## 13. Error Handling

| Failure | Visible result | Safe state |
|---|---|---|
| Missing/invalid body cap | Nonsecret startup failure | No serving |
| Forbidden/duplicate Origin | Canonical 403 and request UUID | No handler |
| Oversized chunks/false length/compression | Canonical 400 | No parsing/application work |
| Invalid/duplicate bearer | Canonical 401 | No trusted quota charge |
| Exhausted allowance | Canonical 429 | Denied counters unchanged; no handler |
| Redis timeout/outage/corruption | Canonical 503 | Authenticated admission closed; liveness available |
| Cancellation after Redis send | Cancellation propagates | Capacity may be consumed; no external outcome inference |
| Unsafe media metadata | Canonical 502 | No unsafe reference and no media fetch |
| Unexpected handler error | Generic 500 and safe headers | Existing transaction cleanup; no raw exception |
| Scanner failure/new candidate/advisory | Nonzero gate | No false clean-audit or automatic baseline update |

## 14. Testing Strategy

Tests exercise actual boundaries rather than middleware presence. Body cases use
below/at/above the configured cap, chunked Unicode bytes and false/duplicate/huge
lengths. Browser tests exercise exact allow/deny, null/suffix origins, cookie-only
attempts, canonical preflight and production HTTPS settings. Logging canaries
cover allowed events, extras, messages, arguments and exceptions.
The testing checkpoint also supplies dictionary/list outcomes for assistant,
performance and commerce events in both output formats, with logging's error
fallback enabled and stderr captured. These 12 cases reproduced a disclosure
before the type guards and prove it no longer occurs.

Real Redis proves concurrent cross-user seller capacity, unrelated seller
isolation, AI versus ordinary budgets, expiry and corrupt counter denial. A real
HTTP test uses default lifespan/client composition and signed identity without
an injected limiter. Typed-port tests prove timeout, failure and malformed reply
translation. Existing tenant/IDOR, approval, tool/prompt injection, transaction,
audit, image and workflow regressions remain required.

Five additional real Redis cases seed all four AI admission buckets, then poison
the final bucket with `-1`, `00`, `+1`, `1.5` or nonnumeric text. They assert safe
dependency failure and compare all bucket values before and after. Four cases
failed before the grammar check: one granted allowance and three partially
charged other buckets. All five pass after the focused fix. This checks Redis
behavior directly rather than mocking the script's expected result.

Disposable PostgreSQL/Redis resources never reset user volumes or publish a real
campaign. Exact counts and applicability are recorded in [P20 validation](../architecture/p20-validation.md).

## 15. Commands Used

Use project tools through uv from the repository root:

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest -q
uv run --locked pytest -q -m database
uv run --locked pytest -q -m container
uv run --locked pytest -q tests/security tests/ai_evals
uv run --locked --group security python scripts/security_check.py
```

Docker is needed for the explicit database/container selections; advisory network
access for dependency checks. Plain global pytest/mypy may use another Python.
The separate locked security group stays out of the production image.

## 16. How to Test It Manually

Select the body cap through centralized configuration first; no numeric example
silently becomes policy. Secrets remain in ignored configuration/deployment
injection. Define the Docker helper and supply the approved cap if absent:

```bash
cd ~/Documents/marketing_ai
read -r -p 'Owner-approved MAX_REQUEST_BODY_BYTES: ' MAX_REQUEST_BODY_BYTES
export MAX_REQUEST_BODY_BYTES
dc() {
  docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app "$@"
}
dc up -d --build --wait postgres redis app
dc exec -T app alembic upgrade head
curl -i http://127.0.0.1:8000/health/live
curl -i http://127.0.0.1:8000/health/ready
```

The development overlay keeps password-free PostgreSQL in Docker. It supplies
demonstration identities, not real commerce/Meta/LLM composition. Do not remove
volumes. Expect health checks 200 and inspect security/request-ID headers.

With an empty CORS allowlist, browser Origin requests deliberately fail:

```bash
curl -i -H 'Origin: https://unapproved.example' http://127.0.0.1:8000/health/live
curl -i -X OPTIONS \
  -H 'Origin: https://unapproved.example' \
  -H 'Access-Control-Request-Method: POST' \
  http://127.0.0.1:8000/api/v1/campaign-proposals
```

Expect canonical 403 with a request UUID, no allow-origin header. For your
frontend, configure exact origins as a JSON array and recreate app. Shared
environments require HTTPS; a wildcard is never accepted.

Generate a token **only inside the local demonstration container**. It reads the
actual configured identity values and does not print the signing secret. This
is not a production IdP workflow:

```bash
TOKEN="$(dc exec -T app python - <<'PY'
import base64, hashlib, hmac, json, os, time
def encode(value):
    return base64.urlsafe_b64encode(json.dumps(value, separators=(',', ':')).encode()).rstrip(b'=').decode()
header = encode({'alg': 'HS256', 'typ': 'JWT'})
claims = encode({
    'iss': os.environ['IDENTITY_JWT_ISSUER'],
    'aud': os.environ['IDENTITY_JWT_AUDIENCE'],
    'sub': '11111111-1111-4111-8111-111111111111',
    'seller_id': '22222222-2222-4222-8222-222222222222',
    'roles': ['ads_admin'], 'permissions': [], 'exp': int(time.time()) + 3600,
})
signature = base64.urlsafe_b64encode(hmac.new(
    os.environ['IDENTITY_JWT_HS256_SECRET'].encode(),
    f'{header}.{claims}'.encode(), hashlib.sha256,
).digest()).rstrip(b'=').decode()
print(f'{header}.{claims}.{signature}')
PY
)"
curl -i -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/meta/connections
curl -i --cookie "session=$TOKEN" http://127.0.0.1:8000/meta/connections
```

The bearer list should return owned rows or `[]`; cookie-only should be 401.
Neither proves live Meta/AI composition. This list capability uses PostgreSQL.

Exercise rate limiting locally only, away from a minute boundary. This consumes
the demonstration seller's allowance, including the earlier bearer request:

```bash
CAPACITY="$(dc exec -T app python -c 'import os; print(os.environ["RATE_LIMIT_AUTHENTICATED_PER_MINUTE"])')"
for ((attempt=1; attempt<=CAPACITY+1; attempt++)); do
  curl -s -o /tmp/marketing-ai-rate-response.json -w '%{http_code}\n' \
    -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/meta/connections
done
cat /tmp/marketing-ai-rate-response.json
```

Expect eventual canonical 429. A minute boundary can reset capacity before the
loop ends. Do not delete production counters; wait for expiry. A local token for
a different **seller** should remain admitted. Changing only user/request ID
cannot reset the seller-wide allowance. Automated Redis tests cover this without
relying on manual timing.

Check dependency failure against the local stack with no active worker work:

```bash
dc stop redis
curl -i -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/meta/connections
curl -i http://127.0.0.1:8000/health/live
curl -i http://127.0.0.1:8000/health/ready
dc up -d --wait redis
```

Expect authenticated 503, live 200 and ready 503 during outage. Restart loses
Redis's ephemeral counters but not SQL history/approvals. Do not use `down -v`.

Check the actual body ceiling with an oversized chunked request. This creates a
temporary nonsecret payload from the configured cap, not a copied numeric limit:

```bash
CAP="$(dc exec -T app python -c 'import os; print(os.environ["MAX_REQUEST_BODY_BYTES"])')"
uv run --locked python - "$CAP" <<'PY' > /tmp/marketing-ai-oversized-body.txt
import sys
sys.stdout.write('x' * (int(sys.argv[1]) + 1))
PY
curl -i -X POST -H 'Transfer-Encoding: chunked' \
  --data-binary @/tmp/marketing-ai-oversized-body.txt \
  http://127.0.0.1:8000/api/v1/campaign-proposals
```

Expect canonical 400 before authentication/handler work. Use existing P09/P10/P18
fixtures to exercise instruction character limits separately; a byte or malformed
JSON failure does not prove those policies. Run the scanner gate from section 15.

## 17. Design Decisions

Existing named capacities cover ordinary and AI traffic; there is no invented
approval or mutation-specific numeric ceiling. Global verified admission covers
creation/approval/Meta mutation along with reads. AI applies the existing stricter
quota on top. Atomic Redis replaces racy counters/process-local locks.

Fixed minutes give bounded ephemeral state and understandable expiry, with an
explicit boundary burst. All authenticated admission closes on dependency failure
so a failed limiter never becomes unlimited traffic. PostgreSQL daily AI budgets
and exact approvals remain independent authorities.

Pure ASGI preserves SSE output while bounding input. Metadata-only URL validation
avoids introducing an unrequested downloader with unreviewed networking behavior.
Separate locked scanners stay out of runtime. Reviewed fingerprints avoid whole
test-file exemptions that could hide real secrets among synthetic canaries.

## 18. What I Should Learn From This Phase

- Identify the first boundary that rejects an oversized chunk.
- Explain why unsigned headers cannot choose seller quota scope.
- Describe two ordinary versus four AI counters and atomic admission.
- Explain user rotation, fixed-minute bursts and Redis restart semantics.
- Distinguish browser Origin permission from identity/RBAC/ownership.
- Explain bearer-only CSRF assumptions and when cookie auth changes them.
- Assign API, frontend and ingress security responsibilities correctly.
- Explain why a DNS string does not prove safe network retrieval.
- Trace admitted traffic into SQL policy/approval/write-control rejection.
- Show that a new candidate in a reviewed source file still fails scanning.
- Separate isolated gate evidence from live staging acceptance.

## 19. Interview Questions From This Phase

1. **Why Redis rather than process memory?** Multiple processes would each grant
   capacity. One Redis script coordinates admission; SQL owns durable business facts.
2. **Why seller and principal?** All users share seller allowance, while actor
   scope is explicit. Both come from verified claims; user rotation grants no extra seller capacity.
3. **What prevents concurrent over-admission?** The fixed script checks every
   counter before incrementing any within one atomic operation.
4. **Is this a rolling minute?** No, a Redis UTC calendar minute. Adjacent windows
   can burst, a limitation documented rather than hidden.
5. **What if a timeout happens after Redis executes?** The request fails safely
   and capacity may be consumed. It provides no evidence of external dispatch.
6. **Does allowed CORS authorize a seller?** No. Identity, quotas, permissions,
   tenant scope and business policies still apply.
7. **Why no CSRF token currently?** There is no cookie authentication. Introducing
   ambient cookie sessions requires a new CSRF/session design.
8. **Why byte and character limits?** They protect transport memory and seller
   instruction length separately; neither exactly measures model tokens.
9. **Why is hostname approval insufficient for downloads?** DNS can resolve
   privately/change; redirects can escape. Validate/pin addresses and each hop.
10. **Why apply headers in the outer error handler?** Unexpected errors escape
    user middleware; the outer framework response cannot rely on its header wrapper.
11. **Why a hash baseline rather than exclude tests?** Only a reviewed candidate
    is exempted. New secrets in the same file still fail; no plaintext report is committed.
12. **Does zero known advisory certify production?** No. It is time-bound database
    evidence, not proof of provenance, infrastructure, authorization or live provider behavior.

## 20. Common Mistakes

Do not enable wildcard CORS, casually add cookie auth/credentials, use request IDs
as quota keys, copy business limits into middleware or replace failed Redis with
unlimited in-process admission. Do not rotate identities to avoid a limit or log
rejected URLs/tokens/prompts to investigate safe errors.

Do not apply public-media policy to trusted internal commerce origins or claim
DNS protection for a metadata-only validator. Never blindly regenerate a secret
baseline, weaken an assertion or delete failing tests for a green gate.
Do not assume a Lua error rolls back counters, accept negative quota counts, or
test secret redaction only through the formatter's successful output path.

## 21. Debugging Guide

| Symptom | Inspect | Safe response |
|---|---|---|
| Body-cap startup error | Central config/Compose environment | Supply a positive approved value |
| Browser 403 but curl works | Exact Origin and JSON allowlist | Configure intended origin; keep auth |
| Preflight 403 | Requested methods/headers | Use approved vocabulary |
| Every protected route 503 | Redis settings/readiness/safe event | Restore protected Redis; no no-op fallback |
| Unexpected admission 503 with Redis reachable | Isolated counter type/grammar and expiry | Diagnose corruption; keep denial and avoid dumping Redis credentials |
| Logging fallback traceback on stderr | Types of controlled extras such as outcome | Omit invalid extras before membership checks; never log raw arguments |
| AI 429 but lists work | AI vs ordinary quota | Wait for next minute; SQL daily budget may remain exhausted |
| Action admission error | Trusted principal/common dependency | Preserve common identity admission |
| Media schema 502 | URL grammar/approved hosts locally | Correct metadata without logging signed URLs |
| Unexpected 500 | Request ID/safe lifecycle/audit | Diagnose component; never return exception text |
| New secret candidate | Its source and fingerprint | Remove/rotate real secret or review documented synthetic candidate |
| Audit timeout/network failure | Advisory/scanner/export availability | Restore and rerun; never call it clean |

## 22. Connection to Previous Phases

P02 supplies typed configuration, correlated safe errors and allowlisted logs.
P04 supplies verified identity/tenant scope. P06 supplies creative metadata, now
using the shared URL policy. P09/P10 bound instructions and model output. P11–P13
retain exact approval, durable execution and reconciliation. P14 action admission
now enforces the shared HTTP charge. P15 supplies bounded Redis clients and
separate worker/provider coordination. P17/P18 retain persistent AI reservations
and typed advisory intents. P19 still gates admitted mutations through durable
audit and global SQL write control.

## 23. Preparation for the Next Phase

P21 can consume fixed-label admission metrics and controlled events for tracing
and alerts. Tokens, prompts, signed URL queries and user IDs must not become
metric labels. P20 adds no public metrics endpoint, Sentry or tracing pipeline.

Deployment still needs the body-cap decision, protected Redis, frontend origins,
ingress controls and actual trusted IdP/commerce/vault/Meta/LLM composition. Future
media retrieval would need its own network controls and approved byte/time/hop
bounds. Reading future requirements does not implement those features.

## 24. Final Phase Summary

The existing workflows now have bounded transport, explicit browser admission,
distributed verified quotas, protected API responses, one media-reference policy
and repeatable supply chain gates. Financial/AI authority remains in the earlier
typed policies and SQL workflows. Assess implementation through recorded gates,
and assess each deployment through its actual configuration and live acceptance.
