Validation: P19 — Immutable audit, admin write control and notifications

Implementation: PASS
Unit Tests: PASS
Integration Tests: PASS
Security: PASS
Architecture: PASS
Regression: PASS
Overall: PASS

Reviewed on 2026-10-05 against the supplied implementation prompt, P19 testing/validation prompts in the supplied complete prompt library, PROJECT_CONTEXT.md and BUSINESS_CONSTANTS.md. This gate covers repository/local behavior; it does not claim live Meta acceptance or production privilege/operational rollout.

## Acceptance evidence

| Criterion | Evidence |
|---|---|
| Immutable audit through application interfaces | Audit adapter has append/list only; no audit mutation routes. Real non-superuser PostgreSQL owner UPDATE/DELETE/TRUNCATE attempts are rejected by triggers. |
| Valid writes blocked | Valid publication, pause/resume and lookup-confirmed reconciliation retry are denied before the gateway. Default HTTP pause with a real owned published campaign/connection is denied while disabled, works after enabling, and retains actor/request evidence. All raw write transports also fail closed with no port or denied control. |
| Enable/disable audited | The changed control/version and explicit HUMAN audit commit atomically. Concurrent identical retries produce one changed-state event. Bootstrap has SYSTEM evidence. Rollback removes the uncommitted toggle and audit together. |
| Notifications isolated | Actual SQL list/cursor/acknowledgement queries scope seller ID. Foreign/missing rows/cursors fail without disclosure; platform flag does not bypass seller scope. HTTP verifies 401/403/404 behavior. |

## Implementation and architecture review

Three SQL tables and migration `0011_audit_notifications` implement the ledger, singleton authority and owned messages. Sensitive source inserts/updates/deletes append selected safe fields and SHA-256 state hashes. Actor/request attribution uses trusted session metadata and transaction-local settings, reinstalled after each phased commit and cleared on pooled connection reuse. AI generation/recommendations receive AI provenance; cost-bearing assistant operations are included without copying conversation text.

Application ports separate admin authorization, write admission, audit construction and dashboard communication from SQL and HTTP. Current write use cases check immediately before dispatch. Recovery retains lookup/read repair while gating creation retries. Missing admission ports are errors, never allowed fallbacks. The raw Meta mutation adapter adds the same mandatory admission boundary before credentials/network use.

A shared SQL lock lasts through the financial transaction; exclusive admin updates serialize with it. The entire control read and lock wait have configured deadlines. Successful disable acknowledgement drains admitted transactions. A timeout is not an acknowledgement. Version comparisons prevent stale conflicting updates; immediate identical replay is safe.

Admission evidence commits in a separate short bounded transaction before dispatch, without object FKs that could block on the caller's uncommitted source row. An admission is not success. Its evidence survives caller rollback; audit-storage failure prevents the external attempt. Source-state events and publication/recommendation notifications remain atomic with the source transaction.

Notifications use fixed kinds and display strings; unique `(seller_id, dedupe_key)` rows are inserted with conflict-ignore. Expiry/control discovery is seller-scoped and bounded on feed access; notified expiries are excluded before LIMIT so additional batches make progress. Keyset anchors are owned, reads use configured bounds and acknowledgement locks an owned row once. Relevant indexes avoid per-row queries and unbounded API pages. No Redis fallback, generic raw tool endpoint or new package/business setting was added.

Control logs contain fixed lifecycle names without identity/text/credentials. Admission counters and latency histograms label only allowed/disabled/unavailable outcomes. Existing Meta adapter metrics retain their contract; production metrics export remains a later observability responsibility.

## Failure, boundary and applicability review

| Case | Result / applicability |
|---|---|
| Missing/malformed/extra payload fields | Strict control body rejects authority injection, string booleans, boolean/nonpositive versions and extra fields; malformed notification IDs/cursors fail validation. |
| Empty/min/default/max/above-max pages | Named configured bounds enforced by application; real keyset pages are disjoint and complete. |
| Missing authentication / insufficient permission | 401/403. Ordinary seller admin and platform flag without explicit capability cannot use controls. |
| Foreign notification/anchor/acknowledgement | Actual owned queries return empty/not-found and never mutate the foreign row. |
| Duplicate/concurrent control update | Shared authoritative row plus optimistic version; one changed-state audit; conflict for stale opposite state. |
| Duplicate/concurrent notification producer | SQL uniqueness prevents duplicate logical delivery; expiry keys remain stable across PostgreSQL session timezones. Read timestamps remain stable across retry. |
| Control/audit database unavailable, missing or timeout | Canonical dependency error before Meta. Tests rename the authoritative table or audit table in disposable DBs; a missing row likewise denies. |
| In-flight request versus disable | Disable waits for shared admission; successful acknowledgement denies later admission. Configured lock/read timeout cannot falsely report disabled. |
| Caller rollback / cancellation / process death | Committed admission survives outer rollback. Existing cancellation and publication/recovery suites remain regression evidence. Admission alone does not establish provider outcome. |
| Safe diffs, token/model/seller text | Secret seller/AI/diagnosis canaries excluded from audit diffs and notifications. Token resolution is never reached on denied transport. |
| Budget/stock boundaries | Relevant through existing policy/publication tests; P19 introduces no budget-change feature or stock eligibility calculation. The grounded P17 stock-risk signal creates advisory communication only. |
| Oversized seller/model inputs | Existing P10/P17/P18 limits remain relevant regression evidence; P19 does not accept raw seller/model text in control/notification payloads. |
| Rate limit / expired credential / malformed provider / partial success | Relevant to the existing transport/publication/recovery suites. Explicit allowed-control doubles keep those provider branches under test. New denial is checked separately from attempted external ambiguity. |
| Redis unavailable | P19 authority and messages use PostgreSQL only. Real Redis/container regressions still run; no new broker-dependent behavior is introduced. |
| Retention | Audit rows survive source deletion; no unrelated numeric retention value is invented. General audit/notification archive policy remains a production ownership decision. |

## Verification results

| Check | Result |
|---|---|
| Ruff lint/format | PASS; 317 Python files formatted |
| Strict mypy | PASS; 252 source files |
| P19 API/application/transport tests | 25 passed |
| P19 disposable PostgreSQL/HTTP tests | 16 passed |
| Full default regression | 762 passed, 90 deselected |
| Full database regression | 85 passed, 767 deselected |
| Container/real Redis regression | 5 passed, 847 deselected |
| P00 documentation contracts | 53 passed; P19 chapter has 24 sections and syntax-checked manual Bash blocks |

No critical case was skipped. Marker deselections are executed by the separate database/container commands. Prior route/table inventory assertions retain exact membership; the migration inventory compares sorted names because PostgreSQL catalogue return order is not a schema invariant. Empty-to-head, metadata check, downgrade-to-base and re-upgrade remain required regression checks.

## Deployment conditions and limits

Runtime composition must provide the current unit's authoritative control to every real Meta write adapter. Existing provider/vault/commerce composition and live Meta key/lookup acceptance still need deployment configuration; local controlled transport tests do not claim live provider behavior.

Independent admission needs an additional pooled connection while the financial transaction holds its barrier. Size available pool capacity and write concurrency against this requirement and migration/admin headroom. Saturation fails closed under the configured deadline; it never admits a write without audit.

Database owner/superuser DDL can alter immutability protections; production needs separate runtime/migration roles and operational custody. P19 does not implement an external cryptographic ledger, automatic retention/archive policy, push/email delivery, undo of an in-flight Meta request, or a new status-action crash-recovery ledger. Existing publication ambiguity remains reconcilable; inspect admission and durable state rather than automatically resending.

Earlier fresh resume-stock checks and enforced campaign action rate limiting are still separate documented gaps. P19 does not weaken existing approval, ownership or financial policy to satisfy its tests.
