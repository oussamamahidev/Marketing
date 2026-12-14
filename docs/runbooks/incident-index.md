# Incident response index

## Document responsibility

This is the operational entrypoint for triage, containment, safe evidence and
reopening proof. It does not authorize external mutations, direct state edits,
production cutover or secret disclosure. It depends on the runbooks linked below,
[Settings/business objectives](../../BUSINESS_CONSTANTS.md),
[errors](../api/conventions.md) and [readiness](../architecture/production-readiness.md).
Engineering, integrations, AI and platform on-call roles use it; assign actual
people/destinations before launch. [P24 documentation checks](../../tests/test_p24_documentation.py)
verify links and coverage; DB/security/resilience suites exercise relevant boundaries.

## First response and evidence

Record incident UTC start, affected capability/environment, exact deployed image
pair/source revision, canonical request/correlation/trace ID, safe error code and
operation state. Separate an unavailable observation from a measured zero backlog.
Use existing protected dashboards and least-privilege SQL reads; do not infer
business success from healthy containers or an empty queue. Monitoring thresholds,
collection windows and alert destinations need explicit operational approval;
P24 adds neither a numeric alert policy nor new metrics.

Keep private evidence in access-controlled storage. Share sanitized summaries;
never paste Authorization headers, OAuth tokens/state, signing/encryption/provider
keys, database URLs, customer PII, arbitrary exception messages or complete LLM
prompts. Avoid `set -x`, curl verbose traces and `docker compose config` dumps that
expand secrets. Do not include `.env`, `.docker-local`, token files or keyrings in
images/reports. [Structured logging](../../src/marketing_ai/core/logging.py) uses
allowlisted events/fields; logs are not an unrestricted debug payload channel.
Request/correlation identifiers are useful operational evidence; seller/resource
IDs require the approved privacy policy and must not become metric labels.

Contain financially unsafe behavior using the existing authorized platform-admin
write control and deployment capability configuration. Disabling new writes cannot
undo an in-flight call or stop campaigns already spending. An HTTP/worker shutdown
also cannot roll back remote changes. Preserve SQL records and investigate provider
state. Do not force a row to APPROVED/PUBLISHED, delete an idempotency record, widen
a policy limit, flush Redis or purge queues as a shortcut.

## Incident map

| Incident | Responsible role | First checks / containment | Recovery evidence and reference |
|---|---|---|---|
| PostgreSQL unavailable/saturated | platform on-call | readiness/pool deadline, connection capacity across API/workers, migration status, restricted slow-query evidence; critical work stays closed | restored readiness, transaction rollback/tenant reads, intact execution/cost/audit state; [database saturation](alert-response.md#database-saturation), [restore](database-restore.md) |
| Redis loss/broker unavailable | platform on-call | admission, queues/leases and worker connectivity; no in-process admission fallback | SQL authority unchanged, protected reads admitted, tasks/snapshots observed, duplicate work bounded; [Redis loss](redis-loss.md) |
| Meta unavailable/rate limited | integrations on-call | canonical provider category, account/scopes, buffered quota and trusted gateway; distinguish read retries from unknown writes | authorized reads work, unknown operations reconciled, quota respected; [Meta outage](meta-outage.md), [rate limits](alert-response.md#meta-rate-limits) |
| AI provider timeout/invalid output | AI on-call | explicit model/tariff/config, bounded provider/graph error, prompt/schema revision; stop new paid generation when unsafe | structured grounded output and correct failure/cost receipts under limits; [provider failures](alert-response.md#ai-provider-failures), [evaluation](../ai/evaluation.md) |
| AI cost/admission spike | AI on-call + backend owner | SQL reservation/usage and provider billing evidence; preserve unknown charges; never increase seller ceiling to clear alarm | all billed attempts accounted, concurrent admission bounded, ordinary reads intact; [cost spike](alert-response.md#llm-cost-spike) |
| Deployment/rollback failure | release/platform owner | exact accepted digest pair, protected approval, migration compatibility and previous receipt; fence mutation during uncertainty | reviewed compatible rollback/forward fix, actual read/worker health and unchanged business authority; [deployment](../deployment/deployment.md), [rollback](../deployment/rollback.md) |
| Token revocation/credential compromise | identity/security + integrations owner | restrict access, revoke through authorized issuer/provider and vault, deny affected local connection use; preserve safe metadata | old credential denied and reviewed replacement works; keys recoverable without shared secret output; see below |
| Unknown external write/reconciliation backlog | backend + integrations on-call | inspect tenant execution/approval/hash/remote progress, dispatch timing and scoped lookup; do not retry uncertain writes | proven remote completion/non-application and durable matching state, approved safe retry only; [ambiguous write](meta-ambiguous-write.md), [backlog](alert-response.md#reconciliation-backlog) |
| Backup/key/recovery failure | platform/security owner | private inventory, signer/encryption/key custody, last verified recovery point and due drill; keep writes fenced | verified isolated managed recovery plus full-service objectives, then remote reconciliation; [backup](database-backup.md), [restore](database-restore.md) |

## Token revocation and credential compromise

An authorized seller disconnect uses the normal seller-scoped connection route;
it persists local revocation before protected credential revocation. Inspect both
steps and retain partial failure evidence. The repository must no longer offer
a connected account credential. Verify upstream credential revocation through its
owner where required; local disconnect alone is not provider-side revocation or
campaign pause. Do not fetch a token through an admin screen or put it in a ticket.

Identity bearer revocation/rotation belongs to the existing platform owner.
The current verifier uses fixed HS256 issuer/audience/key and expiry; it does not
claim an implemented identity revocation feed/JWKS refresh. A compromised signing
key needs coordinated issuer/service rotation and current-token acceptance tests.
OAuth state signing and vault envelope keys are different responsibilities. Preserve
reviewed key versions needed for retained backups, while denying compromised current
use. Secrets in `.env` are local private configuration, not a key rotation service.

## Local diagnostic commands

For the already configured password-protected local stack described in the README:

```bash
local_compose() {
  env -u COMPOSE_FILE -u COMPOSE_PROJECT_NAME docker compose --env-file .docker-local/compose.env -f docker-compose.local.yml "$@"
}
local_compose ps
curl --fail-with-body --silent --show-error http://127.0.0.1:8000/health/ready
local_compose exec -T app alembic current
local_compose exec -T app python -m marketing_ai.operations.integration_status
```

These read-only checks inspect the selected local environment; they are not
production rollout or account verification. Review logs privately, then share only
the allowlisted event/code/correlation fields. Do not run database outage injection
against the developer's durable database. Existing DB/Redis tests allocate disposable
resources; teardown only resources owned by that test run.

## Missing tools and reopening gate

Older runbooks refer to root monitoring, backup, restore, security, delivery and
local-launch scripts. That directory is absent in this checkout. Those historical
instructions are blocked, not tested commands endorsed by this index. The matching
Python operations implementations remain, but many have no CLI main and cannot be
made runnable merely by adding `python -m`. Restore the reviewed entrypoints and
rerun their existing tests before operational use; never copy arbitrary shell
commands into a privileged production console.

A resolution record must state what failed, containment authority, known versus
unknown remote outcome, correction source/digest, private evidence location, actual
verification and owner sign-off. Reopen only affected capabilities after normal
policy/identity/approval checks and recovery proof. Existing rejected backend,
security, protected-environment and managed recovery gates remain binding; see
[production readiness](../architecture/production-readiness.md).
