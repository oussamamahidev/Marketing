# Meta ambiguous-write recovery

Use this runbook when a campaign execution is `RECONCILIATION_REQUIRED`. This status means Maroc Affiliate cannot prove whether Meta accepted the original write. Do not resend the write manually and do not create a replacement campaign in Meta Ads Manager.

1. Identify the seller-scoped execution in PostgreSQL using its execution ID. Record its `failure_code`, idempotency key, draft ID, approval ID, and any external campaign, ad-set, creative, or ad IDs already stored. Treat credential references and tokens as secrets; do not copy them into tickets or logs.
2. Confirm that the execution is older than `EXECUTING_STATE_STALE_AFTER_MINUTES`. The callable reconciliation helpers scan durable `EXECUTING` and `RECONCILIATION_REQUIRED` rows. Deployment must explicitly compose and schedule them using `RECONCILIATION_SCAN_INTERVAL_MINUTES`; the current Celery Beat schedule registers performance synchronization only. Confirm the recovery driver is actually running before waiting for automatic recovery.
3. The worker uses the active seller Meta connection and the original idempotency key to call the allowlisted Meta lookup. It never sends a mutation until that lookup reports no matching publication.
4. If Meta reports every external ID with `PAUSED` status, the worker records `PUBLISHED`, persists the IDs, consumes the approval, and updates the draft. Verify the paused campaign in Meta Ads Manager before enabling anything.
5. If Meta reports a partial publication, preserve all returned IDs and leave the execution `RECONCILIATION_REQUIRED`. Escalate to the operator responsible for Meta cleanup or support. Do not delete local evidence.
6. If the lookup reports no publication, the worker revalidates stock, exact approved payload, approval expiry, budget, and connection. Only then it retries the fixed paused composite mutation with the same idempotency key.
7. `FORBIDDEN`, expired credentials, invalid approvals, missing resources, and payload mismatches become `FAILED` and require repair plus a new approval where applicable. `RATE_LIMITED` and safe read failures use bounded backoff up to `MAX_RETRIES_META_WRITE`; ambiguous writes always return to lookup before any later mutation.

For an execution that remains stuck after a worker run, inspect the safe `failure_code`, worker request/correlation IDs, and the stored external identifiers. Do not log raw Meta responses, authorization headers, OAuth tokens, or full seller content while investigating.

See the [P13 learning chapter](../learning/P13-external-mutation-reconciliation.md) for locking, lookup semantics, retry classification and current scheduling limits.
