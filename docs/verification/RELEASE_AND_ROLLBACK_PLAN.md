# Release and rollback proposal — not executable approval

Target approved by the owner: Docker host, GitHub protected environments, reviewer-approved manual promotion of the exact staging-tested image digest. No staging or production deployment has been performed in this audit.

1. Resolve the [production gaps](PRODUCTION_GAPS.md), all secret/dependency/image scan failures and complete live integration acceptance.
2. Establish a reviewed clean source revision. Build frontend and backend once from locked inputs; record image digests, source provenance, API/OpenAPI contract fingerprint, frontend file manifest and migration compatibility. A dirty-tree local tag is not release provenance.
3. Restore/verify trusted release tooling. `scripts/verify_release.py` is absent; `scripts/deploy.py` deliberately blocks actual rollout and only contains a receipt component. Existing workflow filenames are not evidence that deployment works.
4. In the protected staging environment, inject real secrets privately, validate migration compatibility and backup/restore readiness, run migrations once, then start API/worker/single scheduler/static proxy. Prove browser auth, exact Origins, SSE forwarding, data ownership, safe provider operations and monitoring with approved test resources.
5. Record the exact paired frontend/backend digests and accepted staging evidence. A human reviewer approves production; promote the same digests without rebuilding. Keep paid writes closed until their separate gates/authorization pass.
6. Observe health, durable errors, queue consumption, rate admission, cost and reconciliation metrics. Production thresholds and alert ownership must be explicit.

## Rollback rules

Select the previously accepted paired digests only if compatible with the current schema. Stop new dispatch through the approved incident procedure before changing workers; preserve durable in-flight intents, idempotency records and approvals. Reconcile external effects because application rollback cannot undo a Meta write.

Do not automatically downgrade or restore a database. A destructive/data-restoring recovery needs a reviewed incident plan, backup verification, measured loss window, RPO/RTO decision and explicit approval. Restored workers must not duplicate already-dispatched writes. Preserve original operation keys and authoritative provider lookup.

```mermaid
flowchart LR
    Source[Reviewed source and locks] --> Build[Build once and scan]
    Build --> Pair[Paired immutable digests]
    Pair --> Stage[Protected staging acceptance]
    Stage --> Review[Human production approval]
    Review --> Promote[Promote same digests]
    Promote --> Observe[Observe and reconcile]
    Observe --> Previous[Compatible previous pair if approved]
```
