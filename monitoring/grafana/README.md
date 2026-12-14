# P21 dashboard and SLO views

Purpose: define panels and interpretation for operations. Grafana reads aggregate
Prometheus data and safe traces; it does not approve campaigns, issue Meta writes
or replace immutable SQL audit. This phase documents dashboards rather than
deploying a Grafana service or inventing availability/latency SLO targets.

Render `monitoring/prometheus.yml` and `monitoring/alerts.yml` from centralized
configuration first. Mount the independent scrape credential, provision a private
HTTPS target, and set the approved window as the dashboard range variable.
Do not load the unresolved templates directly. Route alert owners to your actual
on-call destinations through deployment Alertmanager configuration.

| View | PromQL / signal | Interpretation |
|---|---|---|
| Availability | `sum(rate(marketing_ai_http_requests_total{status="5xx"}[$window])) / sum(rate(marketing_ai_http_requests_total[$window]))` | Server-error fraction; preserve no-data as unknown |
| Traffic | `sum by (method,status)(rate(marketing_ai_http_requests_total[$window]))` | Finite verb/status groups; no seller/path labels |
| Latency | `histogram_quantile(0.95, sum by (le)(rate(marketing_ai_http_duration_seconds_bucket[$window])))` | Full HTTP lifetime, including SSE; compare streams separately in traces |
| Pool saturation | `sum(marketing_ai_db_pool_checked_out) / sum(marketing_ai_db_pool_capacity)` | Connections in use versus configured retained+overflow capacity |
| Worker health | `sum by (outcome)(rate(marketing_ai_celery_tasks_total[$window]))` and task-duration buckets | Attempts, retries and failures; not counts of unique logical work |
| Ready broker backlog | `max(marketing_ai_celery_queue_ready{queue="performance"})` | Sum of Redis priority lists; excludes active/reserved/ETA messages |
| Recovery backlog | `max(marketing_ai_reconciliation_backlog)` | SQL rows needing reconciliation or stale executing rows; never queue authority |
| Observation freshness | `max(marketing_ai_operational_snapshot_available)` and Prometheus `up` | Collection failure invalidates old backlog observations; zero backlog is different |
| Meta | `sum by (operation,outcome)(rate(marketing_ai_meta_requests_total[$window]))` and latency buckets | Gateway call outcomes; protocol retries are separately visible in legacy adapter metrics |
| AI availability | `sum by (outcome)(rate(marketing_ai_provider_requests_total[$window]))` | Once per LlmClient transport attempt; excludes graph retry double counting |
| AI structured output | `sum by (workflow)(increase(marketing_ai_ai_structured_output_failures_total[$window]))` | Failed proposal/diagnosis validation attempts, including subsequently recovered retries |
| AI usage | `sum by (direction)(increase(marketing_ai_llm_tokens_total[$window]))` | Validated input/output token reports only; no model-name labels |
| Estimated MAD cost | `sum(increase(marketing_ai_llm_cost_centimes_total[$window])) / 100` | Provider-reported estimated cost, not a ledger or seller budget authority |
| Publication reliability | publication outcomes in `marketing_ai_campaign_publications_total` | Separate replay/already-claimed, confirmed publication, failure and reconciliation required |
| Export loss | `sum by (component)(rate(marketing_ai_telemetry_failures_total[$window]))` | Evidence can be unavailable even while business requests succeed |

Use `sum` for partitioned request/task/token counters and pooled capacity. Use
`max` for multiple API processes observing the same shared SQL/Redis backlog;
summing duplicate observations would inflate it. Match the deployment/job scope
when comparing independent replicas or databases. Histogram quantiles are display
statistics, not newly selected alert thresholds.

Logs contain request/correlation UUIDs plus current trace/span IDs and a fixed
operation name. Link those fields to the trace backend; span attributes contain
only canonical correlation IDs and controlled outcomes. Never add email, OAuth
reference, seller/campaign ID, URL, SQL, prompt, response or model text as a label
or dashboard variable populated from telemetry.

For Celery prefork, set `PROMETHEUS_MULTIPROC_DIR` before starting Python, use one
private shared directory per deployment instance, and wipe it only before the
entire process group starts. API and worker processes must share it if the API
scrape is to include worker counters. Child shutdown marks dead processes; retain
counter files for cumulative totals. Separate hosts need their own protected
exporter/scrape targets and deployment aggregation. Without multiprocess mode,
API metrics describe only the API process; worker metrics are not magically
visible to it. Do not share one directory across unrelated deployments.

Choose explicit availability/latency SLOs with the owner after baseline traffic
exists. Burn-rate alarms require those approved SLOs and windows, which are not
selected in this prompt. The actionable incident rules already have owner and
runbook annotations. See [alert response](../../docs/runbooks/alert-response.md)
and the [learning chapter](../../docs/learning/P21-observability.md).
