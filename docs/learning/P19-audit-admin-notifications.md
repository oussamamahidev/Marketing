# P19 — Immutable Audit, Emergency Write Control and Dashboard Notifications

## 1. What We Built

This phase adds an authoritative record of sensitive operations, an emergency control for Meta writes, and a seller notification feed. Earlier phases stored proposals, approvals, publication attempts and recommendations, but did not provide an immutable audit ledger or a global emergency barrier.

The audit ledger stores actor/seller/object UUIDs, safe state changes and hashes, request IDs, approval/execution references, provenance and timestamps. Normal application interfaces cannot edit or remove its rows; PostgreSQL also rejects ordinary UPDATE, DELETE and TRUNCATE operations against it. Sensitive source-table changes and their audit rows commit together.

The platform control disables new publication, pause, resume and creation-reconciliation writes. It does not revoke OAuth connections, change campaign budgets, pause existing Meta campaigns or stop reads. Notification rows communicate persisted events without taking authority over those events.

```text
P11–P18: owned decisions, executions, read models and assistant work
    ↓
P19: durable audit admission + transaction audit + authoritative write barrier
    ↓
Admin emergency control and seller-owned dashboard notifications
    ↓
Later hardening and observability can consume these controls and records
```

## 2. Objectives of This Phase

| Requirement | Implementation | Why it matters |
|---|---|---|
| Functional audit trail | `AuditService`, `AuditRepository`, SQL source-table triggers | Financial and authorization state has durable evidence |
| Emergency control | One `write_controls` row; `AdminControls`; application and transport checks | Every current Meta write path fails closed |
| Dashboard notifications | Controlled notification kinds, durable dedupe keys, owned feed/acknowledgement | Retries do not multiply messages or cross tenants |
| Architecture | Application protocols; infrastructure SQL adapters; thin HTTP handlers | Policy and transport cannot become interchangeable authorities |
| Security | Platform flag **and** `ads.admin`; safe audit projection; no audit mutation endpoint | An ordinary seller administrator cannot control the platform |
| Reliability | Shared/exclusive SQL locks; version checks; separate committed admission evidence | Acknowledged disable drains admitted transactions; attempts survive outer rollback |
| Testing | Real disposable PostgreSQL and HTTP/typed-port tests | Database behavior, ownership and failure states are proven together |

All page sizes and deadlines come from existing centralized settings. P19 introduces no new business limits, packages or deployment infrastructure.

## 3. Files Created

Paths below are relative to the repository root.

| File | Purpose | Layer | Used By |
|---|---|---|---|
| `src/marketing_ai/application/audit/service.py` | Safe state/event records and append port | Application | Decision/control/action composition |
| `src/marketing_ai/application/audit/__init__.py` | Audit package boundary | Application | Imports |
| `src/marketing_ai/application/admin/controls.py` | Admin authorization and write-control contract | Application | Admin HTTP and write use cases |
| `src/marketing_ai/application/admin/__init__.py` | Admin package boundary | Application | Imports |
| `src/marketing_ai/application/notifications/service.py` | Typed kinds, feed bounds and acknowledgement | Application | Notification HTTP |
| `src/marketing_ai/application/notifications/__init__.py` | Notification package boundary | Application | Imports |
| `src/marketing_ai/infrastructure/database/models/audit.py` | Audit and control ORM models | Infrastructure | Repositories/Alembic |
| `src/marketing_ai/infrastructure/database/models/notifications.py` | Notification ORM model | Infrastructure | Repository/Alembic |
| `src/marketing_ai/infrastructure/database/repositories/audit.py` | Append/read adapter, SQL barrier and durable admission | Infrastructure | HTTP services and Meta write composition |
| `src/marketing_ai/infrastructure/database/repositories/notifications.py` | Deduplicated creation, refresh, keyset feed and read acknowledgement | Infrastructure | `Notifications` |
| `src/marketing_ai/api/v1/admin.py` | Protected control read/update endpoints | Presentation | API router |
| `src/marketing_ai/api/v1/notifications.py` | Seller feed and controlled display text | Presentation | API router |
| `migrations/versions/0011_create_audit_notifications.py` | Tables, indexes, immutability and producer triggers | Infrastructure | Alembic |
| `tests/integration/audit/test_audit_immutability.py` | Real SQL immutability, atomicity, admission, notification and HTTP tests | Tests | Database suite |
| `tests/api/test_admin_controls.py` | RBAC, schema, application and transport denial tests | Tests | Default suite |
| `tests/api/test_notifications.py` | Feed permissions, ownership, acknowledgement and bounds | Tests | Default suite |
| `tests/support/controls.py` | Explicit allowed-control double for isolated older tests | Tests | Existing application/transport suites |
| `docs/learning/P19-audit-admin-notifications.md` | Theory, code explanation and manual workflow | Documentation | Developer |
| `docs/architecture/p19-validation.md` | Acceptance/review evidence and deployment limits | Documentation | Reviewer |

### `application/audit/service.py`

**Purpose:** expose a narrow append contract and distinguish safe metadata from an arbitrary payload. **Responsibility:** construct `AuditEvent` from `SafeState` values. **Must NOT do:** accept an HTTP audit body, edit old events, fetch credentials, or authorize a financial action. **Main components:** `AuditSource`, `SafeState`, `AuditEvent`, `AuditWriter`, `AuditService`. **Dependencies:** standard library only. **Used by:** explicit approval/action/control recording and the SQL adapter.

### `application/admin/controls.py`

**Purpose:** specify strong admin access and mandatory write admission. **Responsibility:** require the verified platform-admin flag together with `Permission.ADS_ADMIN`; validate the intended update; call `ControlStore`. **Must NOT do:** manufacture platform privileges, choose a Redis fallback, or invoke Meta. **Main components:** `ControlState`, `WriteAuditContext`, `WriteControl`, `ControlStore`, `require_writes`, `authorize_admin`, `AdminControls`. **Dependencies:** principal/permission values and canonical application errors. **Used by:** admin routes, publication, status actions, reconciliation and mutation transport.

### `repositories/audit.py`

**Purpose:** implement SQL authority and append-only audit access. **Responsibility:** append/list audit records, read/lock the singleton control, record durable admissions and serialize updates. **Must NOT do:** expose audit editing or treat an admission as Meta success. **Main components:** `AuditRepository`, `ControlRepository`, fixed-label admission metrics. **Dependencies:** application records/ports, SQLAlchemy, configured deadline supplied by composition. **Used by:** the default HTTP composition and deployment-composed Meta clients.

### Notification service, model and repository

**Purpose:** provide seller dashboard communication. **Responsibility:** map fixed kinds to fixed display messages, deduplicate event deliveries, enforce owned reads and acknowledgement, and bound pages. **Must NOT do:** copy a raw provider response, replay a publication, approve advice, or expose dedupe keys to the browser. **Main components:** `NotificationKind`, `Notification`, `NotificationPage`, `NotificationStore`, `Notifications`, `NotificationModel`, `NotificationRepository`. **Dependencies:** the service knows the port; the SQL repository implements it; presentation owns wording. **Used by:** the two notification routes and transactional SQL producers.

### Migration and API modules

**Purpose:** register the schema/security boundary and expose the approved operations. **Responsibility:** migration owns DDL; routes parse/authenticate, call application services and commit the request transaction before reporting success. **Must NOT do:** run migrations on app import, provide audit mutation routes, or perform Meta calls from an admin handler. The three test files verify these responsibilities through typed ports and real PostgreSQL.

## 4. Files Modified

| File | What Changed | Why |
|---|---|---|
| `application/campaigns/publish.py` | Write admission immediately before dispatch; disabled execution gets a definite failure | A valid approval cannot bypass the emergency control |
| `application/campaigns/pause.py` | Mandatory admission with owned actor/object/approval/execution context | Protect status mutations and record attempts |
| `application/campaigns/resume.py` | Responsibility mapping reflects the inherited control | Resume uses the same guarded core |
| `application/campaigns/reconcile.py` | Gate only the lookup-confirmed creation retry | Observational repair continues while writes are disabled |
| `application/proposals/decide_approval.py` | Explicit safe audit event for a changed human decision | Preserve attribution without raw proposal text |
| `api/v1/campaign_proposals.py` | Compose SQL audit and write-control dependencies | Default publication/decision flow uses authoritative adapters |
| `api/v1/campaigns.py` | Durable SQL action audit replaces logging fallback; compose write control | Successful and replayed actions have audit evidence |
| `api/v1/router.py` | Register admin and notification routers | Expose the new typed endpoints |
| `api/dependencies.py` | Save verified principal and transaction audit context | SQL triggers receive trusted actor/request metadata |
| `api/error_handlers.py`, `core/errors.py` | Add canonical `META_WRITES_DISABLED` / HTTP 503 | Present a controlled reason for blocked writes |
| `core/logging.py` | Allow fixed control lifecycle event names | Safe formatter recognizes events without logging secrets/IDs |
| `infrastructure/database/session.py` | Transaction-local audit context hook | Context survives phased commits, never leaks through pooled connections |
| `infrastructure/integrations/meta/mutations.py` | Fail-closed control at all three raw write transports | Direct adapter use cannot silently omit admission |
| `migrations/env.py` | Register the two new model modules | ORM metadata and migration head agree |
| `tests/unit/test_database.py` | Add three tables and the new head assertion | Schema inventory tracks P19 |
| `tests/unit/test_imports.py`, `tests/integration/test_container.py` | Add new routes while preserving old route assertions | Imports/OpenAPI/container regressions cover integration |
| `tests/integration/database/test_migrations.py` | Extend table inventory | Empty-to-head and downgrade/re-upgrade remain checked |
| `tests/unit/campaigns/test_publish_preconditions.py`, `tests/resilience/test_meta_timeout_after_create.py` | Explicit allowed-control double in isolated older fixtures | Their policy/recovery rules remain under test after the mandatory gate |
| `tests/security/test_campaign_idor.py` | Explicit allowed-control double | Preserve earlier ownership/state tests |
| `tests/integration/campaigns/test_campaign_read_repository.py` | Use real SQL control for concurrent pause | Preserve production admission behavior in the real transaction test |
| `tests/contract/meta/test_meta_publish_contract.py`, `tests/contract/meta/test_meta_campaign_action_contract.py` | Explicit allowed-control double | Keep testing actual adapter timeout/token/schema behavior |
| Root `README.md`, learning `README.md`, `PROJECT_GUIDE.md`, `PROMPT_ROADMAP.md` | P19 navigation, status and current behavior | Earlier roadmap descriptions must not call implemented controls future work |
| `docs/architecture/non-functional-requirements.md` | Document the implemented disabled-write error in the canonical table | Error-code references and runtime mappings agree |

No earlier assertion was removed to make P19 pass. Test doubles explicitly grant only the new admission port; production composition grants no implicit permission or fallback.

## 5. Architecture Explanation

```text
Verified HTTP principal
    │
    ├── Admin route → AdminControls → ControlStore
    │                                  ▲
    │                           ControlRepository → singleton SQL row
    │                                  │
    │                           same-transaction toggle audit
    │
    ├── Financial use case → require_writes(WriteAuditContext)
    │                                  │
    │                       shared SQL barrier + committed admission audit
    │                                  │
    │                       typed Meta gateway → guarded mutation transport
    │                                  │
    │                       local state save → audit/notification triggers → commit
    │
    └── Notification route → Notifications → NotificationStore
                                                ▲
                                       NotificationRepository → seller-scoped SQL
```

Application protocols do not import PostgreSQL or FastAPI. Infrastructure imports those protocols to implement their contracts; presentation constructs the adapters. Redis has no role in write-control authority or notification delivery. An LLM can create advisory data, but cannot toggle the control, acknowledge another tenant's message, consume an approval or obtain a write port through seller text.

## 6. Request / Data Flow

### Admin update

1. Validate the platform-signed identity.
2. Require both admin signals before constructing the SQL service.
3. Parse a strict boolean and positive expected version; reject extra fields.
4. Acquire the singleton row's exclusive lock under the configured deadline.
5. Compare version/state. A stale conflicting command returns 409; an identical immediately repeated change can replay its resulting state.
6. Change state/version and append the human audit event in the same transaction.
7. Commit before returning the new `ControlOut`.

### Financial dispatch

1. Preserve the existing seller/policy/approval/idempotency checks.
2. Acquire a shared control lock immediately before the write.
3. Commit a small admission/block audit event in a separate bounded transaction. Failure stops dispatch.
4. If disabled, perform no Meta call. If allowed, proceed through the typed gateway. The raw mutation adapter also requires a control port.
5. Keep the shared barrier until the caller commits/rolls back its financial transaction.
6. Persist the existing known/uncertain outcome. Source-table triggers append safe changes and applicable notifications atomically.

### Notification feed

1. Authenticate and require `ads.read`.
2. Derive seller ID from the principal, never from query/body input.
3. Discover a bounded set of expired owned connections and the currently disabled control version.
4. Insert with durable conflict-ignore keys.
5. Read a configured keyset page; return fixed presentation wording.
6. Commit newly discovered notifications. An acknowledgement locks only the owned row and preserves the original `read_at` on retries.

## 7. Theory You Need to Understand

### Append-only evidence

**Definition:** existing records can be read and new records appended; ordinary update/removal is prohibited. **Why:** mutable evidence cannot explain what actually happened. **Here:** there are no repository/API mutation methods, and PostgreSQL triggers reject normal mutation of audit rows. **Without it:** an action could be retrospectively rewritten as approved or successful. An owner/superuser able to change DDL can still disable protections; administrative database custody is a separate boundary.

### Transactional atomicity

**Definition:** related writes commit together or roll back together. **Why:** a state change without its audit evidence leaves a gap. **Here:** trigger-produced audit/notification rows share the source transaction; a control toggle and its explicit audit share a transaction. **Without it:** a failed commit could leave a success notification for a state that never committed.

### Admission versus outcome

**Definition:** permission to attempt work and evidence that work succeeded are different facts. **Why:** an external service cannot participate in a local SQL transaction. **Here:** an independently committed `_ADMITTED` event precedes dispatch; later transactional events show persisted state. **Without it:** rollback after external success would erase all evidence of a status attempt, or an admission might be misread as proof of success.

### Shared/exclusive locks

**Definition:** shared holders coexist, while an exclusive holder conflicts with them. **Why:** the check and the write must not race an acknowledged disable. **Here:** Meta write admission holds `FOR SHARE`; the admin update takes `FOR UPDATE`. **Without it:** one process could cache “enabled”, another acknowledge disable, and the first dispatch afterward. The barrier is scoped to these application/adapter paths, not somebody operating directly in Meta's UI.

### Optimistic versions

**Definition:** a command includes the state revision it expects. **Why:** an old admin page should not overwrite a newer decision. **Here:** `expected_version` is checked under a lock; changes increment `version`. **Without it:** a stale “enable” could silently undo an emergency disable.

### Idempotent event delivery

**Definition:** repeated delivery of one logical event has one durable effect. **Why:** jobs and requests can be retried. **Here:** notification uniqueness is `(seller_id, dedupe_key)` and INSERT uses conflict-ignore. **Without it:** every retry could create another dashboard message. Separate attempts may produce multiple audit admission events; that is evidence of multiple attempts, not duplicate business execution.

### Tenant scope and least privilege

**Definition:** all owned access is constrained by the verified tenant and required capability. **Why:** knowing a UUID is not permission. **Here:** notification list/cursor/acknowledgement queries include seller ID; global administration requires a platform flag plus explicit permission. **Without it:** a seller admin could change platform behavior or use another tenant's notification UUID.

### Safe projections

**Definition:** retain a selected set of facts, rather than redact an arbitrary raw document after copying it. **Why:** deny-list redaction misses new secret fields. **Here:** SQL retains selected state/money/usage metadata and SHA-256 state hashes; notification wording comes from a fixed map. **Without it:** OAuth references, seller instructions, provider error bodies or model text might be copied into operational evidence.

## 8. Practical Implementation Explanation

`require_writes` rejects a missing port. This is intentional: a newly constructed publication/action/reconciliation service cannot quietly bypass P19. Unit fixtures must explicitly provide `AllowedWrites`; default HTTP composition provides `ControlRepository`. A real `MetaMutationClient` must likewise receive the authoritative control for its active unit of work.

`ControlRepository._row` uses the singleton primary key, refreshes ORM state instead of reusing a stale identity-map value, and bounds the entire read with `DATABASE_READINESS_TIMEOUT_SECONDS`. PostgreSQL lock timeout uses the same setting. `_record_admission` borrows another connection for a short audit transaction; it creates no FK to an uncommitted source object, so it does not block on the caller's draft/execution row.

Budget/stock/approval validation remains in the existing use cases. Publication catches a definite administrator disable separately from gateway ambiguity and records `FAILED` with `META_WRITES_DISABLED`; that attempt consumes its approval under the existing definite-failure logic. Control/audit unavailability prevents dispatch and propagates a dependency error. Reconciliation performs lookup and observed-state repair first; only creation after confirmed absence needs admission.

The migration's `record_sensitive_change` trigger captures inserts, updates and deletes on financial/authorization tables. Old/new state hashes explain changes beyond the selected safe fields without copying text. AI proposal generation and persisted recommendation rows have AI provenance. Cost-bearing assistant operations are audited; read-only assistant history is not copied into the ledger.

`notify_campaign_change` creates publication outcome and validated recommendation/stock notifications in the source transaction. Expiration advances with time without a row update, so `NotificationRepository.refresh` derives it on dashboard access. Refresh excludes already-notified expiries before applying the batch limit, allowing later pages to discover additional expired connections. Expiry keys use the UTC epoch instant, so different PostgreSQL session timezones cannot duplicate the same expiry notification.

## 9. Important Classes, Functions, Interfaces, and Schemas

| Name | Type | File | Responsibility |
|---|---|---|---|
| `SafeState` | Immutable record | `application/audit/service.py` | Explicit safe event fields |
| `AuditEvent`, `AuditSource` | Record/enum | Same | Attributable append evidence |
| `AuditWriter`, `AuditService` | Protocol/service | Same | Narrow append contract and event construction |
| `WriteAuditContext`, `WriteControl` | Record/protocol | `application/admin/controls.py` | Owned dispatch context and admission |
| `AdminControls`, `authorize_admin` | Use case/policy function | Same | Strong global authorization |
| `ControlRepository` | SQL adapter | `repositories/audit.py` | Barrier, versioned state and durable admission |
| `AuditRepository` | SQL adapter | Same | Append/list only |
| `ControlBody`, `ControlOut` | HTTP schemas | `api/v1/admin.py` | Strict update and selected output |
| `NotificationKind`, `Notifications` | Enum/use case | `application/notifications/service.py` | Fixed kinds and bounded owned workflow |
| `NotificationRepository` | SQL adapter | `repositories/notifications.py` | Uniqueness, cursor and acknowledgement |
| `NotificationOut`, `NotificationListOut` | HTTP schemas | `api/v1/notifications.py` | Fixed wording and selected metadata |
| `_audit_context` | SQLAlchemy transaction hook | `database/session.py` | Transaction-local trusted attribution |
| `safe_audit_state`, `record_sensitive_change`, `notify_campaign_change` | PostgreSQL functions | P19 migration | Atomic safe projections and producers |

## 10. Database Changes

Migration head becomes `0011_audit_notifications`, descending from `0010_assistant_threads`.

`audit_events` has UUID identity, optional actor/seller/object/request/approval/execution UUIDs, controlled action/object/source strings, JSONB before/after projections and a timezone-aware timestamp. A source check admits HUMAN/AI/SYSTEM. Indexes support seller/time and object/time reads. Source references deliberately have no FK/cascade: deleting a source object must not erase audit evidence.

`write_controls` has a primary-key singleton reserved for Meta writes, a non-null boolean, a positive integer version and update timestamp. The migration initializes writes enabled to preserve existing deployment behavior, with a SYSTEM bootstrap audit event. Missing row/table or unreadable authority denies writes; there is no implicit recreation in runtime code.

`seller_notifications` has UUID identity, non-null seller UUID, controlled kind, optional object UUID, stable dedupe key, creation timestamp and optional read timestamp. A kind check rejects unsupported values; seller/key uniqueness enforces retry safety. Composite indexes support feed and unread reads. Objects are references for navigation; the source endpoint must independently enforce ownership.

```text
Owned source rows ── transactional triggers ──> audit_events (retained evidence)
      │
      └── execution/recommendation outcomes ──> seller_notifications

write_controls (one global row)
      ├── shared locks: admitted financial transactions
      └── exclusive lock: admin change + same-transaction audit
```

Audited sources are `campaign_drafts`, `approvals`, `campaign_executions`, `meta_connections`, `meta_ad_account_links`, `campaign_recommendations`, and cost-bearing `assistant_operations`. The source-table trigger is not installed on `audit_events`, avoiding recursive auditing.

There is no invented audit/notification retention policy. P18 history cleanup does not delete audit rows. Dashboard pages are bounded, but the durable audit/notification tables require production capacity planning and an explicitly owned retention/archive policy.

## 11. API Changes

| Endpoint | Purpose | Authorization | Input / output |
|---|---|---|---|
| `GET /api/v1/admin/meta-write-control` | Inspect global state | Verified platform admin + `ads.admin` | `{disabled, version, updated_at}` |
| `PUT /api/v1/admin/meta-write-control` | Disable/enable new writes | Same, checked again in application | Strict `{disabled, expected_version}` → current state |
| `GET /api/v1/notifications` | Owned dashboard page | `ads.read` | Optional `cursor`, `limit`, `unread_only` → `{items, next_cursor}` |
| `POST /api/v1/notifications/{notification_id}/read` | Acknowledge an owned message | `ads.read` + owned lookup | Selected notification with stable `read_at` |

Successful calls return 200. Missing authentication returns 401; insufficient capability or an ordinary seller admin returns 403; foreign/missing notification or cursor returns 404; stale conflicting control revision returns 409; malformed/schema/page errors return 422; control authority failure or blocked status write returns 503. Canonical error responses include request IDs.

An admitted publication is still an execution workflow: definite disable is represented by its persisted failure code instead of a fabricated external timeout. Its response follows the existing publication endpoint's execution contract. No audit update/delete endpoint or arbitrary admin Meta tool endpoint was added.

## 12. Security Considerations

The platform-admin flag is accepted only from the verified identity contract. A seller's `ads_admin` role alone grants no global control. A platform flag alone grants no advertising permission. Both HTTP dependency and `AdminControls` enforce the combination.

Notification queries scope list rows, cursor anchors and acknowledgement rows by seller ID. Even a platform administrator using a seller endpoint remains in the identity's seller scope. Query/body IDs cannot replace that scope.

Safe diffs omit seller instructions, AI proposal/diagnosis text, credential references, OAuth state, token values and customer data. Whole-state hashes retain change evidence; they are not raw payloads. Actor/seller identifiers belong in the authorized audit record; control logs and metrics omit those IDs and use fixed event/outcome names.

Immutability protects normal runtime DML, including ORM updates. It does not claim protection against a privileged operator changing DDL or accessing database backups. Use separate migration/runtime roles and controlled database administration in production. The code provides no public audit append API.

Control and audit checks occur before token resolution/network dispatch in the raw adapter. SQL failure, a missing control port or an absent control row does not choose “enabled” as a fallback. AI text never becomes a platform-control command or a financial approval.

## 13. Error Handling

| Failure | Expected Behavior | Why |
|---|---|---|
| Missing/untrusted identity | Canonical 401 | No seller/global capability established |
| Ordinary seller admin or platform flag without `ads.admin` | 403 before control access | Explicit least privilege |
| Extra fields/string boolean/nonpositive version | 422 | No authority fields from body |
| Stale conflicting control update | 409 | A stale page cannot overwrite a newer revision |
| Control missing/unavailable/read timeout | `DEPENDENCY_UNAVAILABLE`; no Meta dispatch | SQL remains authoritative |
| Audit admission unavailable/timeout | Same; no Meta dispatch | Evidence must be durable before an attempt |
| Effective disable | `META_WRITES_DISABLED`; no Meta dispatch | Definite pre-write denial, not an ambiguous attempted write |
| Disable lock timeout | No successful acknowledgement; state must be read/retried | Existing work is not pretended cancelled |
| Foreign notification/cursor | 404 | No tenant disclosure |
| Retried producer/acknowledgement | No duplicate logical message; preserve `read_at` | Unique keys and row locks |
| Meta timeout/partial outcome | Existing P12/P13/P14 uncertainty handling | Audit admission does not prove external completion |
| Caller rollback after admission | Committed admission remains; transactional state events roll back | Distinguish attempted work from durable state |

Database authority errors at admission translate to application errors and then the existing HTTP mapper. Administrative commit ambiguity must be resolved by re-reading the control version. P19 does not automatically replay an external mutation after an uncertain outcome.

## 14. Testing Strategy

### Unit and API tests

`test_admin_controls.py` exercises real admin authorization with a store port, strict request bodies and version conflicts. It reuses valid existing application fixtures to prove that publication, pause/resume and reconciliation retry cannot reach Meta when denied. Reconciliation with an already-observed result still repairs local state. Raw transport tests deny each of the three methods before resolving credentials or sending HTTP, including missing configuration.

`test_notifications.py` proves 401/403 behavior, principal-derived scope, foreign/missing acknowledgement, stable read timestamps, malformed identifiers, min/default/max page limits and all six controlled message kinds. The real database tests supply the tenant-query proof; API doubles alone are not used to claim SQL isolation.

### Integration and security tests

`test_audit_immutability.py` uses a new disposable PostgreSQL database per case. It runs the migration and Alembic metadata comparison, attempts UPDATE/DELETE/TRUNCATE under the non-superuser database owner, checks safe projection/request attribution and pooled context nonleak, and verifies transactional rollback.

Concurrent admin retries produce one changed-state audit event. Shared admission blocks exclusive disable until completion. A configured lock timeout does not return an effective switch. A real mutation client receives the real SQL control. Durable admission survives caller rollback; missing audit/control tables fail closed. Notification producers, expiry refresh, keyset pages, foreign cursors and acknowledgements are checked against actual SQL constraints.

The default HTTP composition is tested with real SQL. A valid published campaign with a connected account is read while disabled, its pause is denied before the gateway, and after enabling its pause succeeds and has actor/request audit evidence.

### Regression, failure and applicability

Earlier approvals, policy, transport timeout/token/schema, recovery, assistant, database and container suites remain intact. Real Redis/container tests still run separately. The new control does not depend on Redis; losing the broker cannot silently enable Meta writes.

Budget/stock boundaries remain relevant through the unchanged financial policy suites; P19 adds no budget action. Oversized seller/model text is tested in existing P10/P17/P18 suites and excluded from audit payloads here. Credential expiration, provider rate limits, malformed responses and partial success remain relevant through adapter/publication/recovery regression tests. No live LLM or live Meta account is required or claimed by these local tests.

## 15. Commands Used

Run from `/home/oussama/Documents/marketing_ai`:

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest -q -p no:cacheprovider
uv run --locked pytest -q -p no:cacheprovider tests/api/test_admin_controls.py tests/api/test_notifications.py
uv run --locked pytest -q -p no:cacheprovider -m database tests/integration/audit/test_audit_immutability.py
uv run --locked pytest -q -p no:cacheprovider -m database
uv run --locked pytest -q -p no:cacheprovider -m container
```

The default marker expression excludes database/container cases; the last two commands are required to run those cases. Database fixtures create private databases/containers and never reset the developer Compose volume. The validation report records measured results rather than assuming that a test file proves behavior.

## 16. How to Test It Manually

### Start the local stack and migrate

```bash
cd /home/oussama/Documents/marketing_ai
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app up -d --build --wait postgres redis app
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app exec app alembic upgrade head
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app exec app alembic current
curl -i http://127.0.0.1:8000/health/live
curl -i http://127.0.0.1:8000/health/ready
```

Expect head `0011_audit_notifications` and 200 for both health endpoints. Keep the existing volumes. No live provider is necessary for admin/notification checks.

### Create two local demonstration identities

This signs tokens using the isolated development container's configured identity values. It is a local test helper, not a production way to grant platform privileges. Production identities must come from Maroc Affiliate's trusted identity service. The seller example UUID is synthetic.

```bash
p19_token() {
  docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app exec -T -e P19_TEST_ADMIN="$1" app python - <<'PY'
import base64
import hashlib
import hmac
import json
import os
import time

def encode(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()

header = encode({"alg": "HS256", "typ": "JWT"})
payload = encode({
    "iss": os.environ["IDENTITY_JWT_ISSUER"],
    "aud": os.environ["IDENTITY_JWT_AUDIENCE"],
    "sub": "11111111-1111-4111-8111-111111111111",
    "seller_id": "22222222-2222-4222-8222-222222222222",
    "roles": ["ads_admin"],
    "permissions": [],
    "is_platform_admin": os.environ["P19_TEST_ADMIN"] == "1",
    "exp": int(time.time()) + int(os.environ["SSE_MAX_STREAM_DURATION_SECONDS"]),
})
signature = hmac.new(os.environ["IDENTITY_JWT_HS256_SECRET"].encode(),
    f"{header}.{payload}".encode(), hashlib.sha256).digest()
encoded_signature = base64.urlsafe_b64encode(signature).rstrip(b"=").decode()
print(f"{header}.{payload}.{encoded_signature}")
PY
}
ADMIN_TOKEN="$(p19_token 1)"
SELLER_TOKEN="$(p19_token 0)"
```

Regenerate tokens if this walkthrough outlasts their configured demonstration lifetime. The helper does not print the signing secret.

### Read state and verify ordinary seller denial

```bash
curl -i http://127.0.0.1:8000/api/v1/admin/meta-write-control
curl -i -H "Authorization: Bearer $SELLER_TOKEN" http://127.0.0.1:8000/api/v1/admin/meta-write-control
P19_CONTROL="$(curl --fail-with-body -s -H "Authorization: Bearer $ADMIN_TOKEN" http://127.0.0.1:8000/api/v1/admin/meta-write-control)"
printf '%s\n' "$P19_CONTROL" | python3 -m json.tool
P19_VERSION="$(printf '%s' "$P19_CONTROL" | python3 -c 'import json,sys; print(json.load(sys.stdin)["version"])')"
P19_ORIGINAL_DISABLED="$(printf '%s' "$P19_CONTROL" | python3 -c 'import json,sys; print(str(json.load(sys.stdin)["disabled"]).lower())')"
```

Expect 401, 403, then a selected state response. Recording the original state allows restoration rather than assuming it was enabled.

### Disable, inspect notifications and audit evidence

```bash
curl --fail-with-body -s -X PUT -H "Authorization: Bearer $ADMIN_TOKEN" -H 'Content-Type: application/json' --data "{\"disabled\":true,\"expected_version\":$P19_VERSION}" http://127.0.0.1:8000/api/v1/admin/meta-write-control | python3 -m json.tool
curl --fail-with-body -s -H "Authorization: Bearer $SELLER_TOKEN" http://127.0.0.1:8000/api/v1/notifications | python3 -m json.tool
curl -i http://127.0.0.1:8000/health/live
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app exec postgres psql -U marketing_ai -d marketing_ai -c 'SELECT action, actor_id, source, before, after, request_id FROM audit_events ORDER BY occurred_at DESC LIMIT 20;'
```

Expect an `ADMIN_DISABLED_WRITES` notification, continuing liveness, and a changed-state audit if this command changed state. The SQL LIMIT here is an operator inspection example; runtime pages always use centralized configuration. Repeat the same update payload to verify safe immediate replay, and repeat the feed to verify no duplicate notification for the same disabled version. A stale conflicting update should return 409.

Copy an actual owned `notification_id` from the feed to acknowledge it:

```bash
P19_NOTIFICATION_ID='replace-with-owned-notification-uuid'
curl -i -X POST -H "Authorization: Bearer $SELLER_TOKEN" "http://127.0.0.1:8000/api/v1/notifications/$P19_NOTIFICATION_ID/read"
curl -i -X POST -H "Authorization: Bearer $SELLER_TOKEN" "http://127.0.0.1:8000/api/v1/notifications/$P19_NOTIFICATION_ID/read"
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app exec postgres psql -U marketing_ai -d marketing_ai -c 'UPDATE audit_events SET action = action WHERE event_id = (SELECT event_id FROM audit_events LIMIT 1);'
```

Repeated acknowledgement returns the original read timestamp. Even a same-value audit UPDATE is rejected with the append-only error. There is no audit PUT/DELETE endpoint. Use the disposable integration suite for destructive immutability/rollback tests; do not truncate development data to verify this feature.

For a valid blocked financial request, use a real owned published campaign/account and configured gateway in the approved test environment. A malformed/missing campaign proves validation, not the kill switch. The real-SQL default HTTP pause integration test provides this valid-state check locally without contacting Meta. Live Meta acceptance still requires the existing gateway/vault/provider composition and authorized account.

### Restore the original control state

```bash
P19_CURRENT="$(curl --fail-with-body -s -H "Authorization: Bearer $ADMIN_TOKEN" http://127.0.0.1:8000/api/v1/admin/meta-write-control)"
P19_CURRENT_VERSION="$(printf '%s' "$P19_CURRENT" | python3 -c 'import json,sys; print(json.load(sys.stdin)["version"])')"
curl --fail-with-body -s -X PUT -H "Authorization: Bearer $ADMIN_TOKEN" -H 'Content-Type: application/json' --data "{\"disabled\":$P19_ORIGINAL_DISABLED,\"expected_version\":$P19_CURRENT_VERSION}" http://127.0.0.1:8000/api/v1/admin/meta-write-control | python3 -m json.tool
```

If an admin command times out, read the state/version before retrying. Do not assume it committed. The feed is durable communication, so an earlier disabled notification remains visible after restoration until acknowledged.

## 17. Design Decisions

**PostgreSQL authority.** A singleton SQL row uses the existing transactional system. Redis would add cache invalidation and could accidentally fail open on broker loss. No cache was added to this emergency path.

**Shared lock through the mutation transaction.** This gives a precise guarantee: after a successful disable acknowledgement, admitted financial transactions have released their barriers. A simple unlocked boolean check is cheaper but has a dispatch race. The cost is holding a connection/lock during bounded Meta work; control updates may time out and need a confirmed retry.

**Two kinds of audit transaction.** State evidence is atomic with state. Admission evidence commits independently before dispatch. Putting both only in the outer transaction would lose all pause-attempt evidence on rollback. Treating every admission as a success would be incorrect; the event names explicitly preserve that distinction.

**Database triggers plus explicit application events.** Triggers cover sensitive persistence paths, including background state repairs and source deletion. Explicit events explain human decisions and global controls. Service-only hooks could be omitted by a new caller. SQL-only auditing could miss a rejected/attempted dispatch before any source state update.

**Fixed notification kinds and derived display text.** This avoids storing untrusted provider/model messages and exposes a stable client contract. Payload-rich generic messages would create a second secret/PII storage surface.

**Dashboard discovery of expiry/disabled state.** Expiry changes with time without a source write. Bounded discovery keeps this feature independent of the broker; previously notified expiries are excluded before LIMIT. This is a dashboard feed, not push/email delivery or a new scheduler.

**No invented retention setting.** Audit evidence is not silently expired using unrelated performance retention. Production ownership must choose archive/retention policy with operational data.

## 18. What I Should Learn From This Phase

- [ ] Explain why an audit admission is different from a confirmed outcome.
- [ ] Locate every current Meta dispatch gate, including reconciliation and raw transport.
- [ ] Explain when shared/exclusive locks are released and what disable acknowledgement guarantees.
- [ ] Explain why the audit admission transaction has no FK to an uncommitted object.
- [ ] Trace actor/request attribution through a phased SQL session without pooled leakage.
- [ ] Explain why an ordinary seller admin cannot use platform controls.
- [ ] Prove notification ownership for list, cursor and acknowledgement separately.
- [ ] Explain durable dedupe keys and why a read acknowledgement should not change on retry.
- [ ] Distinguish safe state fields, opaque hashes and raw secret/model text.
- [ ] Describe the remaining live-provider, privilege and retention responsibilities.

## 19. Interview Questions From This Phase

**Q1: Why is ordinary structured logging insufficient for an audit trail?** Logs can rotate or be lost and do not share the state transaction. The SQL ledger captures attributable evidence with database mutation protection.

**Q2: What does append-only mean here?** Application methods only append/list; normal SQL UPDATE/DELETE/TRUNCATE against the ledger fails. It does not prevent a privileged operator changing DDL.

**Q3: Why require two admin signals?** A seller advertising-admin role is tenant capability. A verified platform role/flag plus explicit `ads.admin` establishes the global control capability.

**Q4: Why hold a shared lock during external work?** Otherwise a process can pass an enabled check and dispatch after another process acknowledges disable. Shared admission and exclusive updates establish a transaction barrier.

**Q5: Can the kill switch undo an already-running Meta request?** No. It drains admitted transactions before a successful acknowledgement and denies subsequent admissions. It cannot cancel or revert provider-side work.

**Q6: Why independently commit admission evidence?** An external result can exist even if the caller later rolls back. The admission remains inspectable without claiming a completed outcome.

**Q7: Why does admission use no object foreign key?** The caller may hold an uncommitted object row. A second audit transaction waiting on that row could deadlock the caller waiting for admission.

**Q8: What happens if audit storage fails?** Admission fails with a controlled dependency error before token resolution or network write. A missing audit/control store never selects an enabled fallback.

**Q9: How is a repeated notification safe across workers?** SQL uniqueness on seller/dedupe key and conflict-ignore guarantee one durable message for that event even under concurrent inserts.

**Q10: Why scope the pagination cursor query too?** An unscoped cursor can reveal another tenant's timestamp/existence or influence the page. The anchor and feed query must both include seller ID.

**Q11: How are old request identities kept out of pooled connections?** The transaction hook uses `set_config(..., true)`, so context is transaction-local, and each new transaction receives fresh/default metadata.

**Q12: How do you test a kill switch convincingly?** Construct a valid owned campaign/approval/connection, prove the disabled path never reaches the gateway, then re-enable and prove the same permitted path works. A rejected malformed request alone proves nothing about dispatch control.

## 20. Common Mistakes

Using `ads_admin` alone for the platform endpoint allows ordinary sellers to affect everyone. Use both verified admin signals.

Caching the switch without an authoritative final check can dispatch after a disable. Use the SQL barrier at the actual write boundary.

Placing the control check inside a generic gateway-timeout handler can mark a denied pre-write action as uncertain. Keep pre-write dependency denial separate from attempted external ambiguity.

Writing a success notification before the source commit can report a rolled-back action. Produce it in the source transaction.

Copying a model's summary or token-bearing provider error into the dashboard creates an unsafe data path. Use fixed notification text and safe event metadata.

Treating an audit hash as the approval hash confuses evidence with authority. Existing exact-payload approval remains the mutation decision.

Using an allowed-control test double in production disables the security boundary. It lives only under `tests/support`; default composition uses SQL and missing ports fail closed.

## 21. Debugging Guide

**Problem:** seller admin gets 403 on the control endpoint. **Possible cause:** no verified platform-admin flag. **Diagnose:** inspect the trusted identity contract through controlled test claims, not bearer-token logs. **Fix:** obtain the appropriate platform identity; do not weaken the route.

**Problem:** 409 on enable/disable. **Possible cause:** another admin changed the version. **Diagnose:** GET the current state. **Fix:** review the desired state and submit the current expected version.

**Problem:** disable returns 503 under active traffic. **Possible cause:** the shared barrier outlasted the configured deadline, or SQL/audit storage is unavailable. **Diagnose:** inspect controlled metrics, database health and current control state. **Fix:** resolve the dependency or drain bounded work and retry with a fresh version; do not assume disable took effect.

**Problem:** every real transport write returns a dependency error. **Possible cause:** the new required write-control port was omitted, the migration is missing, or no second pooled connection can be acquired for admission. **Diagnose:** inspect trusted client composition and pool capacity. **Fix:** supply the current unit's `ControlRepository`, migrate, and size available pool capacity against concurrent writes/admin headroom.

**Problem:** expired connection message is initially absent. **Possible cause:** no dashboard refresh has run, or a larger owned expired set needs another bounded page. **Diagnose:** confirm persisted status/expiry and call the feed. **Fix:** allow bounded refresh to progress; this phase adds no push-delivery promise.

**Problem:** notification remains after enabling writes. **Possible cause:** it records a past disable event. **Diagnose:** compare the current control version and notification timestamp. **Fix:** acknowledge the message; deleting it is not a control operation.

**Problem:** admission exists but no outcome follows. **Possible cause:** provider failure, cancellation or process death before final commit. **Diagnose:** inspect the owned execution/state and existing reconciliation machinery. **Fix:** reconcile as appropriate; never infer success or automatically resend from the audit row.

## 22. Connection to Previous Phases

P02 supplies canonical errors, request/correlation context and safe logs. P03 supplies bounded PostgreSQL engines, transactions and migrations. P04 supplies trusted identity, explicit permissions and seller scope. P05/P11 supply deterministic financial policy and exact approval. P07/P08 supply protected connection metadata and fixed gateway operations. P12/P13 supply durable publication/reconciliation state. P14 supplies owned reads and status actions. P17 supplies validated advisory signals; P18 supplies bounded cost-bearing assistant operations.

P19 adds evidence/control around those flows. It does not replace their approvals, create a production LLM/provider, add a new status-action recovery ledger, or silently repair earlier resume-stock/rate-limit gaps.

## 23. Preparation for the Next Phase

Later hardening can consistently enforce deployment request/rate/origin policies around these typed routes. Later observability can export the existing control counters/histograms and correlate immutable admission/state evidence. These phases now have a durable SQL control contract, a strict platform-admin authorization boundary, safe event metadata, and a seller-scoped notification API.

Production still needs trusted current-unit gateway/control composition, an approved runtime/migration privilege split, pool capacity for independent admissions, and a documented archive/retention policy. No later phase is implemented by this chapter.

## 24. Final Phase Summary

### In one sentence

P19 adds durable audit evidence, a strongly authorized SQL barrier for Meta writes, and retry-safe seller dashboard notifications.

### Before this phase

Sensitive actions had durable business rows and conventional logs, but no immutable audit history or authoritative global emergency control.

### After this phase

State changes have atomic safe audit evidence, dispatch has independently durable admission evidence, effective disable blocks current write paths, and sellers can read/acknowledge their own notifications.

### Most important engineering lesson

Permission to attempt work, provider outcome, durable application state and dashboard communication are separate facts. Preserve each with the appropriate authority and transaction boundary.
