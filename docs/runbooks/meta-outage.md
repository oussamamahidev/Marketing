# Meta outage, degradation and recovery

Purpose: retain authority and represent external ambiguity during provider failure.
Responsibility: incident handling and authorized read-based reconciliation; no
unapproved write, ad activation, emergency budget edit or auto-pause. Dependencies:
MetaAdsGateway, P07 credentials, P12 execution journal, P13 recovery and P15 sync.
Used by the integration operations owner/incident commander; tested by existing
Meta contract, publication and reconciliation tests and recovery runbooks.

## Owner and prerequisites

Integration operations classifies outages; security handles revoked/compromised
credentials; the incident commander authorizes any service recovery. Record actual
contacts in the private inventory. Keep authoritative PostgreSQL healthy, reviewed
provider status/read credentials and independently protected execution evidence.
All deadlines/retry ceilings/backfill/cadences come from BUSINESS_CONSTANTS and
Settings; no outage-specific retry or spending policy is invented here.

## Expected behavior

| Capability | During outage | After recovery |
|---|---|---|
| Local campaign/history reads | Show last confirmed state with freshness/uncertainty | Refresh with authorized account reads |
| Provider-backed reads/performance sync | Translate failure to canonical dependency errors; snapshots remain visibly stale/incomplete | Bounded quota-controlled read retries and configured backfill; no summing daily cumulative observations |
| AI diagnosis | Refuse unsupported current claims; insufficient data remains explicit | Use grounded current commerce/performance evidence |
| Writes known not dispatched | Preserve intent; only bounded safe retries with still-valid authority | Revalidate stock/budget/permissions/account/approval immediately before any new dispatch |
| Writes possibly dispatched | Persist RECONCILIATION_REQUIRED and completed step references | Read remote state first; never automatically repeat an unknown outcome |
| Queued/redelivered jobs | A message grants no authority; SQL intent remains authoritative | Recover retained intents; do not replay obsolete messages blindly |
| Expired/revoked credential | Block dispatch/reconnect required | Authorized reconnect; reconcile uncertain earlier effects before retry |

Gateway/provider errors must not expose tokens/raw upstream bodies. Authentication
or policy failures are not a transient outage to retry. Existing running remote ads
may continue spending during an outage; disabling local writes does **not** pause
remote ads. Communicate this fact to the incident commander and sellers through
the approved incident channel. No runbook authorizes bypassing exact-payload approval.

## Exact operator sequence

1. Record start time and affected capabilities, request/correlation IDs, finite
   provider failure class, and latest successful sync. Inspect protected P21
   observations with approved alert thresholds. Confirm gateway/credential/network
   classification without dumping HTTP authorization headers or raw token responses.
2. Preserve SQL execution intents, completed step IDs and independent provider
   receipts. If safe dispatch cannot be established, fence financial work using
   existing approved incident controls and stop worker/scheduler as needed:

   ```bash
   docker compose --env-file "$dr_host_env" \
     -f docker-compose.production.yml stop worker beat
   ```

   Stop HTTP mutation ingress/Meta write egress independently when appropriate;
   the SQL kill switch must not be the only fence during a database restore.
3. Keep safe local reads available under existing authorization/dependency policy.
   Expose stale last-known state and pending reconciliation honestly. Do not claim
   a local FAILED means Meta never applied a request. Do not extend old approvals
   or increase budgets to compensate for lost delivery.
4. Wait for confirmed provider recovery using authorized bounded account/campaign
   reads through the gateway. Recover credentials only through P07's protected vault
   lifecycle. A provider status page alone does not prove this seller's access works.
5. Restart read-only sync/reconciliation with writes fenced. The existing scanner
   examines stale EXECUTING and RECONCILIATION_REQUIRED records. Compare matching
   remote references/payloads; ambiguity remains explicit if provider discovery is
   unavailable or multiple conflicting objects exist. Retain reservations until
   an outcome is established. For post-PITR recovery, additionally inventory remote
   effects with lost local intent history; follow [database restore](database-restore.md).
6. Verify idempotent replay, paused publication state, current stock/currency/budget
   and seller/account permission, approval validity, audit durability and write
   controls. A further write needs its normal exact approval. Any compensation or
   pause remains separately authorized; never activate/pause ads from an alert alone.
7. After explicit incident approval, resume the reviewed services and observe
   dependency health, reconciliation backlog, failures, rate limits and spend:

   ```bash
   docker compose --env-file "$dr_host_env" \
     -f docker-compose.production.yml up -d --wait app worker beat
   ```

   Stop again on unresolved ambiguity or safety dependency loss. Keep a private
   incident receipt and record what remained unknowable during the outage.

## Verification and abort conditions

Verify SQL and remote state with authorized reads, one operation identity per
approved write, preserved approval/audit/reservations, no duplicated publication,
controlled read quota and explicit snapshot gaps. Abort on expired/revoked access,
missing durable intent, failed audit/SQL, ambiguous provider matches, stale approval,
unsafe stock/budget/account facts, unavailable read discovery or critical backend
acceptance defects. The [P22 gate](../architecture/p22-validation.md) remains binding;
health checks do not close its outstanding release/business/security failures.
