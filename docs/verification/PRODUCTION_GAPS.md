# Prioritized defects and required contracts

This is a blocker register, not permission to deploy or execute paid mutations. Owners are responsibilities, not claims that those teams have accepted delivery dates.

| Priority / finding | Mechanism and current state | Required proof / owner |
|---|---|---|
| P0 shared blocked screens | `IdentityGate` hid distinct feature children when host absent. Route context repaired, 43 browser tests pass | Platform owner still supplies genuine host login; frontend owner preserves tests |
| P1 D02 AI concurrency | Generation reads successful draft usage before model call without shared atomic reservation | Backend: cross-entrypoint PostgreSQL race tests, no overspend |
| P1 D03 failed-attempt cost | Failed structured-output/model attempts do not all settle in common durable usage | Backend/AI owner: per-attempt usage survives failures/restarts |
| P1 independent approval | Public reads lack canonical complete immutable review snapshot | Product/security/API owner approves review contract below |
| P1 pause/resume | Current action lacks action-specific exact approval, fresh stock/budget policy and durable action history | Product/security/backend review before enabling spending |
| P1 scheduled recovery | Helper exists; periodic Celery registration/composition absent | Backend/operations: stale scan, dedup, scoped lookup, ambiguity handling, kill barrier |
| P1 provider/identity composition | Host/commerce/Meta vault/OAuth/LLM prerequisites absent | Platform/service owners supply real contract and credentials privately |
| P1 security/release | Secret candidates unreviewed; no accepted image scan or trusted release verifier | Security/release owner; exact-digest staging smoke and manual approval |
| P2 D01 consumed approval | `dataclasses.replace` lost init=False decision metadata; repaired | Focused and SQL replay pass; rerun full historical recovery journey |
| P2 D04 stock dispatch | Positive-only policy bypassed named minimum; repaired before publish | Boundary tests pass; resume still blocked separately |
| P2 D05 dependency error | Current mapping verified with actual PostgreSQL outage: readiness and authenticated read return 503; liveness stays 200 | PASS in fresh isolated Docker journey; no claim about every production failure class |
| P2 D06 failure telemetry | Exceptions bypassed publication counter; finally-based recording repaired | Phase-failure regression passes; full metrics/alert acceptance required |
| P2 local queue probe — repaired | Lazy app import registered the probe on another application after worker finalization; use shared_task | Before-failure regression, 83 related checks and actual full-stack queue receipt PASS |
| P2 developer tooling/docs | Missing CLI tools and stale links interrupted verification | Restored wrappers need full rerun; unavailable release tools stay explicit |

## Proposed canonical independent review contract — requires product/security review

Add a seller-scoped read resource binding draft ID, approval ID, action, material schema version, canonical payload/digest, proposal version, policy/config version, source-fact references/times, requester/decision actor/timestamps and expiry. It must return the persisted exact material the server will execute, including generated copy, targeting, budget, creative and account. Server recomputes/verifies bindings; browser never manufactures hashes or authority from query parameters.

Read requires the reviewed permission policy and tenant checks; decision keeps explicit approve/reject privilege and fresh expiry/version validation. Define whether independent discovery/inbox is needed before inventing a list endpoint. Existing same-session response memory cannot substitute for reloadable authoritative evidence. Public routes and schema must be reviewed, implemented and contract-snapshotted before the UI enables approval/publication.

## Proposed shared AI accounting contract — engineering design

Use one PostgreSQL ledger per seller/day across proposal, diagnosis and assistant entry points. Atomically reserve maximum affordable allowance before external calls; bind idempotency identity to the run and immutable inputs. Persist every attempted call with provider/model/tariff version, input/output usage and integer-centime charge even when structured validation fails. Settle known outcomes once; retain conservative reservation for ambiguous billed outcomes until reconciled. Avoid double charge when assistant delegates to proposal generation.

Product/AI owner must resolve model-specific reservation ceilings, ambiguous billing reconciliation and effective tariff policy; no invented price or FX conversion. Migration/backfill must account for existing draft/recommendation/assistant history without multiplying costs. Prove concurrent cross-feature calls, invalid-output retries, crash-before/after charge, replay and UTC day boundaries using real SQL and named limits before enabling paid generation.

## Proposed mutation recovery contract — requires review

Persist action-specific intent, exact payload/approval binding, original idempotency key, dispatch boundary and observed provider result. Resume revalidates current stock and seller budget before a new write. Pause/resume must not borrow the original campaign-creation approval. Unknown provider effects retain an explicit recovery state and never cause a blind new-key retry. A scheduled reconciler performs scoped lookup first and only retries demonstrably unsent work through the same write barrier. Define operator observation/escalation without exposing unreviewed repair endpoints.
