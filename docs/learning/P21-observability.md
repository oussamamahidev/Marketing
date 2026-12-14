# P21 — Tracing, operational metrics, scrubbed errors and actionable alerts

## 1. What We Built

P21 adds explicit OpenTelemetry spans across HTTP, application operations,
LangGraph runs, LlmClient, Meta gateway calls and SQL statements. Logs can join
that work with canonical request/correlation UUIDs and current trace/span IDs.
It also adds aggregate operational metrics, an independently authenticated
scrape endpoint, safe optional Sentry error export, monitoring templates and
human incident response instructions.

Exporters and scraping are optional capabilities with explicit required settings
when enabled. No collector, Sentry project, Grafana or Alertmanager deployment is
created automatically. New alert thresholds remain unapproved: the owner reply
repeated existing constants, so rendering requires supplied values rather than
inventing defaults. Existing business limits and authorization are unchanged.

## 2. Objectives of This Phase

| Objective | Implementation | Why it matters |
|---|---|---|
| Follow one operation | Fixed nested spans with W3C parent context | Find the slow/failing boundary without payload export |
| Measure reliability | HTTP, Meta, provider and task counters/histograms | Distinguish request outcomes from logical business work |
| Observe capacity | Pool gauges and read-only SQL/Redis backlog collection | Diagnose demand, stale recovery and worker queues |
| Keep evidence private | Closed attribute/event schemas and scrubbed Sentry events | No raw prompts, SQL, credentials or customer data |
| Support incidents | Owned alert templates and named runbook sections | Every alarm has meaning and a safe next action |
| Preserve the product | Observability failures are isolated | Collector outage never authorizes or rejects a financial action |

## 3. Files Created

| File | Responsibility and dependencies | Caller/tests |
|---|---|---|
| `core/telemetry.py` | Private SDK composition, narrow ErrorTracker port, controlled spans, exporter scrub boundary; common config/errors/log context and SDKs | Main, application/adapters; propagation/export tests |
| `observability/metrics.py` | Finite labels and safe measurement; Prometheus and stdlib | HTTP/adapters/workers; metric label tests |
| `observability/http.py` | ASGI request observation and authenticated aggregate scrape | Main; HTTP/credential/privacy tests |
| `observability/celery.py` | Task attempt spans, publisher headers and child-owned exporter lifetime | Celery composition; worker propagation/regressions |
| `observability/backlog.py` | Bounded read-only SQL/Redis observations; no state mutation | Main background task; real database/Redis test |
| `observability/alerts.py` | Offline template rendering from validated Settings | Renderer; policy/YAML tests |
| `scripts/render_monitoring.py` | Write generated deployment files, never inline secrets | Operator CLI and rendering checks |
| `monitoring/prometheus.yml`, `monitoring/alerts.yml` | Policy templates with no numeric defaults | Renderer and deployment Prometheus |
| `monitoring/grafana/README.md` | Panels, aggregation and deployment interpretation | Operators; documentation review |
| `docs/runbooks/alert-response.md` | Safe human diagnosis, ownership and recovery evidence | Alert annotations |
| `tests/unit/observability/test_metric_labels.py` | Label, usage, sampling and missing-policy tests | Default suite |
| `tests/integration/observability/*` | Real SDK/HTTP/worker propagation and real SQL/Redis observation | Default/database selections |

All files own evidence or tooling. They do not own tenant lookup, budget approval,
Meta retry authority, seller-facing business state or migration policy.

## 4. Files Modified

`main.py` owns runtime composition, background collector cancellation and exporter
shutdown. `core/config.py` owns optional enablement, typed ratios, protected
secrets, explicit queue/time/cadence settings and cross-field checks. Logs gain
controlled trace/span/operation context while retaining P20 safe formatting.

LlmClient records validated tokens/cost and spans. Meta gateway methods gain spans;
MCP read/mutation transports add only W3C traceparent and canonical correlation
headers. Existing credentials, requests, retry/ambiguity rules and error mapping
are preserved. Selected application methods and both graph run methods gain
decorators. Graph validation records failed structured attempts without output.
Database gains leaf spans and pool gauges; SQL and bind parameters are never
attributes. Celery composition selects the observed task base and publisher hook.

The package/lock add OTel SDK/HTTP exporter, Sentry, YAML and required typing/HTTP
transport dependencies. BUSINESS_CONSTANTS, `.env.example` and Compose document
and pass optional settings. No business entity, permission or migration changes.

## 5. Architecture Explanation

```mermaid
flowchart LR
  H[HTTP or Celery attempt] --> A[Authorized application use case]
  A --> G[Bounded LangGraph]
  G --> L[Structured LLM port]
  A --> M[Meta gateway]
  A --> D[SQL repository]
  H -. fixed spans and metrics .-> T[Private telemetry runtime]
  G -. no state or prompts .-> T
  L -. validated usage .-> T
  M -. controlled outcomes .-> T
  D -. no SQL or parameters .-> T
  T --> S[Scrubbed exporter boundary]
  S --> C[Configured collector or error provider]
  P[Protected Prometheus scrape] --> R[Aggregate registry]
```

The application still coordinates domain policy and repositories. Domain objects
never import an SDK. Common telemetry decorators observe returns/exceptions;
they do not wrap transactions in new commits, retry failures or change results.
Backlog collection is infrastructure observation of authoritative SQL and
ephemeral Redis, outside request handlers.

## 6. Request / Data Flow

1. Request context accepts only canonical UUID request/correlation headers.
2. Telemetry validates one W3C v00 traceparent; duplicated/malformed values start
   a fresh trace. Baggage and vendor tracestate are ignored.
3. The private configured tracer creates `http.request`; security, identity,
   quotas, permissions and tenant scope still run normally.
4. Decorated application work creates a child span. Graph and provider spans
   nest through async context propagation. Meta is a sibling integration operation.
5. SQLAlchemy events create leaf `database.query` spans with timing/outcome only.
6. Operation completion logs carry the current IDs and fixed operation name.
7. The span export boundary reconstructs a safe ReadableSpan, discarding arbitrary
   attributes, events, links, resource metadata and status descriptions.
8. Aggregate metrics record bounded outcomes. Optional Sentry captures controlled
   failures using a closed event schema rather than raw exceptions.
9. Context tokens reset on success, failure and cancellation. Streaming spans end
   when the complete stream ends, not at the first response byte.

Correlation ID connects separate requests/pages/tasks in safe logs; trace ID
connects nested timed operations. Neither identifies an authenticated seller.

## 7. Theory You Need to Understand

**Trace versus span:** a trace is a chain/tree of related work; each span measures
one boundary. Parent span IDs establish nesting. One trace can contain a graph
with repeated provider attempts while the business action remains one proposal.

**Context propagation:** Python ContextVars propagate across awaited async work
and task creation. A broker message is a process boundary, so its headers must
carry traceparent explicitly. Task payloads and credentials are not propagation
context. W3C IDs are protocol fields; their lengths are grammar, not business limits.

**Sampling:** the configured ratio controls export volume locally. A caller's
sampled flag does not force the service to export. A zero sample rate records no
spans, while aggregate metrics and business work still operate independently.

**Counters, gauges, histograms:** counters accumulate events/usage and can reset
on process restart; use rate/increase over the approved window. Gauges show an
observation, not a durable ledger. Histograms measure distributions; aggregate
buckets before calculating quantiles. Never treat missing observations as zero.

**Cardinality:** each distinct label combination creates time series. Seller,
campaign, request, provider model names and error text can grow without bound.
Finite operation/outcome/method/direction/component/task vocabularies permit
useful comparisons without exposing individual seller data.

**Closed scrubbing:** deleting a few known secret keys misses new nested fields.
Rebuilding an event with only approved types/values removes unexpected SDK data,
including stack frames, local variables, breadcrumbs, resource host data and
raw messages. Fixed diagnostic codes trade detailed stack debugging for privacy.

**Observation versus authority:** Prometheus cost is a reported estimate; SQL
reservations/accounting govern seller spending. A recovery gauge describes SQL
state; it never decides whether a Meta mutation can safely be retried.

**Alerts versus SLOs:** an operational threshold tells a human when to inspect
an incident. An SLO selects an allowed reliability target over a window. P21
implements configurable alerts and SLO-oriented views; it does not invent SLOs
or auto-remediate by publishing, pausing or changing budgets.

References used for SDK behavior: [OpenTelemetry manual instrumentation](https://opentelemetry.io/docs/languages/python/instrumentation/),
[Sentry Python API options](https://getsentry.github.io/sentry-python/api.html), and
[Prometheus Python multiprocess mode](https://prometheus.github.io/client_python/multiprocess/).

## 8. Practical Implementation Explanation

`Telemetry` owns a private TracerProvider and optional ErrorTracker. No global
provider is replaced; independent app factories and tests do not steal each
other's exporter. `activate()` supplies the runtime through a ContextVar.
`operation()` restores logging/span context in a finally block and never records
the exception object. `traced()` preserves the async function's signature/type
and observes graph error returns and failed/reconcilable publication returns.

`SafeSpanExporter` wraps either the OTLP exporter or an in-memory test exporter.
The same boundary runs before real serialization. OTLP uses a bounded batch
processor with explicit queue, batch, cadence and deadline, an explicit endpoint
and a Requests session with ambient proxy/netrc inheritance disabled. Configure
a protected local collector/network path rather than putting secrets in URLs.

Sentry is a private Client with default/automatic integrations, local variables,
source context, body capture, breadcrumbs and automatic sessions disabled.
The scrubber runs before the transport and retains only controlled codes,
operation, approved IDs and the SDK's validated event ID. Stacktrace/user/request
data are absent. Tracker failure is isolated; API errors stay canonical.

The metrics endpoint reads the registry, not business repositories. Background
collection uses a read-only transaction for an aggregate SQL count and Redis LLEN
for every default priority-list key from Kombu's protocol metadata. A deadline
bounds the whole observation. Failure marks the snapshot unavailable, keeps the
last gauge and lets requests continue. Shutdown cancels/joins the collector
before closing clients.

## 9. Important Classes, Functions, Interfaces, and Schemas

| Symbol | Input/output | Important boundary |
|---|---|---|
| `ErrorTracker` | Controlled ErrorCode/operation; close | No exception/prompt/customer object |
| `Telemetry` | Private provider/tracker and component | Runtime evidence, no business decisions |
| `operation`, `traced` | Fixed operation name and original function result | Original errors/returns/cancellation preserved |
| `SafeSpanExporter` | ReadableSpan sequence to exporter result | Rebuilds safe export records |
| `scrub_event` | SDK Event to closed safe Event | Discards hint contents and nested input |
| `remote_parent`, `trace_headers` | W3C-only context | No baggage/tracestate/identity authority |
| `record_usage` | Validated nonnegative integer usage/cost | No labels from provider model or seller |
| `metrics_response` | Independent scraper bearer to registry | Not seller JWT, not in business OpenAPI |
| `observe_backlogs` | Existing DB/Redis ports and typed settings | Read-only SQL/queue observation |
| `render_monitoring` | Validated policy and templates to YAML strings | Disabled/missing policy fails loudly |

## 10. Database Changes

None. Migration head remains `0011_audit_notifications`. PostgreSQL still owns
campaign/approval/execution/audit/AI state. SQLAlchemy listeners observe query
completion/failure without modifying SQL, parameters, results or transaction
ownership. Pool capacity includes configured retained connections plus overflow.

The global recovery observation is an authorized operator aggregate over execution
statuses; it is never a seller endpoint or a per-seller lookup. It uses a read-only
transaction, does not lock recovery rows and does not fetch row payloads. Size and
index performance must be checked against production cardinality and operational
deadlines; no new index is invented without measured need.

## 11. API Changes

`GET /internal/metrics` exists only when METRICS_ENABLED is true. It requires an
independent configured bearer token, rejects missing/incorrect/duplicated headers
with canonical 401, and returns Prometheus aggregate text on success. It remains
behind P20 origin/body/response-header controls and is excluded from business
OpenAPI. It does not consume a seller quota or accept a seller identity as scrape
authority. Restrict it further through private network/ingress policy.

Existing seller routes and their HTTP codes are unchanged. Full HTTP/SSE lifetimes
are counted with finite method/status-class labels, including security denials.
Current request logs retain UUID correlation; operation-completion logs carry
trace/span IDs while the span is active.

## 12. Security Considerations

No seller/campaign IDs, raw URL, model text, headers, exception message, SQL,
prompts, generated output or customer data become span/metric labels. Canonical
request/correlation UUIDs are the specifically allowed join values; they confer
no permission. Export callbacks remove unanticipated SDK events/resource metadata.

DSN and scrape token are SecretStr fields excluded from repr/serialization and
safe configuration errors. Shared OTLP/runbook URLs require HTTPS and no embedded
credentials/query/fragment. Sentry requires protected HTTPS DSN syntax.
Use least-privilege telemetry credentials, private collector/scrape networking,
appropriate retention and explicit administrative access to error/trace providers.

Metrics aggregate operational behavior and still need protection. Browser CORS
does not replace scraper authentication or network policy. Never weaken P20
middleware, SQL authority, policy, vault handling or immutable audit for telemetry.

## 13. Error Handling

| Failure | Evidence behavior | Business behavior |
|---|---|---|
| Enabled feature missing settings | Clear startup/configuration failure | No guessed operational values |
| Exporter throws/fails | Safe failure event/counter; evidence dropped | Original request result preserved |
| Error provider unavailable | Controlled telemetry failure | Original canonical HTTP failure preserved |
| SQL/Redis observation fails | Snapshot unavailable; last gauge retained | Request handlers remain independent |
| LLM timeout/malformed/provider rate limit | Fixed provider outcome and latency | Existing safe provider error translation |
| Caller cancels | Cancelled span/task evidence; contexts restored | Cancellation propagates; no invented retry |
| Ambiguous publication | Existing durable reconciliation state/counter | Never turned into confirmed success by telemetry |
| Invalid trace headers | Fresh trace; no baggage | Identity/permissions still enforced |

No telemetry handler logs the failing exporter exception, whose message might
contain a collector credential. Logs use the P20 allowlisted formatter.

## 14. Testing Strategy

Unit tests supply hostile method/operation/usage values, check finite label names,
verify missing enabled configuration, sample probabilities below/at/above the
legal range, and render every alert from named synthetic settings.

Integration tests run real ASGI HTTP, the actual graph and LlmClient, and the
actual MCP gateway with synthetic provider transports. They assert a single trace
and correct parent relationships, canonical correlation attributes and no prompt,
credential, baggage or raw error data. A local HTTP collector receives real OTLP
protobuf; a real Sentry Client writes to an in-memory envelope transport. These
verify serialization boundaries rather than merely testing scrubber presence.

Worker tests run registered Celery task machinery and publisher hooks, continuing
the remote parent while excluding baggage. Default worker regressions cover
retry/context restoration. Separate database cases run real disposable PostgreSQL
queries, including a failed query, and read-only SQL/real Redis backlog collection.
Metrics endpoint checks preserve authentication and P20 headers/origin denial.
Concurrent cancellation proves independent ContextVars and cleanup.

The [validation report](../architecture/p21-validation.md) records exact gates,
scope, pending policy and limitations. No real ad account, user volume or live
error-tracking project is used to prove local behavior.

## 15. Commands Used

Run from the project root with the installed locked environment:

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest -q
uv run --locked pytest -q tests/unit/observability tests/integration/observability
uv run --locked pytest -q tests/security tests/ai_evals
uv run --locked pytest -q -m database
uv run --locked pytest -q -m container
uv run --locked --group security python scripts/security_check.py
```

Database/container selections require Docker; the fresh dependency advisory audit
requires network access. Default export tests contact only loopback synthetic
collectors, not real providers. Do not run global mypy/pytest from another Python.

## 16. How to Test It Manually

Start with the existing [real walkthrough](MANUAL_WALKTHROUGH.md). Supply the
already required approved body/database/identity/Redis settings. To enable P21,
fill section 15's operational values in the centralized configuration; do not
copy the tests' small queue/deadline values as production choices.

Start the configured local Docker service without resetting volumes:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app up -d --build --wait postgres redis app
curl -i http://127.0.0.1:8000/health/live
```

For traces, configure an actual local OTLP/HTTP collector and explicit sampling,
queue/batch/cadence/deadline settings. Restart the app so its private runtime uses
them. Generate a canonical correlation ID and make a request:

```bash
P21_CORRELATION_ID="$(uv run --locked python -c 'from uuid import uuid4; print(uuid4())')"
curl -i -H "X-Correlation-ID: $P21_CORRELATION_ID" http://127.0.0.1:8000/health/live
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app logs --tail=100 app
```

Expected: 200 liveness, the correlation response header, and `operation_complete`
logs with HTTP operation/trace/span IDs. In the collector, search the correlation
UUID; request payload/query/header data must be absent. A health request has no
AI/Meta spans. For a configured authorized proposal workflow, inspect application,
graph and provider children; actual live provider composition is still required
to run those business endpoints outside synthetic tests.

Enable METRICS_ENABLED with the independent credential and collection settings.
Check missing authentication first, then the correct configured token:

```bash
curl -i http://127.0.0.1:8000/internal/metrics
uv run --locked python - <<'PY'
import httpx2
from marketing_ai.core.config import load_settings

settings = load_settings()
assert settings.METRICS_BEARER_TOKEN is not None
response = httpx2.get(
    "http://127.0.0.1:8000/internal/metrics",
    headers={"Authorization": "Bearer " + settings.METRICS_BEARER_TOKEN.get_secret_value()},
    timeout=settings.OBSERVABILITY_COLLECTION_TIMEOUT_SECONDS,
)
print(response.status_code)
assert response.status_code == 200
assert "marketing_ai_http_requests_total" in response.text
assert settings.METRICS_BEARER_TOKEN.get_secret_value() not in response.text
PY
```

Expected unauthenticated 401 followed by protected 200 aggregate text. The command
reads the protected credential without printing it. Disabled metrics returns
404. Incorrect credentials, duplicate Authorization or forbidden Origin never
return registry contents. Inspect snapshot availability before treating a missing
or old backlog observation as zero.

For monitoring, supply a complete owner-approved alert policy, HTTPS target and
runbook URL; then enable ALERTS_ENABLED and render:

```bash
uv run --locked python scripts/render_monitoring.py --output-dir /tmp/marketing-ai-monitoring
promtool check rules /tmp/marketing-ai-monitoring/alerts.yml
```

Mount the separate scrape-token file before `promtool check config` and launching
Prometheus. Inspect all nine rules' owner, meaning, window and runbook annotations.
Use a disposable synthetic metrics target for deliberate alarm exercises rather
than causing live publish/financial failures. Render failure when policy is
missing is intended behavior, not a bypass to fix by inventing numbers.

For error tracking, run the local Sentry-envelope test before configuring a real
project. A controlled staging exception should produce only the fixed event,
stable code/operation and correlation fields; review the outbound envelope for
absence of request/user/exception/locals/breadcrumbs. Disconnect the collector
in isolated staging and verify core requests retain their original result.

For workers, shared-process metrics require PROMETHEUS_MULTIPROC_DIR set before
Python imports. Use one private shared directory for API and prefork children
within a deployment, and clear it only before the entire group starts. Confirm
worker-task spans retain incoming traceparent and dispatch headers contain no
baggage. Inspect ready queue versus task attempts separately; neither proves
unique business completion without SQL evidence.

## 17. Design Decisions

Explicit spans replace broad automatic HTTP/SQL/LLM instrumentation because these
boundaries routinely carry credentials, signed URLs and prompts. A private SDK
provider avoids process-global mutation during app factories/tests. Runtime
context means async work inherits the right app while worker children initialize
their own bounded exporters after fork.

Closed export records intentionally omit raw stacktraces and SQL. Controlled
codes, operation timing and correlation logs remain useful; restricted local
database/provider tools provide deeper diagnosis when authorized. Dashboard
cost is explicitly estimated and never substitutes for conservative SQL spending.

HTTP metrics use method/status classes instead of dynamic paths. The provider
counter records LlmClient attempts once, avoiding legacy node/client double
counting. Backlog observation runs on an explicit background cadence rather than
making the scrape synchronously wait for SQL and Redis. Prometheus templates are
rendered from Settings to prevent operational thresholds drifting into YAML.

## 18. What I Should Learn From This Phase

- Trace a parent HTTP span through an application operation and graph/provider child.
- Explain why correlation IDs differ from authenticated tenant IDs.
- Find the final scrub boundary before protobuf/error-envelope serialization.
- Recognize graph retry attempts versus one logical proposal/publication.
- Interpret counters, histogram quantiles, gauges and missing observations correctly.
- Explain why fixed label vocabularies protect cost and privacy.
- Distinguish ready/active/ETA tasks and SQL recovery state.
- Configure SDK sampling, batching and deadlines without copying test defaults.
- Explain prefork exporter lifecycle and multiprocess Prometheus storage.
- Respond to ambiguity with lookup and durable state, not an alarm-driven retry.

## 19. Interview Questions From This Phase

1. **What is a span?** A timed operation with a parent; many spans can belong to one trace.
2. **Why not label metrics by seller?** Unbounded series growth and unnecessary individual data exposure.
3. **Why a private provider?** Independent factories/processes own exporter state without replacing a global SDK.
4. **Can a remote sampled flag force export?** No; local configured ratio sampling owns that decision.
5. **How does a Celery task continue a trace?** Validate traceparent in message headers and create its worker child context.
6. **Why remove events and links too?** They can contain raw exceptions, baggage or untrusted attributes outside the main span map.
7. **What happens when the exporter fails?** Evidence can be dropped; the original business result/error and safety checks remain.
8. **Is reported LLM cost a budget ledger?** No; only validated estimates are observed, while SQL controls authority and unknown charges.
9. **Why not query DB on every scrape?** It couples monitoring to request latency and can add load during an outage; background observation is bounded.
10. **Why use max for backlog but sum for request counters?** Backlog snapshots duplicate shared state; request counters partition events.
11. **Does a successful Meta call confirm full publication?** Only complete observed external state and the durable workflow can confirm it.
12. **Are alert defaults finalized?** No; explicit owner policy is required, and missing enabled configuration fails rather than inventing thresholds.

## 20. Common Mistakes

Do not auto-export LLM inputs, SQL bind parameters, headers or exception locals.
Do not add model/seller/campaign/request/path labels, count a graph and its provider
as two transport calls, sum repeated shared backlog snapshots, or convert a failed
collector observation into zero. Never use an estimated cost panel to authorize
more spending or an alarm to bypass exact approval/reconciliation.

Do not start SDK batch threads before worker fork, assume separate processes share
a registry, clear multiprocess files while workers are running, expose metrics
publicly, or load unresolved monitoring templates. Existing source/Python audit
success does not certify live infrastructure, alert routing or provider acceptance.

## 21. Debugging Guide

| Symptom | Inspect | Correct action |
|---|---|---|
| Enabled telemetry startup failure | Named missing fields from Settings | Supply the complete approved capability configuration |
| No spans but requests succeed | Endpoint, sample ratio, safe telemetry failures | Check collector/queue/network; preserve request behavior |
| Broken trace at worker | W3C header, child runtime, trusted publisher hook | Restore header propagation; never copy task payload into tags |
| Provider panel counts unexpectedly | New provider metric versus legacy node/client metric | Use once-per-transport P21 counter |
| Metrics 401 | Independent scrape token/file/header multiplicity | Correct private scrape composition; do not weaken auth |
| Metrics lack worker totals | Directory/environment before process startup | Share per-instance multiprocess storage or scrape workers separately |
| Backlog stale/unavailable | Snapshot gauge, schema/head, SQL/Redis/deadline | Restore observation before interpreting its numeric value |
| Cost panel differs from billing | Unknown/invalid charges and reporting windows | Inspect authorized SQL/provider billing; metrics are estimates |
| Rule renderer refuses settings | ALERTS_ENABLED and complete policy | Obtain/supply approved thresholds rather than bypass validation |
| Sensitive value found in export | Final closed exporter/event schema | Stop affected export, investigate, add a regression before re-enabling |

## 22. Connection to Previous Phases

P02 supplies canonical errors and UUID/log context; P03 supplies bounded SQL pools.
P08 supplies fixed Meta integration boundaries. P10/P17 graphs remain bounded and
read-only; P11–P14 retain approval, publication, reconciliation and owned APIs.
P15 supplies Redis/Celery and synthetic/disposable worker tests. P18 supplies
assistant streaming and detached authorized work, which inherits async context.
P19's immutable SQL audit and emergency write control remain stronger evidence
for financial state than any telemetry exporter. P20's ingress, scraper-adjacent
headers, identity quotas and dependency/secret scanning remain enforced.

## 23. Preparation for the Next Phase

P22 can deploy a protected collector, private HTTPS metrics target, generated
Prometheus rules, error provider credentials, multiprocess storage and alert
routing through its deployment contract. It must supply approved operating policy,
validate rendered configuration and verify live staging behavior.

This phase does not create a production pipeline, live provider composition,
recovery scheduler, managed monitoring service or new SLO targets. Existing
business integration gaps in the project guide remain explicit.

## 24. Final Phase Summary

P21 makes existing work observable through safe nested spans, finite aggregate
metrics, protected scraping and configurable owned incident rules. Evidence
failure stays separate from product authority; SQL remains the source for money,
approval, recovery and audit. Read the validation checkpoint and operational
configuration together before treating local tests as deployment acceptance.
