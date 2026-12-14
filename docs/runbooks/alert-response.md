# P21 alert response

Purpose: guide human incident diagnosis using aggregate telemetry and durable
evidence. It owns response advice, never permission to publish/resume or bypass
exact approval. Alert policies come from BUSINESS_CONSTANTS and typed Settings;
pending thresholds do not become production defaults here.

Before loading monitoring, supply all settings in section 15 and render the
templates with `uv run --locked python scripts/render_monitoring.py --output-dir
/tmp/marketing-ai-monitoring`. Validate the result with Prometheus `promtool check
rules` / `check config`; mount the scrape token separately and point the configured
runbook URL to this deployed document. Owners below are capability roles, not
actual notification destinations: deployment must route them to its on-call team.

For every incident, record UTC interval, alert policy version, deployment/version,
affected operation classes, and a canonical request/correlation/trace ID from safe
logs. Inspect protected SQL state through an authorized operational identity.
Never paste tokens, credentials, raw prompts, provider payloads or customer data
into tickets. Confirm recovery with measured behavior and retain a dated incident
record. Telemetry failure must not alter business authorization or spending limits.

## Publish failures

Owner: engineering-oncall. The publish failure ratio includes failed attempts and
reconciliation-required outcomes over the configured window, with minimum event
evidence. Replays and already-claimed requests are excluded from the denominator.

Inspect canonical errors and the execution/approval/audit state. Correlate Meta
latency/errors, pool utilization and current write-control state. Expected policy
denials and upstream availability problems have different remedies. If writes
are unsafe, an authorized platform administrator can use the P19 kill switch.
Do not replay an ambiguous external mutation. Reconcile by lookup first, preserve
idempotency and exact approval, then follow the existing recovery policy.

Recovery: normal approved attempts succeed; unresolved execution records are
observed/reconciled through the authorized workflow rather than forcibly edited.

## Reconciliation backlog

Owner: engineering-oncall. The gauge counts SQL reconciliation-required rows plus
executing rows older than the existing stale-execution limit. Require successful
observation before interpreting the numeric gauge.

Inspect stale age, provider availability and the trusted recovery runner's actual
deployment registration. P13 provides recovery helpers; P21 does not register a
new recovery scheduler. Confirm worker/lookup composition and row-lock contention.
An external timeout is an unknown outcome until lookup proves otherwise. Never
delete backlog rows, fabricate a published state or bulk retry writes to clear
an alarm. Recovery: confirmed backlog decreases and durable state matches lookup.

## Meta rate limits

Owner: integrations-oncall. This counts gateway calls returning the canonical
rate-limit failure over the configured observation window.

Check the buffered per-account read quota and upstream capacity contract, retry
cadence, concurrent workers and real provider diagnostics in its authorized UI.
Do not log the credential or increase a configured business/provider quota to
silence the alert. Reduce authorized dispatch concurrency where safe; preserve
read retries and reconcile writes with unknown outcomes. Recovery: throttling
drops without unauthorized writes or lost logical work.

## Database saturation

Owner: platform-oncall. Pool utilization is checked-out connections divided by
configured retained plus overflow capacity. Multiple processes multiply capacity.

Inspect slow transactions, session leaks, worker concurrency, ingress demand,
database connection ceilings and migration/admin headroom. Safe spans show timing
but omit SQL/parameters; use restricted database tools for query diagnosis.
Do not widen pools blindly or replace failed SQL authority with Redis. Restore
availability and verify readiness, rollback and pool release on failure/cancel.

## Worker backlog

Owner: platform-oncall. This observes ready messages in all default Redis priority
lists; it excludes reserved, active and ETA-delayed tasks. Task outcome/latency
panels explain retry/failure behavior separately.

Confirm worker connectivity, queue name, prefork/multiprocess metrics composition,
locks, read quota, retry rate and provider availability. Do not purge the queue or
flush Redis. Restore bounded capacity after checking SQL/provider headroom.
Recovery: ready backlog drains while persisted observations and idempotency remain
correct; an empty queue alone does not prove scheduled work ran.

## AI provider failures

Owner: ai-oncall. The error ratio counts LlmClient transport attempts once, with
minimum events and explicit cancellation exclusion. Graph validation failures
are a separate panel, not necessarily provider outages.

Inspect controlled timeout/unavailable/rate-limited/invalid-response outcomes,
provider account health and recent deployment/schema changes. Use synthetic
fixtures to reproduce problems; never send secrets or customer data to diagnostic
prompts. Restore the provider or approved configuration; retain SQL reservations,
structured validation and human approvals. Recovery: bounded generation/diagnosis
returns valid grounded data without relaxing safety limits.

## LLM cost spike

Owner: ai-oncall. This is aggregate reported estimated MAD cost over the configured
window. Unknown/unreported charges are absent; SQL spending/reservations remain
the conservative source for per-seller authority.

Inspect request/retry volumes, valid token reports and SQL accounting through an
authorized scoped workflow. Verify provider billing with its owner; model names
are intentionally absent from metrics labels. Do not increase daily seller limits
or bypass reservations. Reduce authorized intake/concurrency or restore the
provider configuration. Recovery: observed cost normalizes and no seller exceeds
the approved authoritative spending policy.

## Observation unavailable

Owner: platform-oncall. A failed read-only SQL/Redis backlog collection marks the
snapshot unavailable and retains the last value; it does not report fake zero.

Inspect DB/Redis connectivity, credentials through the protected deployment store,
schema migration head and configured collection deadline. Collector failure is
isolated from request handlers. Restore observation and verify collection before
using backlog numbers for recovery decisions.

## Target down

Owner: platform-oncall. Prometheus cannot scrape the private target. Check process
health, metrics enablement, independent scrape credential mount, HTTPS trust,
network policy and scrape timeout. Keep metrics protected; never open the endpoint
to all callers as a workaround. Separate an unavailable collector from a failed
business service using independent health/readiness and durable evidence.
