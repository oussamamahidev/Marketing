# Application-image rollback without automatic database downgrade

Rollback owns image convergence and evidence. It must preserve PostgreSQL state,
financial audit records, approvals/executions and queued task compatibility.

Before deployment, retain the previous successful image digest and review that
it can read the candidate's target schema. The controller compares the review
with the actual running app image and rejects a mismatch. Retain the source,
Compose/runtime settings, reviewed schema heads and successful release receipt.
Environment-specific rollback windows are reviewed release metadata, not invented
numeric defaults.

A failed migration/head check prevents rollout. A failed Docker healthcheck,
smoke, staging sandbox or monitor observation triggers restoration of the reviewed
previous image. The controller first stops Beat, converges API/workers/one Beat to
that image, waits for health and rechecks safe smoke. It never runs `alembic
downgrade`. The candidate workflow remains failed even if rollback succeeds, and
no staging-tested receipt is published for it. If rollback also fails, the tool
returns failure and requests operator recovery; never describe this as success.

An initial bootstrap has no previous image. A failed bootstrap stops its own
candidate services, retains database evidence and requires operator diagnosis.
No unrelated stack/volume is deleted. Successful migrations are not reversed.

## Operator procedure

1. Halt promotion and inspect the failed stage, current image IDs, actual schema
   head, owned containers, broker/worker state and the last successful receipt.
   A command timeout can leave an uncertain rollout; verify host state first.
2. Confirm the previous image's attestation/source and the reviewed compatibility
   declaration include the **actual current** database head. Do not assume an old
   image can read a newer schema. If compatibility is absent, prefer a reviewed
   forward fix and keep financial writes disabled through the existing P19 control.
3. Supply the same protected runtime/Compose project and explicitly reviewed
   previous digest; do not rebuild or use `latest`.
4. Stop the one Beat before converging services. Drain API/worker work using
   configured grace limits; abrupt worker loss can redeliver accepted tasks.
5. Wait for the correct API/worker/Beat healthchecks, run the signed read-only smoke
   fixture and observe configured availability/P21 signals. Record the outcome.
6. Leave the expanded schema in place. Resolve already accepted external Meta
   mutations through existing reconciliation; image rollback cannot undo them.

After checking the review and authoritative head, protected-host operators can
converge the prior digest with the same standalone Compose contract:

```bash
export DEPLOY_IMAGE='ghcr.io/<owner>/<repository>@sha256:<reviewed-previous-digest>'
docker compose -f docker-compose.production.yml stop beat
docker compose -f docker-compose.production.yml up -d --no-deps --wait \
  --wait-timeout "$DEPLOY_HEALTH_TIMEOUT_SECONDS" app worker beat
uv run --locked python scripts/smoke_test.py
```

Load settings from protected files/secret injection, never paste credentials into
shell history. These manual commands do not replace compatibility/provenance
review and must never target the local user's unrelated Compose project. Host
access is a trusted operator capability.

Monitoring outside the bounded release observation window remains human incident
response/P21 alert ownership. The availability watchdog does not authorize Meta
writes, replay ambiguous mutations or reinterpret a failed migration as a pass.
