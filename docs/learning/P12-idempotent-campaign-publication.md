# P12: Idempotent paused campaign publication

P12 turns an approved proposal into one auditable execution. A caller supplies an `Idempotency-Key` to `POST /api/v1/campaign-proposals/{draft_id}/publish`. The service first validates the current seller-scoped draft, approval hash/version/expiry, product and creative context, stock, budget ceiling, active Meta connection, and authenticated `ads.manage` permission. It then persists the execution, idempotency record, and `EXECUTING` draft transition before a Meta write can occur.

A single execution can be claimed once. Immediately before the fixed allowlisted Meta operation, the worker/API path reloads the policy facts and connection. The Meta tool receives the exact approved content plus the idempotency key and creates a campaign in `PAUSED` state. The result is treated as published only when the validated provider response contains every campaign, ad-set, creative, and ad identifier with `PAUSED` status.

A timeout, unavailable provider, or malformed response is `RECONCILIATION_REQUIRED`; there is no automatic write retry. A partial provider response records every available external identifier and enters the same reconciliation state. A known pre-write failure becomes `FAILED`. Both terminal failure paths consume the approval and require a new valid proposal/approval cycle. PostgreSQL remains the source of truth; queue delivery can invoke `workers.publish_campaign.run_publication` without giving Redis authority over execution state.

Run the focused checks with `uv run --locked pytest -q tests/unit/campaigns tests/contract/meta/test_meta_publish_contract.py tests/api/test_publish_campaign.py` and `uv run --locked pytest -q -m database tests/integration/campaigns/test_publish_idempotency.py`.
