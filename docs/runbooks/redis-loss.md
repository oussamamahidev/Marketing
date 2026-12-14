# Redis loss and rebuilding ephemeral work

Purpose: recover coordination/queues without treating them as business authority.
Responsibility: operator-led Redis recovery and controlled SQL replay; no approval
or spending authorization. Dependencies: PostgreSQL intents, P15 worker settings,
P20 admission controls and P13 reconciliation. Used by the incident commander and
worker operations owner; verified by existing worker/resilience tests and the P23
restore procedure's independence from Redis.

## Owner and prerequisites

Worker operations owns Redis provisioning; security owns TLS/ACL credentials;
the incident commander approves recovery sequencing. Record actual contacts in
private deployment inventory. Preserve PostgreSQL and independent provider evidence.
Have reviewed private host metadata, explicit REDIS_URL/socket/worker settings,
healthy authoritative PostgreSQL, one scheduler and current application image.
Use verified `rediss` and least-privilege ACL credentials in shared environments.

## Recoverable facts and lost state

| State | Recovery authority or consequence |
|---|---|
| Campaigns, exact approvals, executions, idempotency claims, reconciliation status, audit and write controls | PostgreSQL; Redis loss does not reset these |
| Cost reservations/usage and assistant operation/message history | PostgreSQL; local queue loss is not permission to spend again |
| Delivered commerce/performance observations | PostgreSQL snapshots; read-only resynchronization can fill explicit gaps |
| Celery pending messages and in-flight delivery metadata | Ephemeral; redispatch only from durable eligible intents |
| Minute counters, distributed read quota and leases | Lost; previous counter/lease contents cannot be reconstructed reliably |
| Cached data | Refetch authorized source facts; cached safety facts never authorize mutation |
| Task result history | No configured result backend; neither needed nor a recovery ledger |

A Redis restart can reset fixed-window rate counters and account read quota.
P20 authenticated endpoints fail closed while coordination is unavailable; health
readiness can report background degradation. Do not install an in-process fallback,
pretend previous counters were preserved, or disable cost/approval controls. A
PostgreSQL backup is still required; Redis persistence is never its substitute.

## Exact recovery sequence

1. Record incident UTC time/impact. Preserve SQL intent IDs and classify financial
   outcomes. Fence mutation dispatch independently if lease loss/in-flight work
   could create overlapping owners. Do not purge SQL execution history.
2. Stop worker/scheduler admission on the reviewed host:

   ```bash
   docker compose --env-file "$dr_host_env" \
     -f docker-compose.production.yml stop worker beat
   ```

   Wait for confirmed old workers to stop; unknown running owners remain fenced.
3. Provision/recover the selected Redis endpoint with reviewed TLS/ACL/no-eviction
   configuration. Rotate compromised credentials through the private runtime file.
   Do not run FLUSHALL against a shared broker. Confirm protected URL/socket and
   Celery visibility/lease/time-limit relationships via Settings before startup.
4. Verify Redis through the existing application/worker probe, not a password in
   `redis-cli` arguments. Healthy PostgreSQL plus degraded Redis is not mutation-ready.
5. Start the reviewed worker while keeping financial writes fenced, then the single
   Beat instance:

   ```bash
   docker compose --env-file "$dr_host_env" \
     -f docker-compose.production.yml up -d --wait worker beat
   docker compose --env-file "$dr_host_env" \
     -f docker-compose.production.yml exec -T worker \
     python -m marketing_ai.operations.healthcheck worker
   ```

6. Scan retained SQL intents using the existing reconciliation process at its
   configured cadence. Unknown external outcomes get authorized provider reads
   first. Safe read-only performance synchronization uses its configured bounded
   backfill and deduplicates snapshots. One Beat and stable operation keys prevent
   queue replay from creating a new independent authority.
7. Verify that replay preserves exact approvals/idempotency and cost reservations,
   that uncertain writes are not blindly repeated, and that fresh quota enforcement
   works. Use observations to confirm actual task consumption; a healthy worker PID
   and Redis PING alone do not prove consumption. Lift the independent mutation
   fence only after incident approval and current authorization/policy revalidation.

## Verification, abort and evidence

Compare SQL critical counts and operation states before/after Redis recovery.
Check queue/backlog/error metrics with configured P21 alert values; preserve a
private incident receipt with correlation IDs and finite outcomes. Do not expose
payloads, access tokens or broker passwords. Abort on unhealthy PostgreSQL,
unknown worker ownership, missing coordination/quotas, duplicate scheduler,
incorrect TLS/ACL, remaining external ambiguity or unavailable source facts.
If PostgreSQL was also lost, follow [database restore](database-restore.md),
including discovery of remote effects after the restore point, before queue replay.
