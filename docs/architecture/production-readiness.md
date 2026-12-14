# Production readiness and developer handoff

Current audit index (2026-10-20): [full-stack readiness report](../verification/PRODUCTION_READINESS_REPORT.md). The dated findings and original acceptance results below are historical; use the current index for focused repairs, remaining defects and new execution evidence. Production remains NO-GO.

## Document responsibility

This is the dated evidence/gap ledger and intern/mentor handoff for P00–P24 plus the
current frontend. It does not approve launch, invent operating values, replace
historic reports or grant deployment/financial authority. It depends on
[PROJECT_CONTEXT](../../PROJECT_CONTEXT.md), [BUSINESS_CONSTANTS](../../BUSINESS_CONSTANTS.md),
[request lifecycles](request-lifecycles.md) and the referenced validation sources.
Engineers, product/operations owners and mentors use it. [P24 checks](../../tests/test_p24_documentation.py)
verify document/command/source consistency; actual behavior needs the suites and
real acceptance described below. Review date: **2026-10-13**.

## Readiness decision

**Production and next release gate: BLOCKED.** Documentation completion is not
backend financial acceptance, managed recovery proof or approved promotion. Earlier
[backend acceptance](../qa/P00_P21_BACKEND_VALIDATION_REPORT.md) is REJECTED;
[P22](p22-validation.md), [P23](p23-validation.md) and
[frontend readiness](../../frontend/docs/frontend-readiness.md) retain their failures.
Their historical passing command counts describe those dates, not this checkout.

The root `scripts/` directory is currently absent. Existing tests/workflows/docs
expect its launcher/bootstrap, scanner, monitoring renderer, delivery/verifier and
backup/restore/manual-verification entrypoints. Python implementation modules and
frontend scripts are present; many backend operations modules are libraries without
CLI mains. Do not substitute `python -m` and claim execution. Fresh one-command local
bootstrap, full test collection, backend delivery/security/DR entrypoints remain
blocked until reviewed tools are restored and revalidated. Existing configured
Compose services can still be inspected/run through direct supported commands.

## Implemented scope versus future work

| Scope | Current standing |
|---|---|
| MVP P00–P06 | architecture/config/persistence/identity/domain/commerce read adapters implemented; actual platform contracts/URLs still needed |
| MVP P07–P14 | protected connection metadata/gateway/proposals/approval/paused publication/reconciliation helpers/campaign operations implemented; financial acceptance and trusted OAuth handoff incomplete |
| MVP P15–P21 | Celery sync/snapshots/profitability/advisory diagnosis/assistant/audit/admin/security/telemetry implemented with explicit operational prerequisites and known gaps |
| MVP P22–P23 | Docker/protected digest-promotion/recovery design and libraries; missing entrypoints, actual hosted/managed acceptance and security blockers remain |
| P24 | developer/API/schema/AI/lifecycle/incident/handoff documentation; validation does not repair unrelated production defects |
| Frontend F01–F05 | Atlas Studio seller UI/static packaging and simulated browser acceptance; local reads/history/error SSE supported, successful provider workflows and security release remain blocked |
| V1 candidates | optional P25 delivered-order conversion events, P26 recommendation-first rules, P27 load/performance work; require explicit product authorization and relevant safety acceptance |
| V2 candidates | optional P28 additional channel abstraction and measured scaling needs; no automatic commitment or currently implemented release |

Do not introduce Temporal, Kafka, Kubernetes, microservices, agent swarms, RAG or a
vector database to complete MVP documentation. The ADRs require measured replacement
triggers. A future automation rule cannot remove exact human financial approval.

## Capability acceptance matrix

| Capability | What can be verified now | What still blocks LIVE/production |
|---|---|---|
| API/SQL/Redis base | health/schema/tenant reads on the configured local Docker stack | bootstrap scripts absent; production operating values/infrastructure acceptance |
| Tenant/auth/security | fixed verifier, role/ownership tests, Redis admission, safe errors/headers | actual platform identity/revocation contract and whole security gate |
| Commerce facts | typed adapters and synthetic contract fixtures | real trusted URLs/service identity/media hosts/source schemas |
| Meta connection/reads | scoped metadata and gateway contracts | protected vault/resolver, trusted code exchange/account linking; no callback route |
| Proposal/approval/publication | deterministic/API/DB/provider-double tests | real eligible resources; D01/D04 and financial admission/recovery proof |
| Pause/resume | explicit keyed provider action and observed-state replay | fresh action-specific approval, stock/budget revalidation and durable action ledger gaps |
| Performance/profitability | disposable snapshot/accounting tests, local empty responses | actual Meta/Orders observations, attribution/COGS/config provenance and population |
| AI proposal/diagnosis | bounded structured/schema/grounding/provider-double evals | protected key, approved model/MAD tariff and D02/D03 cost safety |
| Assistant | thread/history/durable operation/error SSE/replay on real local stack | actual owned campaign data for successful explanation/metrics/advice; paid generation prerequisites |
| Reconciliation | scoped lookup and bounded worker helper tests | missing Celery schedule/composition and real remote-state acceptance |
| Observability | protected metrics/export/scrubbing tests | approved thresholds/windows/targets, alert delivery, D06 financial failure accuracy |
| Deployment/recovery | libraries/historical local proof | restored wrappers, same-digest protected staging/promotion/rollback, managed PITR/key/full-service DR |

An empty 200 list proves the route can read stored state. A 200 SSE with FAILED/not-found
proves safe error delivery/persistence, not a successful campaign explanation. Local
identity tokens are demonstration-only, never proof of real platform login. LIVE
requires normal provider-backed requests with authorized owned data and saved receipts.

## Known defects and source-confirmed gaps

| Finding | Owner / required proof |
|---|---|
| D01: approval consumption loses decision metadata, fails after remote creation | backend owner; real paused publication, reload consumed decision, same-key replay and crash-after-send reconciliation |
| D02: concurrent AI cost admission not atomic | backend/AI owner; overlapping real SQL reservations cannot exceed named seller daily ceiling |
| D03: failed structured proposal attempts not fully charged | AI/backend owner; all actual billed retry/failure usage durable, including no-saved-draft outcome |
| D04: full advertising stock minimum not freshly revalidated before mutation | backend/commerce owner; change stock between prepare and dispatch around named eligibility boundary, prove no remote write |
| D05: prior DB outage classification failure | backend/platform owner; latest actual stopped/unavailable DB curl evidence for protected critical routes; wrappers may have improved but no waiver without rerun |
| D06: failed post-dispatch publication telemetry omitted | observability/backend owner; real failure produces correct finite outcome counter and approved alert evidence |
| Pause/resume action safety gap | backend owner; fresh reviewed action approval/current eligibility and durable keyed intent/ambiguity acceptance |
| Reconciliation scheduler absent | worker/integrations owner; register bounded actual task/schedule and prove stale persisted operation reaches scoped lookup and correct outcome |
| Root operational scripts absent | engineering owner; restore reviewed tools; clean clone boot/default tests/security/delivery/real restore CLIs pass unchanged assertions |

D01–D06 are recorded in the earlier real acceptance report. The action/scheduler/tool
rows are current source/filesystem findings; P24 adds no product repair or permission
bypass for them. Independent recovery/AI/frontend successes do not erase this ledger.

## Configuration and external owner decisions

All numeric business limits are in BUSINESS_CONSTANTS and typed Settings. MVP values
are initial assumptions, including configurable delivery cost; revisit with measured
operations before production. No model, tariff, alert threshold, database capacity,
worker concurrency or request-body ceiling is approved merely by using a local fixture.

Owners must supply protected platform identity, database/Redis endpoints and capacity/
deadlines, private vault/resolver key custody, trusted commerce origins/schemas/identity,
media storage allowlist and Meta app/account/scopes/business review. OpenAI also needs
an explicit model, private key, integer MAD-centime input/output tariffs and version.
Pending thresholds/export queues/sampling/monitoring/recovery/delivery watchdogs must
be approved for enabled capabilities; required unset fields fail, not default silently.

Do not assume Meta app secrets placed in `.env` create an OAuth callback or a protected
vault. `META_TOKEN_VAULT_FACTORY` and `META_CREDENTIAL_RESOLVER_FACTORY` reference
trusted installed deployment implementations; `.env` strings are not those components.
Configuration URLs select origins, not arbitrary request paths or embedded credentials.
See [manual integration setup](../manual-integrations.md) and the safe inventory CLI
in the README. No real credentials should be sent in chat, docs or issue comments.

## Developer path and fixture policy

The [README](../../README.md) is the executable root entrypoint: clone the actual
repository, use Python/uv lock, preserve/create private `.env`, select one Compose
stack, configure required local operational inputs, start dependencies, migrate,
start API, then worker/Beat and run checks. Current one-command fresh-clone path is
explicitly blocked by missing tools; do not claim new developers need no inputs.
The already configured `.docker-local` workflow avoids manually installing SQL/Redis.

There is no checked-in supported production-data seed CLI. Disposable test fixtures
create owned resources and synthetic data; they are not copied into the developer's
existing database. A fresh local seller sees empty lists. Never insert arbitrary
APPROVED/PUBLISHED rows or credential links to make a demo look LIVE. The normal
API and external authorized references must create legitimate business data. For a
PFE demo use the frontend's labeled simulated fixtures and
[demo evidence](../../frontend/docs/PFE_DEMO.md), with LIVE/SIMULATED/BLOCKED visible.

## Verification commands and scope

From the root, with the lock synced, run the actual commands below. Keep exit statuses;
do not call a partial selection the full phase gate.

```bash
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest -q
uv run --locked pytest -q tests/test_p24_documentation.py
uv run --locked pytest -q tests/api tests/contract tests/ai_evals tests/unit/ai tests/security/ai
uv run --locked pytest -q -m database tests/integration tests/dr
uv run --locked pytest -q -m container tests/integration tests/security tests/resilience
```

The exact default pytest command currently stops collecting missing scanner/bootstrap
files. The explicit DB/DR selection still includes CLI cases that need the missing
restore wrappers. The container directory selection can still encounter the missing
security script during collection. These commands intentionally expose blockers;
restoring prerequisite files is required, not an ignored-test release recipe.
Focused available suites provide scoped evidence only. Docker tests allocate/dispose
test-owned PostgreSQL/Redis resources; never point them at the normal local DB.

## P24 evidence and applicability

The current validation checks links/anchors, executable module/file references,
operation/error/enum inventories, schema/migration/index metadata, prompt versions,
permission intent map and secret-safe runbook guidance. Corrupt in-memory documents
prove the verifier rejects broken links, undefined commands and stale contracts.
Source review traces approval/publication commit phases, analytics freshness and
actual Celery registration. No runtime policy, migration, provider call, metric,
financial mutation, deployment or production-data seed is introduced by P24.

| Test category | Applies and why |
|---|---|
| Document links/commands and architecture consistency | primary P24 behavior; linked targets and module/contract assertions plus actual local read probes |
| Invalid IDs/payloads, state transitions, missing config | P24 introduces no endpoint/state handler; existing API/domain/config regressions exercise the contracts described here; document verifiers reject stale/missing references |
| Empty/min/max budget/page/text boundaries | policy unchanged; existing boundary cases derive named limits; new docs select no numeric operating thresholds |
| Permissions/tenant/admin | no new access path; existing security/API cases plus doc/source intent map confirm unchanged authority |
| Dependency timeout/malformed/rate/expiry/partial outcome | no new external adapter; existing contract/AI/resilience suites retain actual simulated failure boundaries; live unavailable providers remain BLOCKED |
| Concurrency/idempotency/cancellation | documentation creates no business state; existing SQL/replay/task cases and commit-phase source review apply; known financial races remain release blockers |
| Real PostgreSQL/Redis | schema/retention/lease facts benefit from existing disposable integration suites; P24 adds no migration/schema change |
| Secrets/logs/metrics/performance | runbook/example review applies; no new logs/metrics/queries, so no invented instrumentation or load success; unchanged security/release scans still required |
| Deployment and full recovery | P24 does not perform cutover; prior exact-digest/managed recovery gates need actual authorized environment proof |

The `.env.example` formatting defect discovered during validation was corrected with
explicit user approval: quoted empty/bool values broke existing simple fixture parsing.
Decoded scalar values are unchanged; the empty media-host array uses its existing
Settings default. Real `.env` secrets and approved business limits were not changed.
This correction does not restore missing script files or resolve financial blockers.

### Executed results

Actual checks on 2026-10-13, with no external Meta/LLM calls, financial mutations,
production deployment or developer-database seed/reset:

| Command / selection | Observed result |
|---|---|
| `uv run --locked ruff check .` | PASS |
| `uv run --locked ruff format --check .` | PASS: 416 Python files formatted at the final quality run |
| `uv run --locked mypy src tests` | PASS: 292 source/test files |
| `uv run --locked pytest -q tests/test_p24_documentation.py` | PASS: 32 P24 cases, including corrupt links/commands/contracts and formatted-table mutation proof |
| P00 + P24 documentation selection | 83 passed, 2 failed: historical directory link and constant-reference checker conflating shell/example names with configuration |
| Exact default `uv run --locked pytest -q` | FAIL before execution: missing scanner/bootstrap helpers, 2 collection errors, 133 explicit marker deselections |
| Available default diagnostic selection | 1019 passed, 4 failed, 133 deselected; only the two import-blocked files omitted to expose remaining defects; not a full-suite PASS |
| Focused existing API/AI/security selection | PASS: 415 cases, 8 explicit database/container deselections |
| Available real PostgreSQL selection | 119 passed, 1 failed: actual capture/restore CLI cannot open missing create-backup script; 1004 deselected at that run |
| Available real Docker/Redis selection | PASS: 13 cases, 1111 deselected at that run |
| Documented local Compose reads | PASS: existing API/PostgreSQL/Redis healthy; Alembic reports current head; safe integration inventory shows absent providers and disabled model/live-write capabilities |
| Actual curl reads | PASS: 7 requests; health/live, health/ready and OpenAPI 200; unauthenticated campaigns 401; authenticated campaign/connection/proposal reads 200; empty stored lists remain empty |
| P24 public-file secret inspection | New guides/test have no detector candidates; one unchanged `.env.example` comment flagged as Basic Auth Credentials is the explicit placeholder `user:URL_ENCODED_PASSWORD@host/database`, not an actual credential; no baseline exception added |
| Unchanged full security entrypoint | FAIL: scanner script absent; no full-workspace/dependency/image security acceptance claimed |

Counts overlap across selections; do not add focused AI/documentation/DB cases to
aggregate default counts as extra executions of distinct behavior. The available
selection is diagnostic, not an instruction to ignore test failures for release.
Exact diagnostic commands use the normal pytest selection plus
`--ignore=tests/unit/test_docker_bootstrap.py --ignore=tests/security/test_scan_gate.py`;
all their failures remain independently reported. PostgreSQL/container selections
use `-m database`/`-m container` with those same two collection exclusions.

The focused passing run selected `tests/ai_evals`, `tests/unit/ai`, `tests/security/ai`,
`tests/api` and the existing headers/CORS/rate-limit/redaction/SSRF/tenant/approval/
campaign-IDOR security files. Actual local probes used the supported Compose files
and operations CLI, with private bearer capture and stdin curl configuration.
Sanitized working evidence is in `/tmp/p24-*.txt` and `/tmp/p24-local-curl.json`;
this dated table preserves the result after temporary files expire.

Two bounded validation corrections were made: the explicitly approved template
formatting described above and whitespace-tolerant P00 mutation helpers. The latter
previously failed to change the formatted constants table, leaving 18 existing
negative/boundary checks ineffective or failing. All their original assertions are
retained and now execute the intended mutations; two new adversarial cases cover
compact/aligned tables. No business constant, production module or migration changed.
After those corrections the diagnostic default failures fell from 22 to 4.

### P24 validation summary

```text
Implementation: FAIL
Unit Tests: FAIL
Integration Tests: FAIL
Security: FAIL
Architecture: PASS
Regression: FAIL
Overall: FAIL
```

Architecture PASS is the P24 documentation/source consistency review, including
explicitly documented current composition exceptions; it does not certify perfect
pre-existing layer purity or financial release readiness. All eight requested guides
and the README/overview integration exist and their new link/command/source checks
pass. Overall FAIL means the required complete prerequisite/regression/release gates
remain blocked; no next phase is approved by this record.

Problem: Implementation and Unit Tests cannot meet the clean-clone/full-default gate.
File: README; missing root bootstrap/security entrypoints; existing bootstrap/scanner tests.
Root cause: P23/local operational prerequisite tools are absent; full default pytest
cannot even collect. Existing configured Docker services do not repair a fresh clone.
Required fix: Restore the reviewed root operational tools in their bounded owner task;
prove generated configuration preserves secrets/limits and performs actual worker health.
Test that proves the fix: Existing bootstrap/scanner assertions and exact default
pytest pass without collection exclusions; clean clone starts migrated API/worker/Beat.

Problem: Integration Tests fail at real backup capture/restore CLI.
File: [DR tests](../../tests/dr/test_restore_procedure.py), missing backup/restore entrypoints,
[recovery implementation](../../src/marketing_ai/operations/recovery.py).
Root cause: Real GPG/PostgreSQL behavior passes through library cases, but the tested
operator command file cannot be opened. Managed full-service recovery remains unproven.
Required fix: Restore reviewed private-input CLI wiring and obtain managed key/PITR/
cutover/reconciliation evidence without relaxing configured RPO/RTO.
Test that proves the fix: Existing actual capture/restore CLI case and full database
selection pass; DR01 measured representative full-service recovery meets named objectives.

Problem: Security cannot pass the required full gate.
File: Missing security entrypoint, existing security workflow/test, historical
[P22 security findings](p22-validation.md) and [frontend image receipt](../../frontend/docs/frontend-readiness.md).
Root cause: The unchanged scanner entrypoint is absent; prior whole-workspace candidates,
exact-image vulnerability and hosted acceptance remain unresolved/unretested.
Required fix: Restore the reviewed gate, review/redact candidates individually, resolve
supported exact-image findings and rerun unchanged audit/scan policy. Never exclude
files, ignore advisories or bulk-accept a baseline to manufacture PASS.
Test that proves the fix: Full scanner, locked dependency audit and the exact functionally
retested candidate image pass the existing gate, with protected deployment evidence.

Problem: Regression retains four failing available cases, plus collection failures.
File: [P00 documentation checks](../../tests/test_p00_documentation.py),
[historical live setup](../manual-live-setup.md),
[historical curl guide](../manual-backend-curl.md),
[deployment CLI test](../../tests/integration/deployment/test_release_gates.py),
[DR CLI test](../../tests/dr/test_restore_procedure.py).
Root cause: Historical directory link fails the file-only checker; the older constant
reference inventory misses combined field declarations and mistakes illustrative
shell/unsupported keys for Settings; missing deploy/restore wrappers fail CLI assertions.
Required fix: Repair historical link/reference classification with adversarial unknown-
constant coverage and restore reviewed wrappers; preserve every safety assertion.
Test that proves the fix: Full P00/P24 documents and exact default/DB/container suites
pass without omitted files; typo/broken-link fixtures still fail their verifiers.

Problem: Overall acceptance and production release remain blocked beyond documentation.
File: Earlier backend/P22/P23 reports and the known-defect ledger above.
Root cause: D01–D06, action-specific approval/revalidation/idempotency, reconciliation
registration, external integrations, security and protected delivery/managed recovery
acceptance are unresolved. Documentation cannot authorize or silently fix that scope.
Required fix: Assign and close each bounded finding with current normal-path financial,
provider-state, cost-concurrency, outage/telemetry and deployment/recovery evidence.
Test that proves the fix: Repeat rejected real backend acceptance and protected same-
digest staging/promotion/rollback plus managed recovery; retain explicit owner sign-off.

## Delivery and recovery gate

```mermaid
flowchart TD
    S[Reviewed source and lock] --> CI[Quality domain security AI database container gates]
    CI --> I[Immutable image candidate and provenance]
    I --> ST[GitHub protected staging on Docker host]
    ST --> SM[Actual smoke zero-spend workflow and monitored acceptance]
    SM --> AP[Reviewer approves same image digest and schema compatibility]
    AP --> PR[Manual protected production promotion]
    PR --> R[Retain previous accepted compatible backend and frontend pair]
    R --> RB[Authorized rollback or forward fix and read health verification]
    B[Encrypted backup and protected key custody] --> DR[Isolated managed restore and reconciliation proof]
    DR --> AP
```

This is the approved target, not proof those protected jobs ran. Backend workflows
reference absent delivery/security scripts. Protected environments/reviewers/host
secrets must exist and enforce manual same-digest promotion. No production action
is authorized by completing this guide. The frontend packages already tested bytes
and pairs exact artifacts with backend acceptance; its recorded strict image scan
still reports unresolved BusyBox CVE-2025-60876 matches. Verify the exact final
candidate with the unchanged scanner; historical counts are not current scan proof.

Managed PITR/WAL/base backup, independent encrypted retention/key recovery and a
representative full-service exercise remain unproven. Respect named RPO/RTO/retention/
drill objectives. A logical restore or healthy API cannot satisfy full-service recovery
or reconcile remote Meta changes made since the restored point. Fence writes before
cutover; preserve approvals/cost/executions and use scoped remote reconciliation.

## Intern handoff checklist

- [ ] Read context/constants, architecture/lifecycles, API/schema and all three AI guides.
- [ ] Explain verified seller scope, platform-admin capability and PostgreSQL/Redis authority.
- [ ] Walk from authorized facts to graph output to exact human decision to PAUSED provider
  objects; identify each SQL commit and the crash/ambiguity boundary.
- [ ] Explain delivered-order profitability, missing metrics/cohort corrections and why
  Meta purchase conversions do not determine profit.
- [ ] Reproduce the supported local setup without overwriting private configuration/data;
  document missing fresh-clone tools rather than masking them.
- [ ] Run locked checks and focused integrations; retain sanitized exit-status evidence.
- [ ] Demonstrate scoped 401/403/404 and local persistence/error SSE/replay; label empty
  data and synthetic fixtures honestly.
- [ ] Inventory missing external/settings/tool prerequisites and D01–D06/action/scheduler
  gaps, with concrete source references and the proof needed to close each.
- [ ] Deliver no tokens, private `.env`, keyrings, raw orders or paid/provider side effects
  in public artifacts; explain incident triage using safe request/operation identifiers.

## Mentor and owner sign-off checklist

- [ ] Review code/diagram/API/schema consistency and meaningful verifier failures.
- [ ] Restore/review operational entrypoints and pass actual clean-clone/default/security/
  delivery/restore assertions; do not approve on a focused passing selection.
- [ ] Assign platform commerce/identity/Meta integration and policy/model/tariff owners.
- [ ] Repair financial defects in bounded tasks with real SQL/provider-state evidence;
  repeat rejected acceptance and register/prove reconciliation scheduling.
- [ ] Approve production capacity/body/worker/alert/recovery/delivery settings centrally.
- [ ] Obtain exact-image security/provenance, protected staging/promotion/rollback and
  full-service managed recovery proof; record current accepted frontend/backend pair.
- [ ] Sign dated MVP readiness with evidence and remaining scope. No future architecture
  change or autonomous financial authority is implied by an intern's demonstration.
