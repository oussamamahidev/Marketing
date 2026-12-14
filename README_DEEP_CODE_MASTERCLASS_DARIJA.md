# Maroc Affiliate — Deep Code Masterclass b Darija

Version audit 6 Dec 2026. Base Git `caef04cf1e5594144823e13b5da6b9c429a76cce`. Extraits f dirty worktree li kayn daba.

## L9raya dyal had volume

- [Python internals w l-runtime](#lab-python)
- [Mini implementations from scratch](#runtime-labs)
- [01. Process, config, middleware w readiness](#walk-01)
- [02. Identity, seller scope w admission](#walk-02)
- [03. Session, transaction, CAS w dedup SQL](#walk-03)
- [04. Objects métier, canonical JSON w exact money](#walk-04)
- [05. Commerce reads, concurrent inputs w scope](#walk-05)
- [06. OAuth state, trusted completion w vault](#walk-06)
- [07. Typed Meta gateway w HTTP bridge](#walk-07)
- [08. LangGraph, model calls w safe validation](#walk-08)
- [09. Draft, exact approval w current policy](#walk-09)
- [10. Publication, recovery w status actions](#walk-10)
- [11. Worker delivery, locking w background sync](#walk-11)
- [12. Analytics projections w recognized revenue](#walk-12)
- [13. Diagnosis, semantic grounding w reservations](#walk-13)
- [14. Assistant intent, durable receipt w streaming](#walk-14)
- [15. Audit, emergency control w notifications](#walk-15)
- [16. Troubleshoot, deploy coordination w recovery](#walk-16)
- [17. Frontend runtime, contract w state continuity](#walk-17)
- [Test evidence w practice](#test-evidence)
- [Defects w proof experiments](#defects)

Bda b l-mini labs, khdem prediction 9bel ma tqra source. F kol card kayn extrait actual w trace. Couper les excerpts aux seules lignes utiles pour certains longs handlers TS/ASGI; Python AST kaydélimite fonctions complètes sauf notes explicites. Source links point to checked worktree, no stage/deploy claims.

<a id="lab-python"></a>

## 00. Laboratoire dyal Python w l-runtime

Had document howa suite l [masterclass louwla](README_MASTERCLASS_DARIJA.md). Hna focus 3la variables li katsken f memory, fin coroutine kattsenna, fin row katwli durable, w fin network effect y9der yb9a mchekek. Ay code dyal laboratoire m3ellem b **Synthétique**. L-extraits dyal repo kaynin b paths w intervalles dyal lignes. L-generation d source excerpts katcopie code, katst3melch smiyat functions bach tdkhol f line count bla ma twerrek logic.

### 00.1. Name, object, frame w reference

F Python, `state = {"status": "PENDING"}` katsayeb dict f heap, w smiya `state` katsref l nafs object b reference. `alias = state` katbdel table dyal names, ma katcopyich dict. Ila `alias["status"] = "EXECUTING"`, `state` kaychouf nafs mutation. Ila `alias = {"status": "FAILED"}`, had assignment katbind smiya jdida; state louwla mazala katref l dict l9dim.

Object howa value b type w identity. `is` katsowl wach same object, `==` katsowl equality li type kayimplementi. UUID decodé de deux requêtes t9der tkon 3ndo nafs valeur bla ma tkoun nafs instance. Tenant check b `is` ghadi yrfed seller legit mlli serializer recreates object; scope equality khas `==`.

`dict.copy()` shallow. Ila values fihom nested lists, kay9smo references. F [graph state](src/marketing_ai/ai/state.py) state howa dictionary typed. Node update kay3ti key/value modifications. Ila katmuti nested provider output reused between calls, katdir shared state defect. Record interface w immutable inputs y9lllo mn heda.

~~~python
# Synthétique: aliasing and shallow copies.
seed = {"attempt": 0, "facts": ["owned"]}
a = seed.copy()
b = seed.copy()
a["attempt"] += 1
a["facts"].append("new")
assert b["attempt"] == 0
assert b["facts"] == ["owned", "new"]
a["facts"] = [*a["facts"], "private"]
assert b["facts"] == ["owned", "new"]
~~~

| Statement | Chno tbdel f memory | Imlication |
|---|---|---|
| seed.copy twice | two distinct dictionaries, shared list | shallow copy ma hiyach isolation dyal nested values |
| a attempt + 1 | rebinding scalar f dict a | dict b mazal zero |
| append facts | mutation dyal shared list | both requests can observe unexpected fact |
| replacement of a facts | reference jdida | b keeps prior facts |

CPython thread normal kaymanage refcounts w cycle collector. Refcount kayt9ll ila smiya w container ma b9awch kayrefiw lobject. Lifetime dyal connection ma khasch ttbna 3la destructor timing. `async with` fermeture explicite dyal session w HTTP pool. Coroutine suspended `await` retains frame locals and can keep large prompts or results in memory. Ila stream stores all raw chunks unnecessarily, size grows 7ta request ends; existing parser b limits prevents unbounded retention within its contract.

### 00.2. Dataclass, Protocol, descriptor

`@dataclass` runs at class definition. It generates constructor, equality by declared fields, helpful repr. `frozen=True` blocks ordinary assignment, nested mutability still possible. `slots=True` may reduce per-instance dict where declared, ma n9drch ngol all objects use slots. `Protocol` checks shape structurally in static stage, no behavior proof. `Annotated` attaches metadata for consumers like FastAPI; Python call itself doesn't resolve `Depends`.

~~~python
# Synthétique: frozen transition and a field outside __init__.
from dataclasses import dataclass, field, replace

@dataclass(frozen=True)
class Approved:
    status: str
    decided_by: str | None = field(default=None, init=False)

record = Approved("APPROVED")
object.__setattr__(record, "decided_by", "synthetic-actor")
unsafe = replace(record, status="CONSUMED")
assert unsafe.decided_by is None
fixed = replace(record, status="CONSUMED")
object.__setattr__(fixed, "decided_by", record.decided_by)
assert fixed.decided_by == "synthetic-actor"
~~~

Exception dyal D01 katfhem men heda: object immuable correct old version, copy constructor new version lacks fields initialized outside constructor. DB validation refuses rehydration after remote create. App crash not necessarily cause; ordinary reconstitution itself can reject. Tests verify before and after actor and decision time. Cards chapter 04 link exact code.

A descriptor howa object on class implementing `__get__` etc. ORM uses instrumented attrs bach write `entity.status = "DONE"` kaykhdem change tracking. F plain dataclass same operation direct field write unless frozen. F SQLAlchemy mapper field assignment updates memory and dirty state, may not run UPDATE until flush, permanent only after commit. Ma t7fedch timeline men object repr.

### 00.3. Frame suspension, task and callback

`async def` called returns coroutine object until awaited/scheduled. Coroutine contains frame/state to resume. `asyncio.create_task` wraps coroutine in task and schedules it on current running loop. A Future eventually has result/exception/cancelled status. Event loop waits for readiness with OS selector, moves callbacks ready, drives coroutine until another unresolved await or exit. One CPU-bound sync section blocks other tasks in same loop meanwhile. GIL normal build serializes execution of Python bytecode per interpreter thread scope, threads still useful for blocking I/O and libraries that release GIL. Process-based worker has separate memory. [Python asyncio](https://docs.python.org/3.14/library/asyncio-task.html).

~~~python
# Synthétique: no wall-clock assumptions, three logical ticks.
import asyncio

async def usecase(gate, observed):
    observed.append("before-read")
    await gate.wait()
    observed.append("after-read")
    return 42

async def run():
    gate = asyncio.Event()
    observed = []
    coroutine = usecase(gate, observed)
    assert observed == []
    task = asyncio.create_task(coroutine)
    await asyncio.sleep(0)
    assert observed == ["before-read"]
    gate.set()
    assert await task == 42
    assert observed == ["before-read", "after-read"]

asyncio.run(run())
~~~

| Tick | Task | Gate | Python frames |
|---|---|---|---|
| call coroutine | unscheduled | unset | local args stored, body doesn't run |
| create_task | ready | unset | task retains coroutine |
| sleep yields | waiting | unset | append runs, suspended during await |
| gate set | ready | set | future callback schedules task |
| await task | done | set | result stored, caller resumes |

Cancellation request typically injects `CancelledError` at next await. Cleanup in finally still runs under normal unwind, abrupt process death different. `asyncio.timeout` bounds waiting via cancellation in context, presents TimeoutError outside boundary. `shield` keeps inner task alive if awaiting caller is cancelled, does not protect against task's own cancellation or process exit. Keep strong task reference while running. F assistant store holds Task set in process; SQL receipt separate. If client exits stream, task may still be alive; don't equate stopping browser observation with stop service operation.

`gather` returns ordered results in parameter order, first exception default propagates without automatic cancelling siblings. `TaskGroup` structured concurrency cancels remaining children on non-cancellation failure and raises grouped exceptions. Four read-only commerce calls may finish despite one failing. Good exercise choose whether desired latency and failure semantics justify changing primitive, then design test without relying on wall time. Never use concurrent reads sharing AsyncSession unless separate sessions and intended transaction visibility.

## 01. Factory, ASGI, FastAPI w Pydantic

### 01.1. ASGI as three values

ASGI callable receives `scope, receive, send`. Scope metadata path/method/headers plus per-request state. Receive async callable gives body frames or disconnect. Send emits response metadata once then byte frames. Middleware wraps these callables. That explains headers already sent case: end status can't be replaced by unrelated JSON body. One HTTP request may involve several `send` and `receive` events. Uvicorn owns sockets scheduling, app owns route and concurrency behavior.

~~~python
# Synthétique: minimal ASGI HTTP callable, no framework.
async def app(scope, receive, send):
    if scope["type"] != "http":
        return
    request = await receive()
    if request["type"] == "http.disconnect":
        return
    await send({
        "type": "http.response.start",
        "status": 200,
        "headers": [(b"content-type", b"text/plain")],
    })
    await send({
        "type": "http.response.body",
        "body": b"hello",
        "more_body": False,
    })
~~~

This toy reads one body frame only, real HTTP can have more. A middleware that consumes the body without forwarding reassembled events can starve application. Real security middleware limits body bytes according to declared and actual receive events and applies safe response headers. Request context adds safe IDs and task contextual data; correlation field isn't authority. FastAPI decorator binds HTTP route metadata. It builds dependency tree from signatures and Annotated descriptors. On request, validation and dependencies produce route arguments and cleanup hooks. Starlette then applies response mechanics. WSGI callable different shape, streaming/asynchronous lifetimes map differently.

### 01.2. Dependency resolver from scratch

~~~python
# Synthétique: per-request dependency cache.
def resolve(provider, graph, cache):
    if provider not in cache:
        dependencies = [resolve(name, graph, cache)
                        for name in graph[provider]["deps"]]
        cache[provider] = graph[provider]["factory"](*dependencies)
    return cache[provider]

calls = []

def identity():
    calls.append("verify")
    return {"seller": "A"}

graph = {
    "identity": {"deps": [], "factory": identity},
    "scope": {"deps": ["identity"], "factory": lambda p: p["seller"]},
    "check": {"deps": ["identity"], "factory": lambda p: p["seller"] == "A"},
}
cache = {}
assert resolve("scope", graph, cache) == "A"
assert resolve("check", graph, cache) is True
assert calls == ["verify"]
~~~

Nafs request kaybghi principal for capability w seller context. Cache correct for same callable/scope resolved, each distinct request gets new cache. Toy kaykhser async/yield/validation and error handling, but explains why dependency tree leads reuse. Real route injection extends authentication permission wrapper and session lifetime. A library decorator isn't sandbox, an internal function call can bypass HTTP checks and must respect its own contract. Associated routes and use case entry considered separately.

### 01.3. Validator internal steps

Pydantic model class has runtime schema compiled by pydantic-core. Raw dictionary mlli katdkhol, validation decides if coercion allowed, validates types, runs field validators and cross-field model validators. JSON mode inputs differ from Python mode in some conversions. Source of settings can be env or .env file based on configuration; secrets remain string values wrapped by SecretStr, accessible at explicit call. Settings guard relationship deadline ordering, paired origin/dependency settings, currency/money conversions. FastAPI 422 for invalid DTO corresponds bad request shape, legal data can still fail authorization/policy.

~~~python
# Synthétique, stdlib: basic runtime validation versus annotations.
def validated_amount(record):
    if set(record) != {"amount_centimes", "currency"}:
        raise ValueError("keys")
    value = record["amount_centimes"]
    if type(value) is not int or value <= 0:
        raise ValueError("positive int required")
    if record["currency"] != "MAD":
        raise ValueError("currency")
    return value

assert validated_amount({"amount_centimes": 5000, "currency": "MAD"}) == 5000
~~~

Input `True` passes `isinstance(True,int)` but not exact type. Compare with critical money/usage sanitization functions. `repr=False` Redaction hides string in repr, inspect whether error rendering includes input values or actual environment. Don't copy stack with raw env. Types can catch static misuse, runtime schema prevents untrusted facts from entering domain. A useful tradeoff: lax validation can accept legacy wire numeric strings by explicit design, strict boundary prevents silent currency/value coercion; choose at schema and version if behavior changes.

### 01.4. Tests li kayprove startup order

Fixture `ASGITransport` does not automatically start lifespan, test enters lifespan clearly before sending request. A passing direct call `create_app` only proves factory returns; no readiness or integration. Load a fake app-backed DB ping asynchronous fixture, inject startup fault and count opens/closes. Observe cancellation of backlog task before database close. Verify teardown even when handler throws, distinguish per-request dependency cleanup vs process cleanup. `get_session` returns a session via yield and does not auto commit; compare with application transaction helper.

~~~mermaid
sequenceDiagram
  participant U as Uvicorn
  participant F as Factory
  participant L as Lifespan
  participant R as Request scope
  U->>F: Import and call factory
  F-->>U: ASGI callable and settings
  U->>L: Startup event
  L-->>U: Dependencies composed
  U->>R: HTTP scope
  R-->>U: Response and dependency cleanup
  U->>L: Shutdown event
  L-->>U: Owned resources closed
~~~

Lifetimes li kayban f diagram kaythbto why DB engine lifetime can be process-wide, session request/transaction scoped, and assistant task cannot continue using request session merely because its Task still runs. Pool checkout itself happens further down when needed, independent of lifetime of engine object.

<a id="runtime-labs"></a>

## Runtime labs li kaykmlou source walks

### SQLAlchemy w PostgreSQL

Session kat7fed identity map dyal model instances b primary keys, w collections dyal new/dirty/deleted. Field assignment marks dirty, flush emits SQL under same transaction, commit persists. Engine/pool separate from session. Checkout mlli SQL work starts typically, not necessarily creation dyal session. Identity map reuses current objects, no freshness guarantee. Autoflush false f repo, hence flush before dependent query where needed. AsyncSession stateful and not safe concurrently shared. [SQLAlchemy Session basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html).

~~~python
# Synthétique: unit of work without a database.
shared = {"version": 1, "status": "DRAFT"}
tx = shared.copy()
tx.update(version=2, status="PENDING_APPROVAL")
assert shared["version"] == 1
shared.update(tx)
assert shared["version"] == 2
~~~

Toy lacks concurrency. Two copies could both commit v2 overwriting each other. PostgreSQL stores MVCC row versions to determine visibility. Under usual READ COMMITTED, each command sees applicable committed view; conflicting UPDATE with version predicate can no longer match after other writer commit. Row lock remains until transaction end. Advisory lock coordinates cooperating key users only. UNIQUE index decides collisions during inserts. DB savepoints local only, network effect separate.

| Step | A | B | Committed value |
|---|---|---|---|
| 0 | Reads v1 | Reads v1 | v1 |
| 1 | UPDATE WHERE version=1 | Attempts same | v1 until A commits |
| 2 | Commit v2 | Target predicate rechecked | v2 |
| 3 | Done | No matching row, conflict | v2 |

### Runtime scope and canonical material

~~~python
# Synthétique: scope and deterministic digest for JSON-native values.
from hashlib import sha256
import json

objects = {("A", "d1"): 5000, ("B", "d2"): 7000}
assert objects.get(("A", "d2")) is None
assert objects.get(("A", "missing")) is None

def digest(material):
    wire = json.dumps(material, sort_keys=True, separators=(",", ":"),
                      allow_nan=False, ensure_ascii=False).encode()
    return sha256(wire).hexdigest()

assert digest({"amount": 5000, "currency": "MAD"}) == digest(
    {"currency": "MAD", "amount": 5000})
assert digest({"amount": 5000}) != digest({"amount": 5001})
~~~

Hash doesn't establish role, scope or expiry. Corrected canonicalization of arrays/strings can change bytes, need versioning. HMAC additionally uses shared secret to prove message authenticity. Base64url readable. Repo issued Meta state signature proves authentic state, pending row protects replay and scope, vault accepts access token only in protected handoff. External vault effect can survive SQL failure, compensate where code explicitly knows which handle to revoke. No callback or KMS endpoint invented.

### Graph, provider, MCP wire

~~~python
# Synthétique: bounded synchronous workflow with fake completions.
def graph(stock, minimum, accepted, replies):
    if stock < minimum:
        return {"error": "ineligible", "attempts": 0}
    for attempt, raw in enumerate(replies[:3], 1):
        if type(raw.get("budget")) is int and raw["budget"] == accepted:
            return {"material": raw, "attempts": attempt, "review_required": True}
    return {"error": "no_valid_output", "attempts": min(len(replies), 3)}

assert graph(40, 20, 5000, [{"budget": 5001}, {"budget": 5000}])["attempts"] == 2
~~~

Toy repair semantics pedagogical. Actual graph edges distinguish syntax repair and policy rejection, graph step cap and provider attempts independent. Compile maps channels and nodes to runnable; each async invoke new state, no checkpoint in current creation graph. Prompt role includes authorized facts and untrusted seller text, output must pass shape + equality + constraints. Model tokens counted at provider response; invalid structured output might still incur usage. Shared ledger gap analyzed below.

~~~python
# Synthétique: private bridge shape without real credentials/network.
fixed = {"read_accounts": "meta.ads.accounts.list"}
def wire(operation):
    return {"tool": fixed[operation], "arguments": {}}
assert wire("read_accounts") == {
    "tool": "meta.ads.accounts.list", "arguments": {}}
~~~

MCP standard negotiation separate from custom bridge POST. A POST can carry semantic read; safe retry based on operation, not method. Typed provider mapping and validation after decode are third layer beyond HTTP status and JSON. Explain why wrapping Meta API in adapter makes both fake and direct provider implementation substitutable only if they preserve error and ambiguity semantics.

### External write, retry and durable evidence

~~~python
# Synthétique: independent local intent and remote effect.
sql = {}
provider = {}

def prepare(key):
    sql.setdefault(key, "PENDING")

def claim(key):
    if sql[key] != "PENDING":
        return False
    sql[key] = "EXECUTING"
    return True

def send(key):
    provider.setdefault(key, "paused")
    raise TimeoutError("reply lost")

key = "same-logical-operation"
prepare(key)
assert claim(key)
try:
    send(key)
except TimeoutError:
    sql[key] = "RECONCILIATION_REQUIRED"
assert not claim(key)
assert provider[key] == "paused"
sql[key] = "PUBLISHED"
~~~

Toy stable provider lookup immediate and reliable, actual contract verify matching evidence. DRAFT version v, approval request v+1, decision v+2, charged publication revalidates v+3 after execution transition. Approval on base v. Commit after prepare/claim before remote, commit after dispatch result. Lost last commit acknowledgement => local durability uncertain too. Existing read may observe same effect without new key. Reconciliation absent from periodic Beat despite implemented helpers.

~~~mermaid
sequenceDiagram
  participant A as API
  participant D as PostgreSQL
  participant M as Provider
  A->>D: Commit intent and claim
  A->>M: Create paused using stable identity
  M--xA: Response lost
  A->>D: Preserve reconciliation status
  A->>M: Later scoped lookup
  M-->>A: Previous effect
  A->>D: Persist observed outcome
~~~

Invocation counter in finally helps diagnose D06, no durable guarantee across crash. Pause/resume have distinct gaps, never infer approval from creation. Test new actor permission, exact state conflicts and failure during read/dispatch separately.

### Redis, Celery and event delivery

~~~python
# Synthétique: atomic pair admission simulated in one function.
def admit(counters, limits):
    if any(counters.get(key, 0) >= cap for key, cap in limits.items()):
        return False
    for key in limits:
        counters[key] = counters.get(key, 0) + 1
    return True

counts = {"s": 1, "u": 0}
assert admit(counts, {"s": 2, "u": 3})
assert not admit(counts, {"s": 2, "u": 3})
assert counts == {"s": 2, "u": 1}
~~~

Lua server atomic step avoids interleaved client checks. Redis fixed minute and rate namespaces plus timeout/fail closed, no financial budget durability. Owner TTL token prevents late release deleting successor. It cannot stop old worker running after expiry. Celery task crosses process via JSON serialization; Beat dispatch changes queue, worker ACK late after work execution, redelivery after broker visibility or loss. Redis broker vs SQL snapshot authority differ. Business dedup based on scope + bucket unique rather than assuming one fetch. [Celery Redis broker](https://docs.celeryq.dev/en/stable/getting-started/backends-and-brokers/redis.html).

| Time | Broker | Worker | SQL |
|---|---|---|---|
|0|available|pending|no row|
|1|reserved|scoped lookup, lease|no row|
|2|reserved|persist result|snapshot committed|
|3|lost ACK|worker gone|row remains|
|4|redelivery|reread latest scope|duplicate bucket distinguishable|

### Profitability exact units

~~~python
# Synthétique: exact cents and ratio.
from fractions import Fraction
def ratio(n, d):
    if n is None or d is None or d == 0:
        return None
    return Fraction(n, d)

net = 40_000 - 2_000
cost = 6_000 + 16_000 + 2 * 3_500
assert net - cost == 9_000
assert ratio(net, 6_000) == Fraction(19, 3)
assert ratio(net, 0) is None
~~~

Each observed time separate from reporting day. 100 then 130 per same day means latest compatible 130, not sum. Same attributed order cohort correction uses appropriate revision. Net, spend and other money precise before ratio display; USD mismatch not auto-FX. Unknown attribution/timezone/money shown distinct from measured zero. Regex pattern for decimal UI doesn't convert permission into money policy. Cancellation exact confidence constraint evaluated against source counts. Tests assert availability and reason together.

### Receipts and incremental bytes

~~~python
# Synthétique: decoder retains incomplete UTF-8 bytes.
import codecs
d = codecs.getincrementaldecoder("utf-8")()
raw = "data: café\n\n".encode()
split = raw.index(b"\xc3") + 1
assert (d.decode(raw[:split]) + d.decode(raw[split:], final=True)).endswith("café\n\n")
~~~

Frame may span multiple chunks, decoded string buffered until LF/CRLF separator. SSE HTTP 200 can carry error event plus done, because status already sent. Durability from receipt SQL, not HTTP status. AsyncIO Task starts after reserve commit, tracked shared process, reconnect to same key reads status, not redispatch RUNNING by default. Process failure after receipt can strand pending operation. Browser cancellation protects observation; server can continue. Long-lived slow send backpressure bounded in API and frontend configuration.

### Browser snapshot identity and runtime type

~~~typescript
// Synthétique: async effect checks captured epoch before writing current state.
type Snapshot = Readonly<{ epoch: number; result?: string }>;
let state: Snapshot = { epoch: 1 };
const listeners = new Set<() => void>();

function update(next: Snapshot) {
  state = next;
  for (const notify of listeners) notify();
}

async function load(read: () => Promise<string>) {
  const epoch = state.epoch;
  const result = await read();
  if (epoch !== state.epoch) return;
  update({ epoch, result });
}
~~~

React render observes snapshot identity, component closures capture old props. State writes enqueue updates, render reconciliation and DOM commit separate. useSyncExternalStore subscribes external state, getSnapshot reference stays stable until update. TypeScript erased at JS runtime, runtime Zod validates untrusted JSON. Fetch promise fulfills with HTTP error response, inspect status, schema and headers. AbortController doesn't guarantee remote effect stopped. Same epoch check plus query invalidation protects delayed resolution. Browser workspace in memory, reload reads base proposal and loses previously returned rich result. [React external store docs](https://react.dev/reference/react/useSyncExternalStore).

### Docker, deploy, restore and tests

~~~dockerfile
# Synthétique, no build was run.
FROM python:3.14-slim
WORKDIR /app
COPY toy.py /app/toy.py
USER 65534:65534
CMD ["python", "/app/toy.py"]
~~~

Image layers are immutable filesystem diffs, process runs isolated mount/network namespaces with configured privileges. Nonroot and locked digest distinct guarantees. Volumes persist database independent of changing image. Host localhost and container localhost different interfaces. Backend Dockerfile copies locked environment from builder, migration files into runtime, exec Uvicorn factory. Local Compose migration separate service; restored prior schema needs compatibility check. Frontend Vite dev not Nginx production artifact. Stage digest exact evidence. Deployment host methods may fail after each step, compatible earlier image rollback distinct from SQL undo. Internal metrics label use finite enum sets, request id belongs scrubbed diagnostic context, SQL audit retains durable sense. Restoring MVCC snapshot cannot rewind Meta objects, recovery before resuming writes mandatory to consider.

Testing from scratch: implement Spy gateway that stores call tuple and independently stores synthetic remote effects. For pure policy assert zero writes. For lost response fake create then raise exception, assert local uncertain and remote effect persists. For SQL concurrency intentionally use disposable tests with two sessions, compare actual DB constraint and transaction effects to stub. Frontend built harness provider simulated; fresh system proof requires real environment. Never expose config secrets, model or ads outside scope.

<a id="walk-01"></a>

## Walk 01. Process, config, middleware w readiness

Entry factory decisions precede HTTP and use app process state. Lifespan starts composition. Alembic schema changes run separate CLI/service. A failing Redis probe has degraded response semantics distinct from API auth failure.

Ila `create_app` kayrje3 objet FastAPI, hadchi ghir registration w composition d l-app. Ila bghiti t3ref ach wa9e3 f startup, dir breakpoint qbel `yield` f lifespan w chof readiness probes li tzado w clients li tdaro. Mlli SQL yji m3ah `SELECT 1`, hadi connexion testée, w ila Redis wa7do 7bes, `ready` y9der yrje3 200 b degraded. F trace dyal shutdown, 7et l’ordre dyal fermeture d task, HTTP client, SQL w Redis. Ila task kan mazal kaykhzen receipt w seddti l-engine louwel, t9der tkhlli operation bla résultat.

### Factory w application instance

**Source directe.** [src/marketing_ai/main.py:32–150](src/marketing_ai/main.py#L32).

~~~python
def create_app(
    settings: Settings | None = None,
    *,
    readiness_probes: tuple[ReadinessProbe, ...] = (),
    rate_limiter: RateLimiter | None = None,
    telemetry: Telemetry | None = None,
) -> FastAPI:
    configuration = settings if settings is not None else load_settings()
    if "postgresql" in {probe.name for probe in readiness_probes} or len(
        {probe.name for probe in readiness_probes}
    ) != len(readiness_probes):
        raise ValueError("Readiness probe names must be unique")

    if configuration.REDIS_URL:
        from marketing_ai.core.config import ConfigurationError

        redis_url(configuration)
        if configuration.REDIS_SOCKET_TIMEOUT_SECONDS is None:
            raise ConfigurationError("REDIS_SOCKET_TIMEOUT_SECONDS: required for Redis integration")
        if "redis" in {probe.name for probe in readiness_probes}:
            raise ValueError("Readiness probe names must be unique")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        configure_logging(environment=configuration.ENVIRONMENT, level=configuration.LOG_LEVEL)
        logger = logging.getLogger(__name__)
        logger.info("service_started")
        app.state.telemetry = telemetry or configure_telemetry(configuration)
        redis_client = create_redis_client(configuration) if configuration.REDIS_URL else None
        app.state.rate_limiter = rate_limiter or (
            RedisRateLimiter(
                client=redis_client,
                authenticated_per_minute=configuration.RATE_LIMIT_AUTHENTICATED_PER_MINUTE,
                ai_per_minute=configuration.RATE_LIMIT_AI_ENDPOINTS_PER_MINUTE,
                timeout_seconds=configuration.REDIS_SOCKET_TIMEOUT_SECONDS,
            )
            if redis_client is not None and configuration.REDIS_SOCKET_TIMEOUT_SECONDS is not None
            else UnavailableRateLimiter()
        )
        database = Database(configuration)
        app.state.database = database
        backlog_task = (
            asyncio.create_task(collect_backlogs(configuration, database, redis_client))
            if configuration.METRICS_ENABLED and redis_client is not None
            else None
        )
        background_probes: tuple[ReadinessProbe, ...] = ()
        if redis_client is not None:

            async def check_redis() -> bool:
                return await redis_ready(redis_client)

            assert configuration.REDIS_SOCKET_TIMEOUT_SECONDS is not None
            background_probes = (
                ReadinessProbe("redis", check_redis, configuration.REDIS_SOCKET_TIMEOUT_SECONDS),
            )
        app.state.readiness_probes = (
            ReadinessProbe(
                "postgresql", database.check_ready, configuration.DATABASE_READINESS_TIMEOUT_SECONDS
            ),
            *background_probes,
            *readiness_probes,
        )
        try:
            async with configured_integrations(app, configuration, database):
                try:
                    yield
                finally:
                    sender = getattr(app.state, "assistant_sender", None)
                    if sender is not None:
                        await sender.close()
                        del app.state.assistant_sender
        finally:
            if backlog_task is not None:
                backlog_task.cancel()
                await asyncio.gather(backlog_task, return_exceptions=True)
            try:
                try:
                    sender = getattr(app.state, "assistant_sender", None)
                    if sender is not None:
                        await sender.close()
                        del app.state.assistant_sender
                    await database.close()
                finally:
                    if redis_client is not None:
                        await redis_client.aclose()
            finally:
                await asyncio.to_thread(app.state.telemetry.close)
                del app.state.telemetry
                del app.state.database
                logger.info("service_stopped")

    app = FastAPI(title="Maroc Affiliate AI Marketing Assistant", lifespan=lifespan)
    app.state.settings = configuration
    app.state.readiness_probes = readiness_probes
    app.state.rate_limiter = rate_limiter or UnavailableRateLimiter()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(configuration.CORS_ALLOW_ORIGINS),
        allow_credentials=False,
        allow_methods=list(CORS_METHODS),
        allow_headers=list(CORS_HEADERS),
        expose_headers=list(CORS_EXPOSE_HEADERS),
        max_age=0,
    )
    app.add_middleware(
        SecurityMiddleware,
        max_body_bytes=configuration.MAX_REQUEST_BODY_BYTES,
        allowed_origins=configuration.CORS_ALLOW_ORIGINS,
    )
    app.add_middleware(TelemetryMiddleware)
    app.add_middleware(RequestContextMiddleware)
    register_error_handlers(app)
    app.include_router(router)
    if configuration.METRICS_ENABLED:
        app.add_route(
            "/internal/metrics", metrics_response, methods=["GET"], include_in_schema=False
        )
    return app
~~~

**Chno katakhod w katrje3.** Factory katakhod Settings testable, probes, limiter w telemetry; katrje3 FastAPI b closure 3la configuration.
**Tbe3 l-blocs b tartib.** Load config happens 9bel registration. Unique probe validation prevents one name from describing two dependencies. add_middleware registers wrappers, include_router registers routes, optional metrics hidden from schema.
**F runtime w memory.** Uvicorn --factory ycall create_app once per serving process; no per-request reparse d env. App.state holds per-process refs. Request order outer context, telemetry, security, CORS.
**Trace b data synthétique.** Inject settings into factory A only; B b settings provider absent. Factory A mock adaptor available, B provider lookup canonical unavailable. No migration automatically.
**L-failure li khassek t9der tfesser.** If config invalid, factory raises before serving. Middleware ordering matters: a denial must still have request ID. Alternative ASGI factory per environment, same graph tests easier than globals.
**Fin tverify.** [conftest.py](tests/conftest.py).
**Jarrab bo7dek.** Write factory with explicit context manager and fake port, then test startup mutation count and clean shutdown.

### Lifetime d pool w background task

**Source directe.** [src/marketing_ai/main.py:55–122](src/marketing_ai/main.py#L55).

~~~python
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        configure_logging(environment=configuration.ENVIRONMENT, level=configuration.LOG_LEVEL)
        logger = logging.getLogger(__name__)
        logger.info("service_started")
        app.state.telemetry = telemetry or configure_telemetry(configuration)
        redis_client = create_redis_client(configuration) if configuration.REDIS_URL else None
        app.state.rate_limiter = rate_limiter or (
            RedisRateLimiter(
                client=redis_client,
                authenticated_per_minute=configuration.RATE_LIMIT_AUTHENTICATED_PER_MINUTE,
                ai_per_minute=configuration.RATE_LIMIT_AI_ENDPOINTS_PER_MINUTE,
                timeout_seconds=configuration.REDIS_SOCKET_TIMEOUT_SECONDS,
            )
            if redis_client is not None and configuration.REDIS_SOCKET_TIMEOUT_SECONDS is not None
            else UnavailableRateLimiter()
        )
        database = Database(configuration)
        app.state.database = database
        backlog_task = (
            asyncio.create_task(collect_backlogs(configuration, database, redis_client))
            if configuration.METRICS_ENABLED and redis_client is not None
            else None
        )
        background_probes: tuple[ReadinessProbe, ...] = ()
        if redis_client is not None:

            async def check_redis() -> bool:
                return await redis_ready(redis_client)

            assert configuration.REDIS_SOCKET_TIMEOUT_SECONDS is not None
            background_probes = (
                ReadinessProbe("redis", check_redis, configuration.REDIS_SOCKET_TIMEOUT_SECONDS),
            )
        app.state.readiness_probes = (
            ReadinessProbe(
                "postgresql", database.check_ready, configuration.DATABASE_READINESS_TIMEOUT_SECONDS
            ),
            *background_probes,
            *readiness_probes,
        )
        try:
            async with configured_integrations(app, configuration, database):
                try:
                    yield
                finally:
                    sender = getattr(app.state, "assistant_sender", None)
                    if sender is not None:
                        await sender.close()
                        del app.state.assistant_sender
        finally:
            if backlog_task is not None:
                backlog_task.cancel()
                await asyncio.gather(backlog_task, return_exceptions=True)
            try:
                try:
                    sender = getattr(app.state, "assistant_sender", None)
                    if sender is not None:
                        await sender.close()
                        del app.state.assistant_sender
                    await database.close()
                finally:
                    if redis_client is not None:
                        await redis_client.aclose()
            finally:
                await asyncio.to_thread(app.state.telemetry.close)
                del app.state.telemetry
                del app.state.database
                logger.info("service_stopped")
~~~

**Chno katakhod w katrje3.** Lifespan gets app populated b settings; yields while server accepts traffic, finalizers close owned resources.
**Tbe3 l-blocs b tartib.** Configure logging/telemetry, Redis client/limiter, SQL engine, optional backlog task, named readiness probes. Compose providers inside context. Stop assistant before closing HTTP/SQL. Cancel backlog and await results.
**F runtime w memory.** Task objects keep coroutine frames and app.refs. aclose releases Redis connections; engine dispose drops idle pool; to_thread lets blocking exporter shutdown run outside loop.
**Trace b data synthétique.** Start app w Redis config absent: limiter unavailable, DB probe exists, no Redis probe. Server start does not prove underlying connection success. After yield cleanup stops task before DB disposed.
**L-failure li khassek t9der tfesser.** Resource lifetime misordered -> in-flight persist uses closed dependencies. Configure failure before try is a different cleanup boundary. Keep try/finally near allocation or AsyncExitStack for simpler reverse cleanup.
**Fin tverify.** [conftest.py](tests/conftest.py).
**Jarrab bo7dek.** Implement fake clients recording open and close, inject exception after second open, check event sequence.

### Validation error sanitization

**Source directe.** [src/marketing_ai/core/config.py:645–658](src/marketing_ai/core/config.py#L645).

~~~python
def load_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as exc:
        failures = []
        for error in exc.errors(include_input=False, include_context=False, include_url=False):
            if error["type"] in {"observability_missing", "integration_missing"}:
                failures.append(error["msg"])
                continue
            field = str(error["loc"][0]) if error["loc"] else "configuration_relationships"
            failures.append(f"{field}: {error['type']}")
        raise ConfigurationError("Invalid configuration: " + "; ".join(failures)) from None
    except SettingsError:
        raise ConfigurationError("Invalid configuration: environment could not be parsed") from None
~~~

**Chno katakhod w katrje3.** No arg, either Settings or ConfigurationError; validation happens through pydantic-settings sources.
**Tbe3 l-blocs b tartib.** Build Settings, catch Pydantic validation error, extract safe field location/type, exclude raw values. from None suppresses chained input-rich exception formatting.
**F runtime w memory.** Type annotations become runtime schema built for model class. Compiled validator transforms raw env strings. SecretStr masks repr, protected value still accessible via explicit accessor.
**Trace b data synthétique.** Synthetic required int 'abc' -> code int_parsing, error summary no original value. Optional empty integrations normalized before model-level relationships.
**L-failure li khassek t9der tfesser.** Never log ValidationError input unfiltered; same missing fields inside Compose interpolation and app schema are separate failures. Dict type checking alone won't parse env.
**Fin tverify.** [conftest.py](tests/conftest.py).
**Jarrab bo7dek.** Create local Pydantic BaseSettings with one positive int, print only loc/type from captured error.

### Optional composition under one HTTP pool

**Source directe.** [src/marketing_ai/runtime/integrations.py:63–132](src/marketing_ai/runtime/integrations.py#L63).

~~~python
async def configured_integrations(
    app: FastAPI, settings: Settings, database: Database
) -> AsyncIterator[None]:
    installed: list[str] = []
    async with httpx2.AsyncClient(trust_env=False) as http:

        def install(name: str, value: object) -> None:
            # A caller-provided composition port remains caller owned.
            if getattr(app.state, name, None) is None:
                setattr(app.state, name, value)
                installed.append(name)

        try:
            if all(
                (
                    settings.CATALOG_SERVICE_BASE_URL,
                    settings.INVENTORY_SERVICE_BASE_URL,
                    settings.ORDERS_SERVICE_BASE_URL,
                    settings.CONTENT_HUB_SERVICE_BASE_URL,
                )
            ):
                service = ProductAdvertisingContextService(
                    catalog=CatalogClient.from_settings(settings=settings, http_client=http),
                    inventory=InventoryClient.from_settings(settings=settings, http_client=http),
                    orders=OrdersClient.from_settings(settings=settings, http_client=http),
                    content_hub=ContentHubClient.from_settings(settings=settings, http_client=http),
                )
                install("ai_context_loader", ProductContextLoader(service))
            if settings.OPENAI_ENABLED:
                install("llm_provider", LlmClient(OpenAiTransport(settings, http)))
            if settings.META_TOKEN_VAULT_FACTORY:
                try:
                    module, name = settings.META_TOKEN_VAULT_FACTORY.split(":")
                    vault = getattr(import_module(module), name)(settings)
                    if not isinstance(vault, EnvelopeTokenVault):
                        raise ValueError
                except Exception:
                    raise ConfigurationError(
                        "META_TOKEN_VAULT_FACTORY must supply a protected EnvelopeTokenVault"
                    ) from None
                install("meta_token_vault", vault)
            if settings.META_MCP_BASE_URL and settings.META_CREDENTIAL_RESOLVER_FACTORY:
                resolver = load_credential_resolver(settings)
                config = MetaReadClientConfig(
                    settings.META_MCP_BASE_URL,
                    settings.META_WRITE_TIMEOUT_SECONDS,
                    settings.MAX_RETRIES_META_WRITE,
                )
                # The gateway defaults to reads. Explicit writes also pass the SQL barrier.
                mutation = None
                if settings.META_LIVE_WRITES_ENABLED:
                    mutation = MetaMutationClient(
                        config=config,
                        http_client=http,
                        credential_resolver=resolver,
                        writes=SqlWriteControl(database, settings),
                    )
                install(
                    "meta_ads_gateway",
                    MetaMcpGateway(
                        MetaMcpClient(
                            config=config, http_client=http, credential_resolver=resolver
                        ),
                        mutation,
                    ),
                )
            yield
        finally:
            for name in installed:
                delattr(app.state, name)
~~~

**Chno katakhod w katrje3.** Receives FastAPI, typed Settings, Database; yields after optional ports installed.
**Tbe3 l-blocs b tartib.** Shared AsyncClient trust_env=False. Commerce requires four origins then composes readers. OpenAI uses enable gate. Vault factory loaded from trusted path, must be EnvelopeTokenVault. Meta read gateway requires resolver, write client extra live flag and SQL barrier.
**F runtime w memory.** Closing context frees HTTP pool; installed list tracks which names belong to this context. Caller-provided app.state values survive finalization. Each app instance owns config and net lifecycle independently.
**Trace b data synthétique.** Prepopulate mock llm_provider; install respects it. Change only OPENAI_ENABLED plus missing key -> validation rejects rather than composing. Missing Meta resolver -> no gateway installed.
**L-failure li khassek t9der tfesser.** A config module:callable is trusted code, never user-controlled. Healthy core can coexist provider unavailable. Alternatives dependency libraries or explicit composition object; still need ownership of lifetime.
**Fin tverify.** [REAL_INTEGRATION_RESULTS.md](docs/verification/REAL_INTEGRATION_RESULTS.md).
**Jarrab bo7dek.** Compose three fake clients, add partial-dependency check, prove fixture override is not deleted.

### Readiness has a deadline

**Source directe.** [src/marketing_ai/api/v1/health.py:28–43](src/marketing_ai/api/v1/health.py#L28).

~~~python
async def run_probe(probe: ReadinessProbe) -> bool:
    started = perf_counter()
    try:
        async with asyncio.timeout(probe.timeout_seconds):
            result = await probe.check()
            if type(result) is not bool or not result:
                raise ValueError("Invalid or unsuccessful readiness result")
    except Exception:
        logger.warning(
            "readiness_check_failed", extra={"duration_ms": (perf_counter() - started) * 1000}
        )
        return False
    logger.info(
        "readiness_check_complete", extra={"duration_ms": (perf_counter() - started) * 1000}
    )
    return True
~~~

**Chno katakhod w katrje3.** A ReadinessProbe carries name callable timeout; coroutine returns bool.
**Tbe3 l-blocs b tartib.** Call probe under bounded timeout; map failed/exception result to false, cancellation propagates where exception type not caught. Probe log carries safe bounded name.
**F runtime w memory.** Per-call timeout cancellation unwinds awaits. SQL driver connect timeout and probe total budget solve different blocking stages. This check returns evidence about dependency reachable now.
**Trace b data synthétique.** Fake times out -> false. The ready router maps non-Redis failure to unavailable and Redis-only false to degraded HTTP 200.
**L-failure li khassek t9der tfesser.** Do not call model paid or Meta mutation to prove health. A pool can saturate after readiness. A positive scalar SQL query does not prove schema head.
**Fin tverify.** [BACKEND_TEST_RESULTS.md](docs/verification/BACKEND_TEST_RESULTS.md).
**Jarrab bo7dek.** Pass async fake with Event wait and a tiny deadline and prove classification without Docker.

### Redis degraded is a different readiness branch

**Source directe.** [src/marketing_ai/api/v1/health.py:47–61](src/marketing_ai/api/v1/health.py#L47).

~~~python
async def ready(
    probes: Annotated[tuple[ReadinessProbe, ...], Depends(get_readiness_probes)],
) -> HealthResponse:
    results = await asyncio.gather(*(run_probe(probe) for probe in probes))
    if any(
        not result for probe, result in zip(probes, results, strict=True) if probe.name != "redis"
    ):
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)
    background = next(
        (result for probe, result in zip(probes, results, strict=True) if probe.name == "redis"),
        None,
    )
    if background is False:
        return HealthResponse(status="degraded", background="unavailable")
    return HealthResponse(status="ready", background="available" if background else None)
~~~

**Chno katakhod w katrje3.** Probes (names + deadlines + calls) kaydkhlo, HealthResponse wla typed ApplicationError kaykhrj.
**Tbe3 l-blocs b tartib.** gather kayrun named probes independently. Failed non-Redis maps unavailable. Failed Redis separately maps body degraded/background unavailable.
**F runtime w memory.** One probe coroutine failing normally returns bool from runner, outer gather can report each dependency. Readiness key decision is Python branch not Docker guess.
**Trace b data synthétique.** PostgreSQL True and Redis False gives degraded HTTP 200. PostgreSQL False gives typed 503. App liveness independent.
**L-failure li khassek t9der tfesser.** Ma tfilterich health with HTTP == 200 alone ila need background capacity. Production acceptance separate safe broker smoke.
**Fin tverify.** [P15-background-performance-sync.md](docs/learning/P15-background-performance-sync.md).
**Jarrab bo7dek.** Write table 4 combinations plus optional no Redis. Assert JSON semantic alongside HTTP codes.

### Request identity context w cleanup

**Source directe.** [src/marketing_ai/api/middleware.py:35–76](src/marketing_ai/api/middleware.py#L35).

~~~python
    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = Headers(scope=scope)
        request_id = safe_id(headers, "x-request-id") or str(uuid4())
        correlation_id = safe_id(headers, "x-correlation-id") or request_id
        state = scope.setdefault("state", {})
        state.update(request_id=request_id, correlation_id=correlation_id)
        request_token = request_id_context.set(request_id)
        correlation_token = correlation_id_context.set(correlation_id)
        started = perf_counter()
        status_code = 500

        async def send_with_context(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                outgoing = MutableHeaders(scope=message)
                outgoing["X-Request-ID"] = request_id
                outgoing["X-Correlation-ID"] = correlation_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_context)
        except asyncio.CancelledError:
            logger.info("http_request_cancelled")
            raise
        except Exception:
            logger.error("http_request_failed", extra={"status_code": 500})
            raise
        else:
            logger.info(
                "http_request_complete",
                extra={
                    "status_code": status_code,
                    "duration_ms": (perf_counter() - started) * 1000,
                },
            )
        finally:
            request_id_context.reset(request_token)
            correlation_id_context.reset(correlation_token)
~~~

**Chno katakhod w katrje3.** ASGI scope/receive/send, mutates safe state and wraps send for HTTP only.
**Tbe3 l-blocs b tartib.** Select safe IDs or synthesize fallback. Put request/correlation on scope state and context vars, attach safe headers, reset contextual tokens in finally.
**F runtime w memory.** ContextVar extends task-local context. Copy may pass to child task; deployment cross-process propagation separate explicit headers.
**Trace b data synthétique.** Two simultaneous requests A/B carry distinct safe request IDs through same middleware instance. On unwind state reset to previous local scope.
**L-failure li khassek t9der tfesser.** Mutable process-global context would leak diagnostics across concurrent requests. Safe ID parsing limits raw logging. Request IDs never authorize seller access.
**Fin tverify.** [test_headers.py](tests/security/test_headers.py).
**Jarrab bo7dek.** Implement ContextVar across two tasks and assert reset occurs even exception downstream.

<a id="walk-02"></a>

## Walk 02. Identity, seller scope w admission

Trace bytes → typed Principal → admission → permission → scope → repository query. HMAC can validate principal without authorizing any specific row. App-controlled trust remains separate from CORS and provider credentials.

Qsem l-request l bytes li katsift client, claims li tverifyw, principal li kaytsta3mel application, query li katsift l database. Ma thbezch f `jwt.decode`: signature compatible ma kat3tich 7e9 3la ay record. Ila seller A kaytsowl 3la draft dyal B, l-query khas t9leb 3la tuple A w draft B w matl9a walo. F debugger ila l-repository kayreturni record mn seller B, qelleb 3la scope predicate f repository, 7it helper `get_owned_resource` kaytikel 3la contract dyal had port.

### Signed bytes w typed claim construction

**Source directe.** [src/marketing_ai/core/security.py:107–159](src/marketing_ai/core/security.py#L107).

~~~python
    def verify(self, token: str) -> Principal:
        if not isinstance(token, str):
            _reject()
        parts = token.split(".")
        if len(parts) != 3 or any(not part for part in parts):
            _reject()
        encoded_header, encoded_claims, encoded_signature = parts
        header = _decode_json(encoded_header)
        if header.get("alg") != "HS256" or ("typ" in header and header.get("typ") != "JWT"):
            _reject()
        supplied_signature = _decode_base64url(encoded_signature)
        expected_signature = hmac.digest(
            self._signing_secret,
            f"{encoded_header}.{encoded_claims}".encode("ascii"),
            hashlib.sha256,
        )
        if not hmac.compare_digest(expected_signature, supplied_signature):
            _reject()

        claims = _decode_json(encoded_claims)
        if claims.get("iss") != self._issuer or not self._has_expected_audience(claims.get("aud")):
            _reject()
        expires_at = claims.get("exp")
        if isinstance(expires_at, bool) or not isinstance(expires_at, int | float):
            _reject()
        try:
            is_expired = not math.isfinite(expires_at) or expires_at <= self._now()
        except OverflowError:
            _reject()
        if is_expired:
            _reject()

        user_id = _uuid_claim(claims, "sub")
        if "user_id" in claims and _uuid_claim(claims, "user_id") != user_id:
            _reject()
        seller_id = _uuid_claim(claims, "seller_id")
        try:
            roles = frozenset(Role(value) for value in _claim_values(claims, "roles"))
            permissions = frozenset(
                Permission(value) for value in _claim_values(claims, "permissions")
            )
        except ValueError:
            _reject()
        platform_admin = claims.get("is_platform_admin", False)
        if not isinstance(platform_admin, bool):
            _reject()
        return Principal(
            user_id=user_id,
            seller_id=seller_id,
            roles=roles,
            permissions=permissions,
            is_platform_admin=platform_admin,
        )
~~~

**Chno katakhod w katrje3.** Token string → Principal, invalid type/shape/signature/claims → identity error.
**Tbe3 l-blocs b tartib.** Split into 3 parts; decode header, fixed HS256 and typ; recompute HMAC digest on original ASCII encoded segments and compare. Only then decode claims. Issuer/audience/finite exp/UUID/duplicates/role enums/strict bool.
**F runtime w memory.** Base64url decode allocates bytes; parsing yields mapping. HMAC verification means bytes match trusted secret, it says nothing about resource ownership. Principal stores identifiers and enum sets, not the JWT.
**Trace b data synthétique.** Given supplied clock 200, exp 200 already expired; exp True rejected despite bool subclass int. If user_id disagrees with sub, reject even if signature passes.
**L-failure li khassek t9der tfesser.** Don't reserialize JSON to verify signature. Don't decode algorithm from untrusted header then choose any algorithm. Share one trusted verifier, test with synthetic fixtures only.
**Fin tverify.** [test_tenant_isolation.py](tests/security/test_tenant_isolation.py).
**Jarrab bo7dek.** Using existing test fixture tokens, map the exact validation stage that rejects expired versus unexpected audience.

### One dependency owns bearer admission

**Source directe.** [src/marketing_ai/api/dependencies.py:69–96](src/marketing_ai/api/dependencies.py#L69).

~~~python
async def get_authenticated_principal(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_identity)],
    verifier: Annotated[IdentityVerifier, Depends(get_identity_verifier)],
    limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
) -> Principal:
    """Translate all bearer-token failures to the canonical unauthenticated error."""
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or len(request.headers.getlist("authorization")) != 1
    ):
        raise ApplicationError(ErrorCode.UNAUTHENTICATED)
    try:
        principal = verifier.verify(credentials.credentials)
    except IdentityVerificationError, ValueError, TypeError:
        raise ApplicationError(ErrorCode.UNAUTHENTICATED) from None
    if not isinstance(principal, Principal):
        raise ApplicationError(ErrorCode.UNAUTHENTICATED)
    request.state.principal = principal
    route = request.scope.get("route")
    await limiter.check(
        seller_id=principal.seller_id,
        principal_id=principal.user_id,
        ai=is_ai_request(method=request.method, route_path=getattr(route, "path", "")),
    )
    request.state.rate_limit_checked = principal.seller_id
    return principal
~~~

**Chno katakhod w katrje3.** Request, HTTP bearer credentials, verifier, limiter → Principal available to dependent functions.
**Tbe3 l-blocs b tartib.** Reject absent/wrong/multiple authorization. Translate verification failures to canonical error. Set principal on request.state, derive AI bit from method/route template, await quota, mark checked seller.
**F runtime w memory.** FastAPI dependency cache commonly reuses same dependency result per request. request.state scope-local; parallel requests may share limiter backend, each has separate principal object.
**Trace b data synthétique.** Same request endpoint asks get_seller_context and permission wrapper. Shared prerequisite normally resolved once. A valid credential with no quota still fails before use case.
**L-failure li khassek t9der tfesser.** Checking permissions before verifying claims makes trust ungrounded. Allow repeated headers can make intermediaries disagree. Quota failure after setting request state cannot authorize a denied route.
**Fin tverify.** [test_rate_limits.py](tests/security/test_rate_limits.py).
**Jarrab bo7dek.** Build dependency override fixture counting verifier/limiter calls and compare one request vs two.

### Uniform missing and foreign outcomes

**Source directe.** [src/marketing_ai/application/identity/authorization.py:38–45](src/marketing_ai/application/identity/authorization.py#L38).

~~~python
async def get_owned_resource(
    repository: SellerScopedLookup[ResourceT], *, context: SellerContext, resource_id: UUID
) -> ResourceT:
    """Load only within the verified tenant and hide cross-tenant existence."""
    resource = await repository.get_for_seller(seller_id=context.seller_id, resource_id=resource_id)
    if resource is None:
        raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
    return resource
~~~

**Chno katakhod w katrje3.** Lookup abstraction gets seller + resource ID; returns owned value or raises canonical error.
**Tbe3 l-blocs b tartib.** Pass verified scope to repository. None becomes canonical 404. This helper trusts repository to honor the scoped contract; it does not revalidate the returned object seller field.
**F runtime w memory.** Compare two UUID values after query; secrecy comes from no unscoped business query and stable response shape, not from UUID entropy.
**Trace b data synthétique.** Rows A/R1 and B/R2 exist. A requests R2; scoped lookup yields None. A requests missing R3; same public 404. A/R1 passes.
**L-failure li khassek t9der tfesser.** Introducing unscoped existence probe can leak object existence or timing differences. Use composite join keys where appropriate; avoid changing privileges client-side.
**Fin tverify.** [test_tenant_isolation.py](tests/security/test_tenant_isolation.py).
**Jarrab bo7dek.** Implement the repository port with scoped predicates, then deliberately return a foreign fake to see the limit of the helper.

### Atomic pair of counters

**Source directe.** [src/marketing_ai/security/rate_limit.py:79–115](src/marketing_ai/security/rate_limit.py#L79).

~~~python
    async def check(self, *, seller_id: UUID, principal_id: UUID, ai: bool) -> None:
        if not isinstance(seller_id, UUID) or not isinstance(principal_id, UUID):
            raise ValueError("Admission requires verified UUID identities")
        namespace = f"http:admit:{{{seller_id}}}"
        keys = [f"{namespace}:all:seller", f"{namespace}:all:user:{principal_id}"]
        limits = [self.authenticated_per_minute] * len(keys)
        if ai:
            keys += [f"{namespace}:ai:seller", f"{namespace}:ai:user:{principal_id}"]
            limits += [self.ai_per_minute] * 2
        kind = "ai" if ai else "authenticated"
        started = perf_counter()
        outcome = "unavailable"
        try:
            try:
                async with asyncio.timeout(self.timeout_seconds):
                    result = await cast(
                        Awaitable[object],
                        self.client.eval(
                            ADMIT_SCRIPT, len(keys), *keys, *(str(value) for value in limits)
                        ),
                    )
                if type(result) is not int or result not in {0, 1}:
                    raise ValueError("Invalid admission result")
            except RedisError, OSError, TimeoutError, ValueError, TypeError:
                logger.warning("http_admission_unavailable")
                raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
            if result == 0:
                outcome = "limited"
                logger.info("http_admission_limited")
                raise ApplicationError(ErrorCode.RATE_LIMITED)
            outcome = "admitted"
        except asyncio.CancelledError:
            outcome = "cancelled"
            raise
        finally:
            ADMISSIONS.labels(kind, outcome).inc()
            LATENCY.labels(kind).observe(perf_counter() - started)
~~~

**Chno katakhod w katrje3.** Verified seller/principal UUID plus AI flag → admission or ApplicationError.
**Tbe3 l-blocs b tartib.** Read Redis UTC time in Lua to form same minute scope; check seller and principal ceilings and AI buckets when relevant. Only allowed path mutates all relevant counters. Redis script serial execution avoids partial decisions among contenders.
**F runtime w memory.** Command arguments encoded, client awaits reply, Lua runs on Redis server in one command. Lua script does not imply disk durability. Limiter timeout bounds client wait but ambiguous successful admission may have been counted.
**Trace b data synthétique.** Synthetic cap 2, seller=1 principal=1; accept -> both 2. Second request arrives cap reached, reject without additional increments. New UTC minute new keys. No Redis -> unavailable.
**L-failure li khassek t9der tfesser.** Non-atomic GET/INCR race can admit more than cap. Sorted-set sliding window smoother but more memory. Portable Redis script may need same-slot planning for cluster if adopted.
**Fin tverify.** [test_rate_limits.py](tests/security/test_rate_limits.py).
**Jarrab bo7dek.** Run pure in-memory simulation of 3 admissions on two principals and assert seller cap wins even when per-principal has room.

### Expected failure mapping

**Source directe.** [src/marketing_ai/api/error_handlers.py:116–117](src/marketing_ai/api/error_handlers.py#L116).

~~~python
async def handle_database_unavailable(request: Request, exc: Exception) -> JSONResponse:
    return error_response(request, ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE))
~~~

**Chno katakhod w katrje3.** Request and exception are handler inputs; returns canonical JSON response.
**Tbe3 l-blocs b tartib.** Map known SQLAlchemy OperationalError/pool timeout as registered. Avoid revealing DB host/query/exception string in public envelope.
**F runtime w memory.** FastAPI exception middleware catches after stack unwind. For streaming headers already sent, transport cannot replace status; use valid stream error contract instead.
**Trace b data synthétique.** Pool saturated → canonical unavailable. Bad unrelated code not classified by this specific handler; internal error remains possible.
**L-failure li khassek t9der tfesser.** 503 after remote call may mean effect occurred. Never infer safe retry from HTTP code alone. More discriminating SQLSTATE policy could distinguish operational failures in future.
**Fin tverify.** [PRODUCTION_GAPS.md](docs/verification/PRODUCTION_GAPS.md).
**Jarrab bo7dek.** Simulate OperationalError and programmer error through local ASGI harness; assert no raw exception details.

### ASGI headers, Origin and bounded body

**Source directe.** [src/marketing_ai/security/headers.py:34–139](src/marketing_ai/security/headers.py#L34).

~~~python
class SecurityMiddleware:
    def __init__(
        self, app: ASGIApp, *, max_body_bytes: int, allowed_origins: tuple[str, ...]
    ) -> None:
        if type(max_body_bytes) is not int or max_body_bytes <= 0:
            raise ValueError("An explicit positive request body limit is required")
        self.app = app
        self.max_body_bytes = max_body_bytes
        self.allowed_origins = frozenset(allowed_origins)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = Headers(scope=scope)

        async def secure_send(message: Message) -> None:
            if message["type"] == "http.response.start":
                outgoing = MutableHeaders(scope=message)
                for name, value in API_HEADERS.items():
                    outgoing[name] = value
                if outgoing.get("content-type", "").startswith("text/event-stream"):
                    outgoing["Cache-Control"] = "no-store, no-transform"
            await send(message)

        async def reject(code: ErrorCode) -> None:
            response = error_response(Request(scope), ApplicationError(code))
            await response(scope, receive, secure_send)

        origins = headers.getlist("origin")
        if origins and (len(origins) != 1 or origins[0] not in self.allowed_origins):
            await reject(ErrorCode.FORBIDDEN)
            return
        lengths = headers.getlist("content-length")
        transfers = headers.getlist("transfer-encoding")
        if transfers and (lengths or len(transfers) != 1 or transfers[0].lower() != "chunked"):
            await reject(ErrorCode.INVALID_REQUEST)
            return
        if lengths and (len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit()):
            await reject(ErrorCode.INVALID_REQUEST)
            return
        if lengths:
            declared = lengths[0].lstrip("0") or "0"
            maximum = str(self.max_body_bytes)
            if len(declared) > len(maximum) or (
                len(declared) == len(maximum) and declared > maximum
            ):
                await reject(ErrorCode.INVALID_REQUEST)
                return
        encodings = headers.getlist("content-encoding")
        if len(encodings) > 1 or (encodings and encodings[0].lower() != "identity"):
            await reject(ErrorCode.INVALID_REQUEST)
            return
        # Preflight is answered by CORS middleware, without draining a body.
        if (
            scope["method"] == "OPTIONS"
            and origins
            and headers.get("access-control-request-method")
        ):
            methods = headers.getlist("access-control-request-method")
            requested_headers = headers.getlist("access-control-request-headers")
            allowed_headers = {name.lower() for name in CORS_HEADERS} | {
                "accept",
                "accept-language",
                "content-language",
            }
            if (
                len(methods) != 1
                or methods[0] not in CORS_METHODS
                or len(requested_headers) > 1
                or any(
                    value.strip().lower() not in allowed_headers
                    for value in (requested_headers[0].split(",") if requested_headers else [])
                )
            ):
                await reject(ErrorCode.FORBIDDEN)
                return
            await self.app(scope, receive, secure_send)
            return
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if message["type"] != "http.request":
                continue
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > self.max_body_bytes:
                await reject(ErrorCode.INVALID_REQUEST)
                return
            body.extend(chunk)
            if not message.get("more_body", False):
                break
        if lengths and int(lengths[0].lstrip("0") or "0") != len(body):
            await reject(ErrorCode.INVALID_REQUEST)
            return
        supplied = False

        async def bounded_receive() -> Message:
            nonlocal supplied
            if supplied:
                return await receive()
            supplied = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, bounded_receive, secure_send)
~~~

**Chno katakhod w katrje3.** ASGI scope and receive/send callbacks, wraps downstream app.
**Tbe3 l-blocs b tartib.** Interpose response header writer, reject unacceptable Origin/Content-Length/body and preserve canonical errors. Actual frame accounting not only trusted declared length.
**F runtime w memory.** Middleware async holds bounded accumulated frames when buffering. After response.start can't emit replacement status. RequestContext outer context retains identifiers.
**Trace b data synthétique.** Synthetic body declared short but chunks exceed configured cap. Check entire guarded receive path before trusting parsed DTO.
**L-failure li khassek t9der tfesser.** CORS/browser policy different from auth, Origin sent by CLI not trust. Limit allocation and never print request body to investigate.
**Fin tverify.** [test_headers.py](tests/security/test_headers.py).
**Jarrab bo7dek.** Build fake receive yielding split body size, reject cumulative above cap with safe response.

<a id="walk-03"></a>

## Walk 03. Session, transaction, CAS w dedup SQL

Per request Session holds mutable identity map and transaction. Explicit commit boundary changes other readers. SQL transaction prevents some local races, network call cannot participate automatically.

Ila bdelti `row.status` f Python, chof chno kayban f `session.dirty`. Ila `flush` daz, chof mn transaction okhra wach l-row jdida katban. Ila `commit` daz, dik sa3a t9der ttesti l-view mn session jdida. F repo kayn `autoflush=False`, donc qbel query dépendante sur une mutation qbel ma t7kem f output chof wach code dar explicit flush wla SQL UPDATE direct. L-identity map t9der t3tik object l9dim f nafs session, surtout attributes retained after commit.

### Engine and AsyncSession wiring

**Source directe.** [src/marketing_ai/infrastructure/database/session.py:118–133](src/marketing_ai/infrastructure/database/session.py#L118).

~~~python
    def __init__(self, settings: Settings) -> None:
        self.engine = create_async_engine(
            settings.DATABASE_URL.get_secret_value(),
            pool_size=settings.DATABASE_POOL_SIZE,
            max_overflow=settings.DATABASE_MAX_OVERFLOW,
            pool_timeout=settings.DATABASE_POOL_TIMEOUT_SECONDS,
            pool_pre_ping=True,
            echo=False,
            hide_parameters=True,
            connect_args={"connect_timeout": settings.DATABASE_CONNECT_TIMEOUT_SECONDS},
        )
        self.session_factory = async_sessionmaker(
            self.engine, expire_on_commit=False, autoflush=False, info={"audit_enabled": True}
        )
        self.readiness_timeout = settings.DATABASE_READINESS_TIMEOUT_SECONDS
        instrument_database(self, settings)
~~~

**Chno katakhod w katrje3.** Typed Settings → engine and session factory retained on Database instance.
**Tbe3 l-blocs b tartib.** create_async_engine with pool size/overflow/pre_ping/driver timeout, hide parameters. Factory autoflush=False expire_on_commit=False plus session info for audit instrumentation.
**F runtime w memory.** AsyncEngine wraps DB driver stack and establishes connections lazily on demand. Session identity map is per-session and transient, session creation differs from physical checkout.
**Trace b data synthétique.** Two concurrent requests create two AsyncSessions. Both begin with no connection on mere construction. A first SELECT borrows one. A commit/close releases connection; object attributes can retain loaded values.
**L-failure li khassek t9der tfesser.** Don't share one AsyncSession across concurrent task branches. Explicit flush needed before relying on SQL query visibility of ORM changes with autoflush disabled. Retained values can be stale.
**Fin tverify.** [conftest.py](tests/conftest.py).
**Jarrab bo7dek.** Create fake async session factory and simulate 3 request scopes, one reserved read and one rollback.

### Context-managed transaction d use case

**Source directe.** [src/marketing_ai/infrastructure/database/transaction.py:22–41](src/marketing_ai/infrastructure/database/transaction.py#L22).

~~~python
async def transaction(session: AsyncSession) -> AsyncIterator[AsyncSession]:
    if session.in_transaction():
        raise RuntimeError("The application must own a fresh transaction; nesting is not implicit")
    started = perf_counter()
    outcome = "failure"
    try:
        async with session.begin():
            yield session
        outcome = "committed"
        logger.info("database_transaction_committed")
    except asyncio.CancelledError:
        outcome = "cancelled"
        logger.info("database_transaction_cancelled")
        raise
    except Exception:
        logger.warning("database_transaction_failed")
        raise
    finally:
        TRANSACTIONS.labels(outcome).inc()
        TRANSACTION_DURATION.labels(outcome).observe(perf_counter() - started)
~~~

**Chno katakhod w katrje3.** Fresh AsyncSession in, yields same session; no automatic nesting, caller controls unit boundary.
**Tbe3 l-blocs b tartib.** Reject session.in_transaction. async with session.begin handles commit/rollback. Mark outcome after exit, CancelledError specific branch, always observe duration/counter.
**F runtime w memory.** Entering Python context controller and opening SQL transaction are related but not always same moment. Called statements checkout connection. A commit network failure leaves knowledge ambiguous.
**Trace b data synthétique.** SELECT before calling transaction can trigger autobegin; outer call then raises fresh transaction error. Exception inside begin context triggers cleanup, Python propagates it.
**L-failure li khassek t9der tfesser.** Nested rollback without begin_nested is wrong. Savepoint gives local partial isolation only, not undoing provider side effects. Do not auto retry failed COMMIT.
**Fin tverify.** [schema.md](docs/database/schema.md).
**Jarrab bo7dek.** Use mock begin context implementing __aenter__/__aexit__; assert success vs exception, and independent transaction ownership.

### Atomic draft insert and conflict inspection

**Source directe.** [src/marketing_ai/infrastructure/database/repositories/campaign_drafts.py:25–65](src/marketing_ai/infrastructure/database/repositories/campaign_drafts.py#L25).

~~~python
    async def create(self, proposal: NewCampaignProposal) -> CampaignProposalCreation:
        draft = CampaignDraftModel(
            draft_id=proposal.draft_id,
            seller_id=proposal.seller_id,
            product_id=proposal.product_id,
            creative_id=proposal.creative_id,
            ad_account_id=proposal.ad_account_id,
            goal=proposal.goal,
            budget_centimes=proposal.budget_centimes,
            instructions=proposal.instructions,
            status=proposal.status,
            version=proposal.version,
            payload_digest=proposal.payload_digest,
            idempotency_key=proposal.idempotency_key,
            created_at=proposal.created_at,
            updated_at=proposal.updated_at,
            ai_proposal=dict(proposal.ai_proposal) if proposal.ai_proposal is not None else None,
            ai_prompt_version=proposal.ai_prompt_version,
            ai_model_version=proposal.ai_model_version,
            ai_input_tokens=proposal.ai_input_tokens,
            ai_output_tokens=proposal.ai_output_tokens,
            ai_estimated_cost_centimes=proposal.ai_estimated_cost_centimes,
            ai_generated_at=proposal.ai_generated_at,
        )
        if proposal.idempotency_key is None:
            self._session.add(draft)
            await self._session.flush()
            return CampaignProposalCreation(draft=draft, created=True)

        try:
            async with self._session.begin_nested():
                self._session.add(draft)
                await self._session.flush()
        except IntegrityError:
            existing = await self.by_idempotency_key(
                seller_id=proposal.seller_id, key=proposal.idempotency_key
            )
            if existing is None:
                raise
            return CampaignProposalCreation(draft=existing, created=False)
        return CampaignProposalCreation(draft=draft, created=True)
~~~

**Chno katakhod w katrje3.** Receives NewCampaignProposal with optional key and ai data; returns creation wrapper with row and flag.
**Tbe3 l-blocs b tartib.** Persist row via insert/model output path; PostgreSQL ON CONFLICT logic for seller/key scopes duplicates. Existing key record looked up, application validates digest then chooses replay or conflict.
**F runtime w memory.** Indexes determine conflict on concurrent inserts; rival may wait until transaction outcome. Rows only visible according to isolation. Repository doesn't own final API commit.
**Trace b data synthétique.** A/S,K with 5,000 stored. B/S,K with changed proposal sees existing row, created false, use case rejects mismatched digest. Seller T same K belongs different tuple.
**L-failure li khassek t9der tfesser.** Check-only-before-insert without constraint races. No key branch creates distinct drafts. Durable record unique does not dedupe paid provider attempts held earlier.
**Fin tverify.** [test_campaign_draft_repository.py](tests/integration/proposals/test_campaign_draft_repository.py).
**Jarrab bo7dek.** Build in-memory unique mapping storing (seller,key,digest); simulate concurrent callers and document what fake cannot prove.

### Compare-and-set revision

**Source directe.** [src/marketing_ai/infrastructure/database/repositories/campaign_drafts.py:160–185](src/marketing_ai/infrastructure/database/repositories/campaign_drafts.py#L160).

~~~python
    async def set_approval_status(
        self,
        *,
        seller_id: UUID,
        draft_id: UUID,
        expected_version: int,
        status: str,
        now: datetime,
    ) -> CampaignProposalRecord:
        result = await self._session.execute(
            update(CampaignDraftModel)
            .where(
                CampaignDraftModel.seller_id == seller_id,
                CampaignDraftModel.draft_id == draft_id,
                CampaignDraftModel.version == expected_version,
            )
            .values(status=status, version=CampaignDraftModel.version + 1, updated_at=now)
            .returning(CampaignDraftModel)
        )
        model = result.scalar_one_or_none()
        if model is None:
            existing = await self.get(seller_id=seller_id, draft_id=draft_id)
            if existing is None:
                raise LookupError("Campaign proposal not found")
            raise RuntimeError("Campaign proposal version changed")
        return cast(CampaignProposalRecord, model)
~~~

**Chno katakhod w katrje3.** Seller and draft, expected version and status → updated row or state-conflict signaling according to repository.
**Tbe3 l-blocs b tartib.** UPDATE predicate combines seller/id/version; writes status and advances version. Return value/row count reflects whether expected row still available.
**F runtime w memory.** SQL predicate evaluated against visible current row; waiting transactions recheck target after concurrent update. DB lock lasts until app commit. Python DTO read earlier may be stale.
**Trace b data synthétique.** Rows A,D version 4. Worker X writes expected 4→5. Worker Y also expected 4, proceeds after lock, no matching version -> no success.
**L-failure li khassek t9der tfesser.** Version guards prevent lost update for this path. Reading version then unconditional UPDATE defeats guard. Distinguish a version conflict from no-resource privacy behavior at API boundary.
**Fin tverify.** [schema.md](docs/database/schema.md).
**Jarrab bo7dek.** Simulate update using immutable dict snapshots then add CAS, show how compare result changes with two writers.

### Persist logical write identity

**Source directe.** [src/marketing_ai/infrastructure/database/repositories/idempotency.py:41–61](src/marketing_ai/infrastructure/database/repositories/idempotency.py#L41).

~~~python
    async def create(self, record: IdempotencyRecord) -> IdempotencyRecord:
        if record.execution_id is None:
            raise ValueError("P12 idempotency records require an execution")
        model = IdempotencyRecordModel(
            seller_id=record.seller_id,
            key=record.key,
            payload_hash=record.payload_hash.digest,
            execution_id=record.execution_id,
            created_at=record.created_at,
            expires_at=record.expires_at,
        )
        try:
            async with self._session.begin_nested():
                self._session.add(model)
                await self._session.flush()
        except IntegrityError:
            existing = await self.get(seller_id=record.seller_id, key=record.key)
            if existing is None:
                raise
            return existing
        return _entity(model)
~~~

**Chno katakhod w katrje3.** Takes IdempotencyRecord; returns bool recording insert or conflict.
**Tbe3 l-blocs b tartib.** Insert scoped key/expiry/execution references ON CONFLICT DO NOTHING. Check returned inserted identity. Transaction commit belongs to route/service owner.
**F runtime w memory.** Unique index arbitrates matching seller/key; local session cannot undo remote effects. Digest validation occurs at business layer, not index alone.
**Trace b data synthétique.** Request A creates row pointing E1. Race B points E2 but key conflict; caller reconciles or cleans candidate, never assume B's E2 owns dispatch.
**L-failure li khassek t9der tfesser.** Missing uniqueness could yield two local executions. TTL cleanup cannot discard external effects. SQL locks and idempotency are complementary.
**Fin tverify.** [test_reconciliation.py](tests/integration/campaigns/test_reconciliation.py).
**Jarrab bo7dek.** Design two synthetic rows and demonstrate what HAVING count()>1 would detect without constraint.

### Alembic revision graph sanity

**Source directe.** [src/marketing_ai/infrastructure/database/migrations.py:24–28](src/marketing_ai/infrastructure/database/migrations.py#L24).

~~~python
def single_head(config: Config) -> str:
    heads = ScriptDirectory.from_config(config).get_heads()
    if len(heads) != 1:
        raise MigrationCheckError("Expected exactly one migration head")
    return heads[0]
~~~

**Chno katakhod w katrje3.** Alembic Config -> unique schema revision ID.
**Tbe3 l-blocs b tartib.** Build ScriptDirectory and inspect heads, fail when multiple or absent as repository code specifies.
**F runtime w memory.** Revision metadata is ordered dependency graph, schemas actually changed by migrations. CLI may import migration module metadata under trusted code.
**Trace b data synthétique.** Mock branch A and B both heads -> reject ambiguous expected revision. One head unknown DB current still rejected by separate check.
**L-failure li khassek t9der tfesser.** Do not pick most recent filename to define schema head. Keep reviewed compatibility tests on real PostgreSQL separate.
**Fin tverify.** [test_migrations.py](tests/integration/database/test_migrations.py).
**Jarrab bo7dek.** Make mini DAG with fork and merge, reason when unique head changes.

<a id="walk-04"></a>

## Walk 04. Objects métier, canonical JSON w exact money

Model types carry exact units and state transitions. Ratios and money differ. Frozen object copy pitfall was diagnosed by comparing metadata as well as status. Domain rules operate on provided current facts.

Bda b string "49.99", chouf kifach Decimal kay7fed 4999/100, mn b3d divmod kaykherej 4,999 centimes. Ila bdlti l-input l "49.999", l-remainder khasso ywerri fraction dyal centime li ma t9derch tekhzen f model. F approval tbe3 had int m3a currency f payload. JSON sorted object keys, list order b9at material. T9der tbedel smiya dyal variable f code bla digest ytbdel, walakin ila l-value tbeddlat b centime wa7d, l-digest l9dim ma y9derch yb9a same canonical evidence.

### Decimal f input w integer centimes f domain

**Source directe.** [src/marketing_ai/domain/advertising/value_objects.py:37–49](src/marketing_ai/domain/advertising/value_objects.py#L37).

~~~python
    def from_decimal(cls, amount: Decimal, currency: str) -> "Money":
        if not isinstance(amount, Decimal) or not amount.is_finite():
            raise DomainError(
                DomainErrorCode.INVALID_VALUE_OBJECT, "Money requires a finite Decimal"
            )
        numerator, denominator = amount.as_integer_ratio()
        centimes, remainder = divmod(numerator * CENTIMES_PER_MAJOR_UNIT, denominator)
        if remainder:
            raise DomainError(
                DomainErrorCode.INVALID_VALUE_OBJECT,
                "Money amount cannot contain fractions of a centime",
            )
        return cls(centimes=centimes, currency=currency)
~~~

**Chno katakhod w katrje3.** Decimal plus currency → Money, reject invalid numeric scale/range per implementation.
**Tbe3 l-blocs b tartib.** Check exact Decimal type/value, derive integer centime amount without relying on rounding. Construct value object with currency validation.
**F runtime w memory.** Binary float repr conversion can hide precision loss. Decimal arithmetic context matters; input checks preserve exact scale. Object equality includes currency.
**Trace b data synthétique.** '49.99' maps 4,999. '49.999' cannot map centimes exactly. Compare 4,999 with configured min amount using same units.
**L-failure li khassek t9der tfesser.** Using float * 100 and int truncation can turn a centime into wrong amount. Decimal is good for input/ratio; DB uses integer aggregates.
**Fin tverify.** [test_profitability.py](tests/unit/analytics/test_profitability.py).
**Jarrab bo7dek.** Implement exact string cents for positive amounts and compare 0.29 with float→int truncation.

### Compose deterministic denials

**Source directe.** [src/marketing_ai/domain/advertising/policies.py:205–214](src/marketing_ai/domain/advertising/policies.py#L205).

~~~python
def product_eligibility(
    value: ProductEligibilityInput, config: AdvertisingPolicyConfig
) -> PolicyDecision:
    """Compose every required gate; low-confidence rates are failures, never defaults."""
    return _combine(
        stock_eligibility(value, config),
        gross_margin_eligibility(value, config),
        cancellation_rate_eligibility(value, config),
        return_rate_eligibility(value, config),
    )
~~~

**Chno katakhod w katrje3.** ProductEligibilityInput and config -> PolicyDecision with reason codes.
**Tbe3 l-blocs b tartib.** Combine stock, margin, cancellation and return checks, each own threshold/sample semantics. Named settings passed through policy object.
**F runtime w memory.** No I/O, pure decision compares values. Can test arbitrary boundary offsets in-memory. Input is snapshot; future dispatch may require reload.
**Trace b data synthétique.** Available units one under minimum, margin above and known risks valid -> stock reason. Missing/confidence issue carries separate reason, don't invent rates.
**L-failure li khassek t9der tfesser.** Copying policy into React creates drift and grants no authority. A pure rules engine improves maintainability when rules multiply, adds abstraction and config semantics.
**Fin tverify.** [test_publication_audit_regressions.py](tests/unit/campaigns/test_publication_audit_regressions.py).
**Jarrab bo7dek.** Create three fake decisions and a combine function preserving stable reasons; assert multiple failures.

### Stable normalization before SHA-256

**Source directe.** [src/marketing_ai/domain/advertising/policies.py:293–306](src/marketing_ai/domain/advertising/policies.py#L293).

~~~python
def canonical_execution_payload(payload: Mapping[str, object]) -> bytes:
    """Encode the complete material execution payload deterministically for approval."""
    if not isinstance(payload, Mapping):
        raise DomainError(
            DomainErrorCode.INVALID_VALUE_OBJECT, "Execution payload must be a mapping"
        )
    canonical = _canonical_value(payload)
    return json.dumps(
        canonical,
        allow_nan=False,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
~~~

**Chno katakhod w katrje3.** Mapping with supported values → UTF-8 canonical bytes; unsupported type rejected.
**Tbe3 l-blocs b tartib.** Normalize nested values, sorted keys, compact separators, preserve agreed Unicode, disallow NaN. PayloadHash wraps bytes digest via helper.
**F runtime w memory.** Encoding allocates bytes; sorting O(k log k) per mapping, arrays order matters. Hash is equality check, no authorization or confidentiality by itself.
**Trace b data synthétique.** Two dict insertion orders for creative and budget normalize equal; change budget one centime changes digest. Change list order changes bytes unless schema normalization earlier explicitly does so.
**L-failure li khassek t9der tfesser.** Do not accept arbitrary floats or hash Python repr. Adopting standard canonical JSON must version format and historical approval material.
**Fin tverify.** [test_approval_tampering.py](tests/security/test_approval_tampering.py).
**Jarrab bo7dek.** Generate hashes using stdlib for same mappings inverted and matching changed list order, predict before run.

### Identity metadata across a frozen transition

**Source directe.** [src/marketing_ai/domain/advertising/entities.py:234–245](src/marketing_ai/domain/advertising/entities.py#L234).

~~~python
    def _consume(self) -> "ApprovalRequest":
        if self.status is not ApprovalStatus.APPROVED:
            raise DomainError(
                DomainErrorCode.INVALID_APPROVAL, "Only granted approvals may be consumed"
            )
        consumed = replace(self)
        # dataclasses.replace rebuilds init=False fields from their defaults.
        # The durable consumed decision must retain its original actor and time.
        object.__setattr__(consumed, "status", ApprovalStatus.CONSUMED)
        object.__setattr__(consumed, "decided_by", self.decided_by)
        object.__setattr__(consumed, "decided_at", self.decided_at)
        return consumed
~~~

**Chno katakhod w katrje3.** Uses approved immutable ApprovalRequest, returns consumed copy or DomainError.
**Tbe3 l-blocs b tartib.** Check approved state/approver. replace creates separate object; explicitly copy init=False decision fields; state moves CONSUMED without mutation of original.
**F runtime w memory.** Frozen prevents ordinary attribute assignment, internal object.__setattr__ reconstructs sanctioned transition. Dataclass replace calls constructor wrt init fields; does not retain init=False automatically.
**Trace b data synthétique.** Before: APPROVED, decided_by A/time t. After: old instance same, new instance CONSUMED with provenance retained. Repository _entity can reconstruct.
**L-failure li khassek t9der tfesser.** D01 history: forgetting explicit decision fields caused state unusable after provider created. Keep one transition constructor or persist typed immutable snapshot. Avoid fake metadata.
**Fin tverify.** [test_publication_audit_regressions.py](tests/unit/campaigns/test_publication_audit_regressions.py).
**Jarrab bo7dek.** Use frozen dataclass with init=False and show replace difference in repr, add restoration in transition.

### Valid edge table instead of direct status assignment

**Source directe.** [src/marketing_ai/domain/advertising/services.py:55–66](src/marketing_ai/domain/advertising/services.py#L55).

~~~python
def transition_campaign(campaign: CampaignDraft, trigger: CampaignTrigger) -> CampaignDraft:
    """Return a new campaign only when the documented transition exists."""
    if not isinstance(campaign, CampaignDraft) or not isinstance(trigger, CampaignTrigger):
        raise DomainError(
            DomainErrorCode.INVALID_VALUE_OBJECT, "Campaign and trigger must use domain types"
        )
    state = CAMPAIGN_TRANSITIONS.get((campaign.state, trigger))
    if state is None:
        raise DomainError(
            DomainErrorCode.INVALID_STATE_TRANSITION, "Campaign transition is not allowed"
        )
    return campaign._with_transition(state)
~~~

**Chno katakhod w katrje3.** Current CampaignStatus and CampaignTransition → next status or typed DomainError.
**Tbe3 l-blocs b tartib.** Ensure valid enum types; lookup pair in supported transition table; disallow missing edge.
**F runtime w memory.** O(1) common dictionary lookup for enum tuple. Local mathematical state machine does not automatically change DB or remote state.
**Trace b data synthétique.** Current EXECUTING with confirm published can map PUBLISHED. DRAFT plus a completion event that skips approval illegal. Compare implementation table before testing edge.
**L-failure li khassek t9der tfesser.** Assigning status string by relation inference can skip policy. Graph state and business lifecycle are different forms of transition.
**Fin tverify.** [campaign-state-machine.md](docs/architecture/campaign-state-machine.md).
**Jarrab bo7dek.** Construct partial finite state map with one allowed and one rejected edge; assert original state immutable.

<a id="walk-05"></a>

## Walk 05. Commerce reads, concurrent inputs w scope

Concurrent safe reads are not a distributed snapshot. Compare identity fields after typed parsing. A mapper never substitutes missing inventory or orders evidence for valid authority.

Dir fake catalog yjib result, fake inventory ytsenna Event, w fake Orders ythrow. B default `gather`, l-error howa li ghadi ychouf caller, l-khra t9der tb9a khddama ila ma tsaddach loop w ma tcancellatch. Hadchi kayfesser 3lach counts dyal provider requests y9dro ykono ktar mn responses li katbano success. Ila bghiti child cancellation group, qarn m3a TaskGroup w bddl test expectations, 7it scheduling w failure propagation ghadi ytbdlo.

### Four coroutine results and trust checks

**Source directe.** [src/marketing_ai/application/context/product_context.py:132–156](src/marketing_ai/application/context/product_context.py#L132).

~~~python
    async def get_context(
        self, *, seller_id: UUID, product_id: UUID, creative_id: UUID
    ) -> ProductAdvertisingContext:
        product, inventory, order_outcomes, creative = await asyncio.gather(
            self._catalog.get_product(seller_id=seller_id, product_id=product_id),
            self._inventory.get_summary(seller_id=seller_id, product_id=product_id),
            self._orders.get_outcome_summary(seller_id=seller_id, product_id=product_id),
            self._content_hub.get_creative(seller_id=seller_id, creative_id=creative_id),
        )
        resources = (product, inventory, order_outcomes, creative)
        if any(resource.seller_id != seller_id for resource in resources):
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if any(
            resource.product_id != product_id for resource in (product, inventory, order_outcomes)
        ):
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        if creative.creative_id != creative_id:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        return ProductAdvertisingContext(
            seller_id=seller_id,
            product=product,
            inventory=inventory,
            order_outcomes=order_outcomes,
            creative=creative,
        )
~~~

**Chno katakhod w katrje3.** Verified seller, product, creative IDs → typed context of catalog, inventory, orders and content metadata.
**Tbe3 l-blocs b tartib.** Await asyncio.gather for 4 reads; unpack original argument order, verify seller for every object, product ID for 3 facts and creative ID independent.
**F runtime w memory.** Coroutines hold local refs until complete. gather propagates first exception; siblings can continue. TaskGroup cancellation behavior differs if replacing. Network latency near slowest parallel read, plus validation.
**Trace b data synthétique.** Inventory completes first but slot 2. Content Hub returns same seller wrong creative -> invalid upstream. No partial context enters graph.
**L-failure li khassek t9der tfesser.** Never combine facts only by seller match. Partial stock must not be interpreted zero or good. Concurrent requests to four upstreams multiply total I/O load.
**Fin tverify.** [test_catalog_contract.py](tests/contract/internal/test_catalog_contract.py).
**Jarrab bo7dek.** Use delays completing out of order and print mapping, then make one wrong UUID branch.

### Common transport with precise failure mapping

**Source directe.** [src/marketing_ai/infrastructure/integrations/common.py:93–148](src/marketing_ai/infrastructure/integrations/common.py#L93).

~~~python
    async def get_json(self, *, seller_id: UUID, path: str) -> Mapping[str, object]:
        if not isinstance(seller_id, UUID) or not path.startswith("/"):
            raise ValueError("Seller-scoped integration reads require UUID and absolute path")
        started = perf_counter()
        attempts = self._config.max_retries + 1
        for attempt in range(attempts):
            try:
                response = await self._http_client.get(
                    self._config.base_url + path,
                    headers={
                        "Accept": "application/json",
                        "X-Seller-ID": str(seller_id),
                        "X-Service-Identity": self._config.service_identity,
                    },
                    timeout=self._config.timeout_seconds,
                    follow_redirects=False,
                )
            except httpx2.TimeoutException:
                if attempt + 1 == attempts:
                    self._record("timeout", started)
                    raise ApplicationError(ErrorCode.UPSTREAM_TIMEOUT) from None
                continue
            except httpx2.RequestError:
                if attempt + 1 == attempts:
                    self._record("unavailable", started)
                    raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
                continue

            if response.status_code >= 500:
                if attempt + 1 == attempts:
                    self._record("unavailable", started)
                    raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
                continue
            if response.status_code == 404:
                self._record("not_found", started)
                raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
            if response.status_code in {401, 403}:
                self._record("forbidden", started)
                raise ApplicationError(ErrorCode.FORBIDDEN)
            if response.status_code == 429:
                self._record("rate_limited", started)
                raise ApplicationError(ErrorCode.RATE_LIMITED)
            if response.status_code < 200 or response.status_code >= 300:
                self._record("invalid_response", started)
                raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
            try:
                payload = response.json()
            except ValueError:
                self._record("invalid_response", started)
                raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE) from None
            if not isinstance(payload, dict):
                self._record("invalid_response", started)
                raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
            self._record("success", started)
            return MappingProxyType(payload)
        raise AssertionError("Bounded retry loop must return or raise")
~~~

**Chno katakhod w katrje3.** Verified seller UUID and absolute path string → read-only top-level mapping, retries limited by config.
**Tbe3 l-blocs b tartib.** Per-attempt GET scoped headers and no redirect. Timeout/network/5xx bounded retry. 404/forbidden/429 explicit. Dict JSON shape checked; mapping proxy applied.
**F runtime w memory.** HTTP client pools I/O, payload body parsed synchronously to object. MappingProxyType read-only top-level, nested values can be mutable. Route paths constructed by typed clients not arbitrary seller origin.
**Trace b data synthétique.** Synthetic retry count 1: first transport timeout then JSON object 200 -> success. 302 fails invalid response without following Location. 200 JSON array rejected.
**L-failure li khassek t9der tfesser.** Timeout per attempt can add to total wall time. Do not include service identity in logs or use same retry policy for mutation. Schema adapter validates nested facts.
**Fin tverify.** [test_catalog_contract.py](tests/contract/internal/test_catalog_contract.py).
**Jarrab bo7dek.** Build fake vector of response outcomes; assert exact attempt count for timeout pair and forbidden.

### Convert untrusted catalog JSON

**Source directe.** [src/marketing_ai/infrastructure/integrations/catalog/schemas.py:50–73](src/marketing_ai/infrastructure/integrations/catalog/schemas.py#L50).

~~~python
    def from_payload(cls, payload: Mapping[str, object]) -> "CatalogProduct":
        price_centimes = payload.get("price_centimes")
        if (
            isinstance(price_centimes, bool)
            or not isinstance(price_centimes, int)
            or price_centimes < 0
        ):
            raise _invalid()
        raw_margin = payload.get("gross_margin_pct")
        if raw_margin is None or isinstance(raw_margin, float):
            raise _invalid()
        try:
            margin = Decimal(str(raw_margin))
        except InvalidOperation, ValueError:
            raise _invalid() from None
        if not margin.is_finite() or margin < Decimal("0") or margin > Decimal("100"):
            raise _invalid()
        return cls(
            product_id=_uuid(payload, "product_id"),
            seller_id=_uuid(payload, "seller_id"),
            name=_text(payload, "name"),
            price_centimes=price_centimes,
            gross_margin_pct=margin,
        )
~~~

**Chno katakhod w katrje3.** Mapping payload → normalized catalog object or canonical invalid response.
**Tbe3 l-blocs b tartib.** Validate external identity/field shape, parse money or margin with exact representations, reject unexpected invalid values before policy.
**F runtime w memory.** Deserialized dict fields are arbitrary runtime types. Scope validation outside parser and schema validation complement each other.
**Trace b data synthétique.** Synthetic product with price int and valid margin parsable; type bool in int field must be checked per actual code, not assume isinstance int enough.
**L-failure li khassek t9der tfesser.** Avoid using product description as authorization, don't round user budgets. Alternative Pydantic schema reused if matching contract and strict conversions explicit.
**Fin tverify.** [test_catalog_contract.py](tests/contract/internal/test_catalog_contract.py).
**Jarrab bo7dek.** Write strict small parser for nullable exact price and ensure invalid shapes cannot flow into policy.

### Media object validation and boundary

**Source directe.** [src/marketing_ai/infrastructure/integrations/content_hub/schemas.py:34–69](src/marketing_ai/infrastructure/integrations/content_hub/schemas.py#L34).

~~~python
    def from_payload(
        cls, payload: Mapping[str, object], *, approved_storage_hosts: frozenset[str]
    ) -> "CreativeMetadata":
        creative_id = payload.get("creative_id")
        seller_id = payload.get("seller_id")
        name = payload.get("name")
        media_url = payload.get("media_url")
        media_type = payload.get("media_type")
        status = payload.get("status")
        if (
            not isinstance(creative_id, str)
            or not isinstance(seller_id, str)
            or not isinstance(name, str)
            or not name.strip()
            or not isinstance(media_url, str)
            or not isinstance(media_type, str)
            or not media_type.strip()
            or not isinstance(status, str)
            or not status.strip()
        ):
            raise _invalid()
        try:
            validate_media_url(media_url, approved_hosts=approved_storage_hosts)
        except ValueError:
            raise _invalid() from None
        try:
            return cls(
                creative_id=UUID(creative_id),
                seller_id=UUID(seller_id),
                name=name,
                media_url=media_url,
                media_type=media_type,
                status=status,
            )
        except ValueError:
            raise _invalid() from None
~~~

**Chno katakhod w katrje3.** Payload and approved storage hosts → normalized metadata; reject bad shape, type/status/URL per source.
**Tbe3 l-blocs b tartib.** Validate typed identifiers and metadata. HTTPS approved host URL constrained by security helper. Ownership validated independently in calling context.
**F runtime w memory.** Parser does not fetch bytes. Passing metadata not same as safe future HTTP upload; media URL remains untrusted beyond explicit validation.
**Trace b data synthétique.** Owned active creative valid host passes. If raw URL userinfo or unsupported host, error path and no context. Two attrs can show same label but ID match remains necessary.
**L-failure li khassek t9der tfesser.** Allowlist matching suffix or substring is error-prone. Never assume browser behavior/remote file contents from successful URL parse.
**Fin tverify.** [test_ssrf.py](tests/security/test_ssrf.py).
**Jarrab bo7dek.** Compare parsing a trusted hostname against unrelated synthetic example using existing test fixture values.

### Source revisions into normalized cohort objects

**Source directe.** [src/marketing_ai/infrastructure/integrations/orders/analytics.py:57–76](src/marketing_ai/infrastructure/integrations/orders/analytics.py#L57).

~~~python
def parse_commerce_batch(payload: Mapping[str, object]) -> CommerceBatch:
    try:
        value = CommerceBatchPayload.model_validate(payload)
        if (value.attribution_basis == "unavailable") != (value.attribution_rule_version is None):
            raise ValueError("Attribution basis and rule must agree")
        return CommerceBatch(
            value.seller_id,
            value.campaign_id,
            value.product_id,
            value.external_campaign_id,
            AnalyticsWindow(value.date_start, value.date_end),
            value.observed_at,
            value.currency,
            value.attribution_rule_version,
            value.attribution_window_days,
            value.source_version,
            tuple(CommerceDay(**day.model_dump()) for day in value.days),
        )
    except ValidationError, ValueError, TypeError:
        raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE) from None
~~~

**Chno katakhod w katrje3.** Checked wire mapping → CommerceBatch domain/application aggregate, invalid upstream on schema/cohort values.
**Tbe3 l-blocs b tartib.** Parse batch/date/version/count/money fields strictly. Convert each daily record to domain CommerceDay and preserve attribution and observed metadata.
**F runtime w memory.** Tuple of immutable-ish facts and references makes input order and duplicates explicit. Domain calculations operate on validated quantities, no customer details needed.
**Trace b data synthétique.** Batch has delivered=2 with one unknown revenue field. Preserve None rather than zero; later metric clearly unavailable. Revisions remain external facts.
**L-failure li khassek t9der tfesser.** Replacing missing with measured zero changes business truth. Payload counts may overlap according to documented lifecycle denominators.
**Fin tverify.** [test_orders_analytics_contract.py](tests/contract/internal/test_orders_analytics_contract.py).
**Jarrab bo7dek.** Write mapper of JSON day records to exact cents/None, test invalid dates and duplicate period IDs.

### Bound product stock read

**Source directe.** [src/marketing_ai/infrastructure/integrations/inventory/client.py:47–56](src/marketing_ai/infrastructure/integrations/inventory/client.py#L47).

~~~python
    async def get_summary(self, *, seller_id: UUID, product_id: UUID) -> InventorySummary:
        payload = await self._transport.get_json(
            seller_id=seller_id,
            path=f"/v1/sellers/{seller_id}/products/{product_id}/inventory-summary",
        )
        summary = InventorySummary.from_payload(payload)
        ensure_seller_scope(requested_seller_id=seller_id, resource_seller_id=summary.seller_id)
        if summary.product_id != product_id:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        return summary
~~~

**Chno katakhod w katrje3.** Seller w product ID kaydkhlo, InventorySummary taykhrj.
**Tbe3 l-blocs b tartib.** Format allowed path, common scoped GET then parse typed payload, verify returned product/seller binding.
**F runtime w memory.** HTTP client supplies async connection; JSON converts to mapping, schema validates unsigned stock units and grouped warehouse count as applicable.
**Trace b data synthétique.** Inventory summary matches seller but product wrong → invalid response. Foreign seller means no scoped value.
**L-failure li khassek t9der tfesser.** Nonnegative units != eligible minimum. Keep transport ownership and named policy separate.
**Fin tverify.** [test_inventory_contract.py](tests/contract/internal/test_inventory_contract.py).
**Jarrab bo7dek.** Construct fake inventory payload mismatch with correctly shaped IDs.

### Bound COD confidence inputs

**Source directe.** [src/marketing_ai/infrastructure/integrations/orders/client.py:52–63](src/marketing_ai/infrastructure/integrations/orders/client.py#L52).

~~~python
    async def get_outcome_summary(
        self, *, seller_id: UUID, product_id: UUID
    ) -> OrderOutcomeSummary:
        payload = await self._transport.get_json(
            seller_id=seller_id,
            path=f"/v1/sellers/{seller_id}/products/{product_id}/order-outcomes",
        )
        summary = OrderOutcomeSummary.from_payload(payload)
        ensure_seller_scope(requested_seller_id=seller_id, resource_seller_id=summary.seller_id)
        if summary.product_id != product_id:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        return summary
~~~

**Chno katakhod w katrje3.** Seller/product context → typed OrderOutcomeSummary.
**Tbe3 l-blocs b tartib.** Build scoped aggregate read, map transport JSON to rates/sample shape, enforce scope between requested product and returned evidence.
**F runtime w memory.** Service returns aggregates, model doesn't need any customer data. Decimal rates interpreted at boundary.
**Trace b data synthétique.** Small sample returned with valid pct, later policy refuses confident use under configured sample limit.
**L-failure li khassek t9der tfesser.** Do not recalculate return rate with wrong denominator or use arbitrary float inputs.
**Fin tverify.** [test_orders_contract.py](tests/contract/internal/test_orders_contract.py).
**Jarrab bo7dek.** Test exact JSON values and sample count 0 vs absent distinction using fake payload.

### Restrict parsed URL metadata

**Source directe.** [src/marketing_ai/security/ssrf.py:28–64](src/marketing_ai/security/ssrf.py#L28).

~~~python
def validate_media_url(value: str, *, approved_hosts: frozenset[str]) -> str:
    """Accept canonical approved HTTPS DNS hosts on the standard TLS port only."""
    try:
        if not isinstance(value, str) or any(ord(char) <= 32 or ord(char) >= 127 for char in value):
            raise ValueError
        if "\\" in value:
            raise ValueError
        parsed = urlsplit(value)
        host = parsed.hostname or ""
        validate_media_host(host)
        # Forbid literals, ambiguous numeric forms, encoded authorities, suffix
        # matches and trailing dots. Approval is an exact normalized DNS name.
        if (
            parsed.scheme != "https"
            or not host
            or host not in approved_hosts
            or parsed.username is not None
            or parsed.password is not None
            or parsed.fragment
            or parsed.port not in {None, 443}
            or "%" in parsed.netloc
            or host.endswith(".")
            or host == "localhost"
            or host.endswith(".localhost")
            or "." not in host
            or all(char in "0123456789." for char in host)
        ):
            raise ValueError
        try:
            ip_address(host)
        except ValueError:
            pass
        else:
            raise ValueError
        return value
    except ValueError, TypeError:
        raise ValueError("Media URL is not an approved HTTPS reference") from None
~~~

**Chno katakhod w katrje3.** URL string and approved host set → accepted URL or canonical value error.
**Tbe3 l-blocs b tartib.** Parse normalized parts and validate scheme/host, reject unwanted components and unsafe forms per source. Compare exact authorized host.
**F runtime w memory.** URL syntax validation allocates normalized values and does not send a network request. A future fetcher needs network-level enforcement too.
**Trace b data synthétique.** HTTPS known media host fixture can pass, different host doesn't simply pass due sharing label. Check userinfo and fragment distinctions from code.
**L-failure li khassek t9der tfesser.** No substring host checks. No raw URL errors with sensitive content. Do not call this a complete DNS-rebinding defense for future server-side fetch.
**Fin tverify.** [test_ssrf.py](tests/security/test_ssrf.py).
**Jarrab bo7dek.** Write 5 synthetic URLs from existing fixture categories and map accepted/error without opening URLs.

<a id="walk-06"></a>

## Walk 06. OAuth state, trusted completion w vault

Local OAuth state possession separate from trusted access token handoff, encrypted storage and account linking. A committed local revoke and a secret-manager revoke have two failure boundaries.

F start dir table sghira fiha pending connection C, seller A, session S, expiry E, digest D. F complete code kay9aren kol binding qbel store f vault. Ila verifier yes w session ghaleta, hna baqi ma khasch nkoun drna secret store. Ila store sjeel reference V w DB fail, chof wach compensation katsed had l-path. Disconnect f route kaycommit revoke locale qbel appel vault, donc SQL state w protected secret cleanup ma kayt9edawch f transaction wa7da.

### Validate state scoped and time-bounded

**Source directe.** [src/marketing_ai/infrastructure/crypto/token_vault.py:114–138](src/marketing_ai/infrastructure/crypto/token_vault.py#L114).

~~~python
    def verify(self, state: str, *, now: datetime) -> OAuthState:
        try:
            encoded, signature = state.split(".")
            expected = hmac.digest(self._secret, encoded.encode(), hashlib.sha256)
            padding = "=" * (-len(signature) % 4)
            supplied = base64.urlsafe_b64decode(signature + padding)
            if base64.urlsafe_b64encode(supplied).rstrip(b"=").decode() != signature:
                raise ValueError("Invalid OAuth state")
            padding = "=" * (-len(encoded) % 4)
            payload = json.loads(base64.urlsafe_b64decode(encoded + padding))
            parsed = OAuthState(
                seller_id=UUID(payload["seller_id"]),
                session_id=UUID(payload["session_id"]),
                connection_id=UUID(payload["connection_id"]),
                expires_at=datetime.fromtimestamp(payload["exp"], UTC),
            )
        except ValueError, KeyError, TypeError, json.JSONDecodeError:
            raise ValueError("Invalid OAuth state") from None
        if (
            now.tzinfo is None
            or not hmac.compare_digest(supplied, expected)
            or now >= parsed.expires_at
        ):
            raise ValueError("Invalid OAuth state")
        return parsed
~~~

**Chno katakhod w katrje3.** String state and now → typed OAuthState or invalid-state exception.
**Tbe3 l-blocs b tartib.** Validate token parts, signature and normalized base64 representation, parse payload fields and time constraints. State proof bound values returned to use case.
**F runtime w memory.** HMAC uses backend protection, no encryption. Replay lifetime controlled by persisted pending row with digest/expiry, not signature alone.
**Trace b data synthétique.** Same state in trusted fixture at issue time verifies. Later instant expiry boundary fails. One altered encoding fails even if alternate padding decodes to similar bytes.
**L-failure li khassek t9der tfesser.** Old flaky test mutated trailing base64 char; canonicalization matters. Do not show raw signed state in logs. State is separate from access token.
**Fin tverify.** [test_token_vault.py](tests/unit/meta/test_token_vault.py).
**Jarrab bo7dek.** Use existing synthetic fixture test without printing signed state; compare expiry times conceptually.

### Pending connection before callback

**Source directe.** [src/marketing_ai/application/meta/connect.py:42–64](src/marketing_ai/application/meta/connect.py#L42).

~~~python
    async def start(
        self, *, seller_id: UUID, session_id: UUID, scopes: tuple[str, ...], now: datetime
    ) -> StartedConnection:
        connection_id = uuid4()
        state = self._state_signer.issue(
            seller_id=seller_id, session_id=session_id, connection_id=connection_id, now=now
        )
        model = MetaConnectionModel(
            connection_id=connection_id,
            seller_id=seller_id,
            status="PENDING",
            scopes=list(scopes),
            external_user_id=None,
            credential_reference=None,
            oauth_state_digest=digest(state),
            oauth_state_expires_at=self._state_signer.verify(state, now=now).expires_at,
            expires_at=None,
            revoked_at=None,
            created_at=now,
            updated_at=now,
        )
        await self._repository.add_pending(model)
        return StartedConnection(connection_id, state)
~~~

**Chno katakhod w katrje3.** Seller/session, scopes/time → StartedConnection with ID/state.
**Tbe3 l-blocs b tartib.** Issue state scoped to generated connection ID and timestamp. Digest and verified expiry saved as pending; token vault unrelated to start signature.
**F runtime w memory.** Objects live in request memory and SQL transaction until commit. Returning state lets trusted caller continue, it isn't a provider access credential.
**Trace b data synthétique.** New pending row has no credential reference. Scope mismatch later invalid; if vault not composed dependency may reject before use case. No complete authorization URL flow established publicly.
**L-failure li khassek t9der tfesser.** No callback route means OAuth onboarding is partial. Can't equate simple pending row with successful Meta link.
**Fin tverify.** [P07-meta-connection-lifecycle.md](docs/learning/P07-meta-connection-lifecycle.md).
**Jarrab bo7dek.** Model pending row without credential and diagram expiry and completion against trusted fixture.

### Protected handoff, vault, SQL race

**Source directe.** [src/marketing_ai/application/meta/connect.py:66–114](src/marketing_ai/application/meta/connect.py#L66).

~~~python
    async def complete(
        self,
        *,
        seller_id: UUID,
        state: str,
        access_token: str,
        external_user_id: str,
        expires_at: datetime,
        account_id: str,
        account_currency: str,
        now: datetime,
    ) -> UUID:
        try:
            parsed = self._state_signer.verify(state, now=now)
        except ValueError:
            raise ApplicationError(ErrorCode.STATE_CONFLICT) from None
        if parsed.seller_id != seller_id:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        model = await self._repository.get(
            seller_id=seller_id, connection_id=parsed.connection_id, lock_for_update=True
        )
        if (
            model is None
            or model.status != "PENDING"
            or model.oauth_state_digest != digest(state)
            or model.oauth_state_expires_at is None
            or now >= model.oauth_state_expires_at
        ):
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        if account_currency != self._platform_currency:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        reference = self._vault.store(access_token)
        try:
            await self._repository.connect(
                model=model,
                credential_reference=reference,
                external_user_id=external_user_id,
                expires_at=expires_at,
                account_id=account_id,
                currency=account_currency,
                now=now,
            )
        except Exception:
            try:
                self._vault.revoke(reference)
            except Exception:
                pass
            raise
        return model.connection_id
~~~

**Chno katakhod w katrje3.** Seller/session, state/access token and time → connection result via trusted code path.
**Tbe3 l-blocs b tartib.** Verify state and scope, fetch pending owned row, compare digest/expiry, store protected reference in vault, update pending row; attempt revoke when local transition fails.
**F runtime w memory.** Vault store and PostgreSQL transaction are two different effect domains. Exception cleanup can revoke reference, commit failure possibility beyond local branch still requires operational proof.
**Trace b data synthétique.** Valid state for row C under A/S, wrong S rejected before vault. Valid handoff stores V then changes row; concurrent completion losing transition should not grant a second access.
**L-failure li khassek t9der tfesser.** Never build callback around untrusted token selection. Handoff integration contract absent; KMS/vault real deployment still unverified.
**Fin tverify.** [P07-meta-connection-lifecycle.md](docs/learning/P07-meta-connection-lifecycle.md).
**Jarrab bo7dek.** Build fake vault storing opaque IDs only then inject DB transition failure and check compensation count.

### Envelope encryption boundary

**Source directe.** [src/marketing_ai/infrastructure/crypto/token_vault.py:46–49](src/marketing_ai/infrastructure/crypto/token_vault.py#L46).

~~~python
    def store(self, plaintext: str) -> str:
        if not isinstance(plaintext, str) or not plaintext:
            raise ValueError("Token vault accepts non-empty credential text")
        return self.secret_manager.put(self.encryptor.encrypt(plaintext.encode("utf-8")))
~~~

**Chno katakhod w katrje3.** Secret token provided internally → opaque reference stored by SecretManager implementation.
**Tbe3 l-blocs b tartib.** Encryption port invoked, encrypted payload sent to manager.put and reference returned. Crypto implementation delegated behind typed ports.
**F runtime w memory.** Secret briefly exists in backend process memory, encrypted material in manager; SQL uses reference. Redacted repr is not memory encryption.
**Trace b data synthétique.** Fake encrypt returns opaque encrypted container E, manager returns handle V. Application only persists V. Backend provider resolver handles its own trusted access.
**L-failure li khassek t9der tfesser.** Do not implement ad hoc encryption or echo token. KMS/envelope design ports don't prove hosted implementation. Trust model includes process/operator exposure.
**Fin tverify.** [test_token_vault.py](tests/unit/meta/test_token_vault.py).
**Jarrab bo7dek.** Implement fake envelope boundary with placeholders, assert persistence sees only reference and no plaintext.

### Local revoke before external cleanup

**Source directe.** [src/marketing_ai/application/meta/disconnect.py:20–30](src/marketing_ai/application/meta/disconnect.py#L20).

~~~python
    async def revoke_local(
        self, *, seller_id: UUID, connection_id: UUID, now: datetime
    ) -> str | None:
        model = await self._repository.get(
            seller_id=seller_id, connection_id=connection_id, lock_for_update=True
        )
        if model is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        reference = model.credential_reference
        await self._repository.revoke(model=model, now=now)
        return reference
~~~

**Chno katakhod w katrje3.** Verified tenant/connection/time → opaque old reference when stored.
**Tbe3 l-blocs b tartib.** Load source and scope, transition durable local state, return prior handle for subsequent revocation. Route orchestrates commit then external cleanup.
**F runtime w memory.** Local transaction separate from vault external action. Losing response after commit does not undo local disconnect.
**Trace b data synthétique.** Commit local disabled status then vault fails. SQL remains revoked and needs controlled external cleanup evidence from actual result.
**L-failure li khassek t9der tfesser.** Do not restore active status because vault cleanup errored. Test ordering with shadow fake post-commit vault.
**Fin tverify.** [P07-meta-connection-lifecycle.md](docs/learning/P07-meta-connection-lifecycle.md).
**Jarrab bo7dek.** Record simulated SQL/secret-manager event order and mark what can survive failure.

<a id="walk-07"></a>

## Walk 07. Typed Meta gateway w HTTP bridge

At port boundary inspect stable signatures and semantic result. Under adapter inspect raw HTTP tool/arguments, scoped credential and bounded timeouts. Reads and writes use different retry policy.

Mn function gateway, kteb request path, fixed tool name, arguments li tmappaw w keys li kaytverifyw f response. 7yed any raw header value mn notebook. F repo body fih `tool` w `arguments`. Ila fake server jawb 200 b array w schema katsenna object, transport error howa contract invalid; tests l-output boundary kayfessro kter mn simple status. Retry dyal read timeout t9der t3awed request, delay dyal write timeout ma kat3tikch preuve absence.

### Wire adapter and safe read retry

**Source directe.** [src/marketing_ai/infrastructure/integrations/meta/mcp_client.py:118–195](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L118).

~~~python
    async def _read(
        self,
        *,
        operation: str,
        tool: str,
        credential_reference: str,
        arguments: Mapping[str, str],
    ) -> Mapping[str, object]:
        if not credential_reference:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        started = perf_counter()
        try:
            token = self._credential_resolver.resolve(credential_reference)
        except Exception:
            self._record(operation, "forbidden", started)
            raise ApplicationError(ErrorCode.FORBIDDEN) from None
        if not token:
            self._record(operation, "forbidden", started)
            raise ApplicationError(ErrorCode.FORBIDDEN)
        for attempt in range(self._config.max_retries + 1):
            try:
                response = await self._http_client.post(
                    self._config.base_url + "/tools/call",
                    json={"tool": tool, "arguments": dict(arguments)},
                    headers={
                        "Accept": "application/json",
                        "Authorization": f"Bearer {token}",
                        **outbound_headers(),
                    },
                    timeout=self._config.timeout_seconds,
                    follow_redirects=False,
                )
            except httpx2.TimeoutException:
                if attempt == self._config.max_retries:
                    self._record(operation, "timeout", started)
                    raise ApplicationError(ErrorCode.UPSTREAM_TIMEOUT) from None
                continue
            except httpx2.RequestError:
                if attempt == self._config.max_retries:
                    self._record(operation, "unavailable", started)
                    raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
                continue
            if response.status_code in {401, 403}:
                self._record(operation, "forbidden", started)
                raise ApplicationError(ErrorCode.FORBIDDEN)
            if response.status_code == 404:
                self._record(operation, "not_found", started)
                raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
            if response.status_code == 429:
                retry_after = self._retry_after_seconds(response.headers.get("Retry-After"))
                if (
                    retry_after is not None
                    and retry_after <= self._config.timeout_seconds
                    and attempt < self._config.max_retries
                ):
                    await asyncio.sleep(retry_after)
                    continue
                self._record(operation, "rate_limited", started)
                raise ApplicationError(ErrorCode.RATE_LIMITED)
            if response.status_code >= 500:
                if attempt == self._config.max_retries:
                    self._record(operation, "unavailable", started)
                    raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)
                continue
            if not 200 <= response.status_code < 300:
                self._record(operation, "invalid_response", started)
                raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
            try:
                payload = response.json()
            except ValueError:
                self._record(operation, "invalid_response", started)
                raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE) from None
            if not isinstance(payload, dict):
                self._record(operation, "invalid_response", started)
                raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
            self._record(operation, "success", started)
            return payload
        raise AssertionError("bounded Meta read must return or raise")
~~~

**Chno katakhod w katrje3.** Fixed operation/tool/arguments plus credential handle → untrusted response mapping or typed failure.
**Tbe3 l-blocs b tartib.** Resolve handle internally, POST origin + /tools/call with tool+arguments. No redirect. Map timeout/request errors/429/invalid payload with bounded behavior. Classification and timing labels use fixed operation names.
**F runtime w memory.** HTTP POST method can carry semantic read operation. Retry safety determined by typed tool purpose, not request method alone. Header credential only at adapter boundary.
**Trace b data synthétique.** Fake account list 429 supports bounded retry-after parse if valid; malformed response raises invalid even with 200. No JSON-RPC initialize inferred.
**L-failure li khassek t9der tfesser.** Do not allow arbitrary tool from seller text. Full standard MCP client has negotiation/tool discovery contract; repo bridge private ABI.
**Fin tverify.** [P08-meta-read-gateway.md](docs/learning/P08-meta-read-gateway.md).
**Jarrab bo7dek.** Use captured fake transport asserting URL/path/body and that resolver input is only opaque handle.

### Attempted external write under barrier

**Source directe.** [src/marketing_ai/infrastructure/integrations/meta/mutations.py:50–121](src/marketing_ai/infrastructure/integrations/meta/mutations.py#L50).

~~~python
    async def create_paused_campaign(
        self, *, credential_reference: str, request: MetaPausedCampaignRequest
    ) -> Mapping[str, object]:
        operation = "create_paused_campaign"
        started = perf_counter()
        await require_writes(self._writes)
        if not credential_reference:
            self._record(operation, "not_found", started)
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        try:
            token = self._credential_resolver.resolve(credential_reference)
        except Exception:
            self._record(operation, "forbidden", started)
            raise ApplicationError(ErrorCode.FORBIDDEN) from None
        if not token:
            self._record(operation, "forbidden", started)
            raise ApplicationError(ErrorCode.FORBIDDEN)
        arguments = {
            "account_id": request.external_account_id,
            "objective": request.objective,
            "daily_budget_centimes": request.daily_budget_centimes,
            "creative_reference": request.creative_reference,
            "headline": request.headline,
            "primary_text": request.primary_text,
            "call_to_action": request.call_to_action,
            "locations": list(request.locations),
            "idempotency_key": request.idempotency_key,
            "initial_status": "PAUSED",
        }
        try:
            response = await self._http_client.post(
                self._config.base_url + "/tools/call",
                json={"tool": self._CREATE_PAUSED_CAMPAIGN, "arguments": arguments},
                headers={
                    "Accept": "application/json",
                    "Authorization": f"Bearer {token}",
                    **outbound_headers(),
                },
                timeout=self._config.timeout_seconds,
                follow_redirects=False,
            )
        except httpx2.TimeoutException:
            self._record(operation, "timeout", started)
            raise ApplicationError(ErrorCode.UPSTREAM_TIMEOUT) from None
        except httpx2.RequestError:
            self._record(operation, "unavailable", started)
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
        if response.status_code in {401, 403}:
            self._record(operation, "forbidden", started)
            raise ApplicationError(ErrorCode.FORBIDDEN)
        if response.status_code == 404:
            self._record(operation, "not_found", started)
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if response.status_code == 429:
            self._record(operation, "rate_limited", started)
            raise ApplicationError(ErrorCode.RATE_LIMITED)
        if response.status_code >= 500:
            self._record(operation, "unavailable", started)
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)
        if not 200 <= response.status_code < 300:
            self._record(operation, "rejected", started)
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        try:
            payload = response.json()
        except ValueError:
            self._record(operation, "invalid_response", started)
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE) from None
        if not isinstance(payload, dict):
            self._record(operation, "invalid_response", started)
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        self._record(operation, "success", started)
        return payload
~~~

**Chno katakhod w katrje3.** Typed request with expected paused objects/scope and credential reference → provider mapping.
**Tbe3 l-blocs b tartib.** Configured mutation client checks write controls and constructs allowed payload. Single attempted write request; typed failure mapping preserves ambiguity and result validation delegated.
**F runtime w memory.** No atomic transaction between SQL and provider server. http timeout can cancel read wait without cancelling Meta mutation. Credentials never in JSON prompt.
**Trace b data synthétique.** If adapter sees missing permission/disabled barrier before dispatch, no HTTP work. If 200 partial response, gateway validator classifies partial/invalid, caller keeps durable execution for reconcile.
**L-failure li khassek t9der tfesser.** Reason about pre-send classification versus timeout after send. Do not reuse read retry loop on write. Two-phase DB cannot coordinate provider with no transaction participant.
**Fin tverify.** [test_publish_preconditions.py](tests/unit/campaigns/test_publish_preconditions.py).
**Jarrab bo7dek.** Use fake sender to count calls for known disabled vs lost response, compare API effect and stored intent.

### Typed output vs raw transport mapping

**Source directe.** [src/marketing_ai/infrastructure/integrations/meta/gateway.py:219–246](src/marketing_ai/infrastructure/integrations/meta/gateway.py#L219).

~~~python
    async def create_paused_campaign(
        self,
        *,
        seller_id: UUID,
        credential_reference: str,
        request: MetaPausedCampaignRequest,
    ) -> MetaPausedCampaign:
        del seller_id
        if self._mutation_client is None:
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)
        try:
            payload = PausedCampaignResponse.model_validate(
                await self._mutation_client.create_paused_campaign(
                    credential_reference=credential_reference, request=request
                )
            ).publication
        except ValidationError:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE) from None
        if payload.account_id != request.external_account_id:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        return MetaPausedCampaign(
            external_account_id=payload.account_id,
            external_campaign_id=payload.campaign_id,
            external_ad_set_id=payload.ad_set_id,
            external_creative_id=payload.creative_id,
            external_ad_id=payload.ad_id,
            status=payload.status,
        )
~~~

**Chno katakhod w katrje3.** Seller ID, credential reference and PausedCampaignRequest → domain normalized external result.
**Tbe3 l-blocs b tartib.** Delegate authorized mutation port if composed, parse provider mapping into validated schema, construct result without trusting claim of full paused when IDs incomplete.
**F runtime w memory.** HTTP raw dict loses type after parsing. Gateway projects known identifiers/status into domain object; local workflow persists known progress separately.
**Trace b data synthétique.** Fake body includes campaign ID, ad set only, no final ad. Business cannot see fully published; result is incomplete or typed invalid according to parsed shape. Caller classifies accordingly.
**L-failure li khassek t9der tfesser.** Assuming any HTTP 200 is success skips evidence check. Direct vendor SDK could implement same port, preserving validation/protocol semantics.
**Fin tverify.** [P12-idempotent-campaign-publication.md](docs/learning/P12-idempotent-campaign-publication.md).
**Jarrab bo7dek.** Design fixture table with complete, partial and mismatched statuses; assert never report complete on missing keys.

<a id="walk-08"></a>

## Walk 08. LangGraph, model calls w safe validation

Runtime graph step budget and model budget separate. Shape parsing, semantic comparison, and exact business approval form distinct gates. A graph marker does not pause durable execution.

F paper 3ti state initial no context/no response/no targeted output. Load context adds authoritative facts, strategy sends prompt, validate either makes typed material or reports branch. F table kteb `attempt` different from `step`; pair strategy/validate introduces two graph steps, not two paid calls. Ila policy rejected 9bel strategy, model calls khas zero. Ila JSON invalid mor successful provider response, no accepted draft, walakin input and output tokens mumkin tkoun bllaw. LangGraph f repo orchestration, service owns persistence, no native SQL checkpoint.

### Compile closures and edges

**Source directe.** [src/marketing_ai/ai/graphs/campaign_creation.py:39–113](src/marketing_ai/ai/graphs/campaign_creation.py#L39).

~~~python
    def __init__(
        self,
        *,
        loader: AuthorizedContextLoader,
        provider: StructuredLlmProvider,
        limits: GraphLimits,
        eligibility_policy: AdvertisingPolicyConfig,
    ) -> None:
        self._limits = limits
        request = LlmRequest(
            SYSTEM_PROMPT,
            "",
            limits.max_input_tokens,
            limits.max_output_tokens,
            limits.request_timeout_seconds,
            READ_ONLY_TOOL_REGISTRY,
        )
        graph = StateGraph(CampaignCreationState)

        async def run_load_context(state: CampaignCreationState) -> dict[str, object]:
            return await load_context(cast(dict[str, object], state), loader, eligibility_policy)

        graph.add_node("load_context", run_load_context)

        async def run_strategy(state: CampaignCreationState) -> dict[str, object]:
            try:
                return await strategy(
                    cast(dict[str, object], state), provider=provider, request=request
                )
            except LlmProviderError as error:
                code = {
                    LlmFailure.UNAVAILABLE: ErrorCode.DEPENDENCY_UNAVAILABLE,
                    LlmFailure.TIMEOUT: ErrorCode.UPSTREAM_TIMEOUT,
                    LlmFailure.RATE_LIMITED: ErrorCode.RATE_LIMITED,
                    LlmFailure.INVALID_RESPONSE: ErrorCode.UPSTREAM_INVALID_RESPONSE,
                }[error.failure]
                return {"error_code": code.value}

        graph.add_node("strategy", run_strategy)
        graph.add_node("approval", lambda state: approval_boundary(cast(dict[str, object], state)))

        def run_validation(state: CampaignCreationState) -> dict[str, object]:
            result = validate_proposal(
                cast(dict[str, object], state), prompt_version=PROMPT_VERSION
            )
            if result.get("error_code") == ErrorCode.INVALID_AI_OUTPUT.value:
                safe_record(lambda: AI_INVALID.labels("proposal").inc())
            return result

        graph.add_node("validate", run_validation)
        graph.add_edge(START, "load_context")

        def after_load_context(state: CampaignCreationState) -> str:
            return END if state.get("error_code") is not None else "strategy"

        def after_strategy(state: CampaignCreationState) -> str:
            return END if state.get("error_code") is not None else "validate"

        def after_validation(state: CampaignCreationState) -> str:
            if (
                state.get("error_code") == ErrorCode.INVALID_AI_OUTPUT.value
                and state.get("attempt", 0) <= limits.max_structured_output_retries
            ):
                return "strategy"
            return END if state.get("error_code") is not None else "approval"

        graph.add_conditional_edges(
            "load_context", after_load_context, {"strategy": "strategy", END: END}
        )
        graph.add_conditional_edges("strategy", after_strategy, {"validate": "validate", END: END})
        graph.add_conditional_edges(
            "validate", after_validation, {"strategy": "strategy", "approval": "approval", END: END}
        )
        graph.add_edge("approval", END)
        self._graph = graph.compile()
~~~

**Chno katakhod w katrje3.** Loader, provider and limits → compiled graph instance.
**Tbe3 l-blocs b tartib.** Register load_context, strategy, validate and approval. Conditional routing encodes failure and repair. Compile without checkpointer.
**F runtime w memory.** Compilation builds runnable, no provider call. Closures retain collaborators; per-run state independently initialized.
**Trace b data synthétique.** Policy denied routes END before strategy, valid material routes marker then END.
**L-failure li khassek t9der tfesser.** No native interrupt/resume. Plain finite loop useful when simpler and auditable.
**Fin tverify.** [test_campaign_proposal_eval.py](tests/ai_evals/test_campaign_proposal_eval.py).
**Jarrab bo7dek.** Implement explicit next-node dictionary with termination bound.

### Invoke with explicit state and limits

**Source directe.** [src/marketing_ai/ai/graphs/campaign_creation.py:116–125](src/marketing_ai/ai/graphs/campaign_creation.py#L116).

~~~python
    async def run(self, command: object) -> CampaignCreationState:
        try:
            return cast(
                CampaignCreationState,
                await self._graph.ainvoke(
                    {"command": command, "attempt": 0}, {"recursion_limit": self._limits.max_steps}
                ),
            )
        except GraphRecursionError:
            raise ApplicationError(ErrorCode.INVALID_AI_OUTPUT) from None
~~~

**Chno katakhod w katrje3.** Graph command → state result with output or typed error.
**Tbe3 l-blocs b tartib.** Build initial fields, async invoke and translate recursion/provider failures.
**F runtime w memory.** TypedDict does not validate runtime. Local graph run disappears if process dies.
**Trace b data synthétique.** Budget 5,000, locations MA, candidate key absent initially; populated by validation, then marker.
**L-failure li khassek t9der tfesser.** Graph steps, provider attempts and timeouts different budgets.
**Fin tverify.** [test_campaign_proposal_eval.py](tests/ai_evals/test_campaign_proposal_eval.py).
**Jarrab bo7dek.** Trace all keys in initials, invalid JSON, next repair and stopped state.

### Fact loading before billing

**Source directe.** [src/marketing_ai/ai/nodes/load_context.py:43–72](src/marketing_ai/ai/nodes/load_context.py#L43).

~~~python
async def load_context(
    state: dict[str, object],
    loader: AuthorizedContextLoader,
    policy: AdvertisingPolicyConfig,
) -> dict[str, object]:
    """Return only eligible, seller-authorized context; never defer facts to the model."""
    command = state["command"]
    seller_id = getattr(command, "seller_id")
    product_id = getattr(command, "product_id")
    creative_id = getattr(command, "creative_id")
    context = await loader.load(
        seller_id=seller_id,
        product_id=product_id,
        creative_id=creative_id,
    )
    try:
        identifiers_match = (
            getattr(context, "seller_id") == seller_id
            and getattr(getattr(context, "product"), "product_id") == product_id
            and getattr(getattr(context, "creative"), "creative_id") == creative_id
        )
    except AttributeError:
        return {"error_code": ErrorCode.UPSTREAM_INVALID_RESPONSE.value}
    if not identifiers_match:
        return {"error_code": ErrorCode.RESOURCE_NOT_FOUND.value}
    result = _eligibility_result(context, policy)
    if result is not None:
        code, reason = result
        return {"error_code": code.value, "policy_reason": reason}
    return {"context": context}
~~~

**Chno katakhod w katrje3.** State, loader and policy → partial state update.
**Tbe3 l-blocs b tartib.** Load authorized context, construct policy input and fail closed on missing/denied facts.
**F runtime w memory.** I/O waits while graph task suspended. Facts can be large, only selected subset leaves backend.
**Trace b data synthétique.** Stock below named min → reason state, zero fake provider calls.
**L-failure li khassek t9der tfesser.** LLM has no permission to infer missing inventory.
**Fin tverify.** [test_campaign_proposal_eval.py](tests/ai_evals/test_campaign_proposal_eval.py).
**Jarrab bo7dek.** Inject fake inventory missing and prove edge bypasses model.

### Raw completion with usage

**Source directe.** [src/marketing_ai/ai/nodes/strategy.py:52–91](src/marketing_ai/ai/nodes/strategy.py#L52).

~~~python
async def strategy(
    state: dict[str, object], *, provider: StructuredLlmProvider, request: LlmRequest
) -> dict[str, object]:
    command = state["command"]
    constraints = {
        "objective": getattr(command, "objective").value,
        "daily_budget_centimes": getattr(command, "daily_budget_centimes"),
        "currency": "MAD",
        "locations": getattr(command, "locations"),
        "creative_id": str(getattr(command, "creative_id")),
    }
    user_prompt = "AUTHORITATIVE_CONSTRAINTS=" + json.dumps(constraints, sort_keys=True)
    user_prompt += "\nUNTRUSTED_CONTEXT_JSON_BEGIN\n" + json.dumps(
        {
            "context": _safe_context(state["context"]),
            "seller_instructions": getattr(command, "instructions"),
        },
        sort_keys=True,
    )
    user_prompt += "\nUNTRUSTED_CONTEXT_JSON_END"
    response = await provider.generate(
        LlmRequest(
            system_prompt=request.system_prompt,
            user_prompt=user_prompt,
            max_input_tokens=request.max_input_tokens,
            max_output_tokens=request.max_output_tokens,
            timeout_seconds=request.timeout_seconds,
            tool_registry=request.tool_registry,
        )
    )
    if not _valid_response(response, request):
        return {"error_code": ErrorCode.UPSTREAM_INVALID_RESPONSE.value}
    attempt = state.get("attempt", 0)
    return {
        "raw_output": response.content,
        "response": response,
        "attempt": (attempt if isinstance(attempt, int) else 0) + 1,
        "error_code": None,
        "policy_reason": None,
    }
~~~

**Chno katakhod w katrje3.** State/provider → raw_output/response/attempt or error.
**Tbe3 l-blocs b tartib.** Select safe prompt context and bounds, call model, check response metadata, clear old errors when appropriate.
**F runtime w memory.** Provider returns string, usage ints and model identity. JSON parse and equality are later. No write tool execution.
**Trace b data synthétique.** Wrong budget JSON is valid raw result at this stage until next node rejects.
**L-failure li khassek t9der tfesser.** Do not send PII/credential; trust code-owned selections and runtime validators.
**Fin tverify.** [test_campaign_proposal_eval.py](tests/ai_evals/test_campaign_proposal_eval.py).
**Jarrab bo7dek.** Capture outbound fake prompt, classify trusted facts and untrusted text.

### Shape and semantic material validation

**Source directe.** [src/marketing_ai/ai/nodes/validate_proposal.py:12–36](src/marketing_ai/ai/nodes/validate_proposal.py#L12).

~~~python
def validate_proposal(state: dict[str, object], *, prompt_version: str) -> dict[str, object]:
    try:
        strategy = CampaignStrategy.model_validate_json(str(state["raw_output"]))
    except KeyError, ValidationError, ValueError:
        return {"error_code": ErrorCode.INVALID_AI_OUTPUT.value}
    command = state["command"]
    expected = (
        strategy.objective == getattr(command, "objective")
        and strategy.daily_budget_centimes == getattr(command, "daily_budget_centimes")
        and tuple(strategy.targeting.locations) == getattr(command, "locations")
        and strategy.creative_id == getattr(command, "creative_id")
    )
    if not expected:
        return {"error_code": ErrorCode.INVALID_AI_OUTPUT.value}
    reason = screen_ad_copy(strategy)
    if reason is not None:
        return {"error_code": ErrorCode.AI_POLICY_REJECTED.value, "policy_reason": reason.value}
    response = state["response"]
    if not isinstance(response, LlmResponse):
        return {"error_code": ErrorCode.INVALID_AI_OUTPUT.value}
    proposal = CampaignProposal.model_validate(
        strategy.model_dump()
        | {"prompt_version": prompt_version, "model_version": response.model_version}
    )
    return {"proposal": proposal, "error_code": None, "policy_reason": None}
~~~

**Chno katakhod w katrje3.** State with candidate → typed CampaignProposal or reason.
**Tbe3 l-blocs b tartib.** Parse raw JSON, verify protected fields, screen copy and preserve provenance.
**F runtime w memory.** Parsed dict allocates values, schema and policy are separate gates. Approval is later SQL path.
**Trace b data synthétique.** Budget 9,999 instead of 5,000 passes int shape and fails equality.
**L-failure li khassek t9der tfesser.** Policy failure not automatically same retry rule as malformed JSON.
**Fin tverify.** [test_prompt_injection.py](tests/security/ai/test_prompt_injection.py).
**Jarrab bo7dek.** Send 3 fixtures malformed, wrong budget, valid and predict graph edges.

### Marker closes graph

**Source directe.** [src/marketing_ai/ai/nodes/approval.py:6–10](src/marketing_ai/ai/nodes/approval.py#L6).

~~~python
def approval_boundary(state: dict[str, object]) -> dict[str, object]:
    """The graph cannot execute or publish; persistence resumes only after an approval decision."""
    if "proposal" not in state:
        return state
    return {"approval_required": True}
~~~

**Chno katakhod w katrje3.** State → boundary update.
**Tbe3 l-blocs b tartib.** Mark output needs separate human step; no human decision created.
**F runtime w memory.** No waiting coroutine, SQL row or persisted graph state in this pure update.
**Trace b data synthétique.** Proposal remains unpublished DRAFT even after marker.
**L-failure li khassek t9der tfesser.** Do not call a marker a durable checkpoint.
**Fin tverify.** [P10-ai-campaign-proposals.md](docs/learning/P10-ai-campaign-proposals.md).
**Jarrab bo7dek.** Write fake pure marker and assert zero external calls.

### Provider timeout and result constraints

**Source directe.** [src/marketing_ai/infrastructure/llm/client.py:34–81](src/marketing_ai/infrastructure/llm/client.py#L34).

~~~python
    async def generate(self, request: LlmRequest) -> LlmResponse:
        if any(tool.access != "read" for tool in request.tool_registry):
            raise ValueError("LLM tool registry must be read-only")
        started, outcome = perf_counter(), "unavailable"
        try:
            try:
                async with asyncio.timeout(request.timeout_seconds):
                    (
                        content,
                        input_tokens,
                        output_tokens,
                        cost,
                        model,
                    ) = await self._transport.complete_json(
                        system_prompt=request.system_prompt,
                        user_prompt=request.user_prompt,
                        max_output_tokens=request.max_output_tokens,
                    )
            except TimeoutError:
                outcome = "timeout"
                raise LlmProviderError(LlmFailure.TIMEOUT) from None
            except LlmProviderError as error:
                outcome = error.failure.value
                raise
            except Exception:
                raise LlmProviderError(LlmFailure.UNAVAILABLE) from None
            if (
                not isinstance(content, str)
                or any(
                    isinstance(value, bool) or not isinstance(value, int) or value < 0
                    for value in (input_tokens, output_tokens, cost)
                )
                or not isinstance(model, str)
                or not model
                or input_tokens > request.max_input_tokens
                or output_tokens > request.max_output_tokens
            ):
                outcome = "invalid_response"
                raise LlmProviderError(LlmFailure.INVALID_RESPONSE)
            outcome = "success"
            record_usage(input_tokens, output_tokens, cost)
            return LlmResponse(content, input_tokens, output_tokens, cost, model)
        except asyncio.CancelledError:
            outcome = "cancelled"
            raise
        finally:
            REQUESTS.labels(outcome).inc()
            REQUEST_DURATION.labels(outcome).observe(perf_counter() - started)
~~~

**Chno katakhod w katrje3.** LlmRequest → LlmResponse or failure.
**Tbe3 l-blocs b tartib.** Reject tool declaration except read, wrap transport deadline, validate strict token/cost/model values, record metrics.
**F runtime w memory.** Cancellation abandons local await, remote may already bill. Counter is not SQL ledger.
**Trace b data synthétique.** Fake response valid usage + malformed content may pass client and fail graph.
**L-failure li khassek t9der tfesser.** Differentiate timeout, invalid response and cancellation. No financial tool in transport.
**Fin tverify.** [evaluation.md](docs/ai/evaluation.md).
**Jarrab bo7dek.** Fake sleeping transport and bool-as-token count and assert failures.

### Provider HTTP and exact tariff

**Source directe.** [src/marketing_ai/infrastructure/llm/openai_transport.py:35–106](src/marketing_ai/infrastructure/llm/openai_transport.py#L35).

~~~python
    async def complete_json(
        self, *, system_prompt: str, user_prompt: str, max_output_tokens: int
    ) -> tuple[str, int, int, int, str]:
        schema = self.schemas.get(system_prompt)
        if schema is None:
            raise LlmProviderError(LlmFailure.INVALID_RESPONSE)
        payload: dict[str, object] = {
            "model": self.settings.OPENAI_MODEL,
            "instructions": system_prompt + "\nRESPONSE_JSON_SCHEMA=" + json.dumps(schema),
            "input": [{"role": "user", "content": user_prompt}],
            "max_output_tokens": max_output_tokens,
            "store": False,
            "tools": [],
            "text": {"format": {"type": "json_object"}},
        }
        if self.settings.OPENAI_REASONING_EFFORT is not None:
            payload["reasoning"] = {"effort": self.settings.OPENAI_REASONING_EFFORT}
        assert self.settings.OPENAI_API_KEY is not None
        try:
            response = await self.http.post(
                "https://api.openai.com/v1/responses",
                headers={
                    "Authorization": "Bearer " + self.settings.OPENAI_API_KEY.get_secret_value()
                },
                json=payload,
                timeout=self.settings.LLM_REQUEST_TIMEOUT_SECONDS,
                follow_redirects=False,
            )
        except httpx2.TimeoutException:
            raise LlmProviderError(LlmFailure.TIMEOUT) from None
        except httpx2.RequestError:
            raise LlmProviderError(LlmFailure.UNAVAILABLE) from None
        if response.status_code == 429:
            raise LlmProviderError(LlmFailure.RATE_LIMITED)
        if response.status_code != 200:
            raise LlmProviderError(LlmFailure.UNAVAILABLE)
        try:
            body = response.json()
            usage = body["usage"]
            incoming, outgoing = usage["input_tokens"], usage["output_tokens"]
            model = body["model"]
            if (
                type(incoming) is not int
                or type(outgoing) is not int
                or incoming < 0
                or outgoing < 0
                or not isinstance(model, str)
                or not model
            ):
                raise ValueError
            chunks = [
                part["text"]
                for item in body["output"]
                if item.get("type") == "message"
                for part in item.get("content", [])
                if part.get("type") == "output_text"
            ]
            if any(not isinstance(chunk, str) for chunk in chunks):
                raise ValueError
            # Refusal/incomplete output is invalid graph input, never fabricated success.
            content = "".join(chunks) if body.get("status") == "completed" else ""
            assert self.settings.LLM_INPUT_COST_CENTIMES_PER_MILLION_TOKENS is not None
            assert self.settings.LLM_OUTPUT_COST_CENTIMES_PER_MILLION_TOKENS is not None
            cost_numerator = (
                incoming * self.settings.LLM_INPUT_COST_CENTIMES_PER_MILLION_TOKENS
                + outgoing * self.settings.LLM_OUTPUT_COST_CENTIMES_PER_MILLION_TOKENS
            )
            # Tariff is centimes per million tokens: round the final sum up to a centime.
            cost = (cost_numerator + 1_000_000 - 1) // 1_000_000
            return content, incoming, outgoing, cost, model
        except ValueError, TypeError, KeyError, AttributeError:
            raise LlmProviderError(LlmFailure.INVALID_RESPONSE) from None
~~~

**Chno katakhod w katrje3.** Prompts and cap → text, token counts, cents cost and model.
**Tbe3 l-blocs b tartib.** Kaybni POST /v1/responses b instructions, input role user, cap max_output_tokens, store=False, tools=[] w json_object mode. Kayparse output w usage/model, mn b3d kay7seb ceil b tariff centimes per million.
**F runtime w memory.** L-key katmchi f Authorization header d backend; ma katdkholch f prompt. L-schema katban f instructions, w mode json_object ma kayverifych protected equality. Usage li rje3 transport hiya wa7d observation, invoice dyal provider separate.
**Trace b data synthétique.** Hypothetical 100 tokens × 20,000 centimes per million = 2 centimes. No runtime tariff inferred.
**L-failure li khassek t9der tfesser.** Timeout may bill; JSON format alone doesn't prove correct copy or protected equality.
**Fin tverify.** [P17-campaign-diagnosis-recommendations.md](docs/learning/P17-campaign-diagnosis-recommendations.md).
**Jarrab bo7dek.** Write ceiling math for 1,000,001 numerator per million.

<a id="walk-09"></a>

## Walk 09. Draft, exact approval w current policy

Three identifiers matter: scoped draft, digest of original generation request, exact hash computed for approved payload. Version is server-side lifecycle, not arbitrary field supplied by browser.

Dir colonne `current_version` w wa7da `reviewed_version`. Example v3 original, request current v4 while reviewed still 3, approve current v5; publish path revalidates v6. Ila UI comparison katst3mel direct equality version 3==5 ghadi trfed review legit; ila ma katcheckich offsets w hash material, t9der ta9bel stale review. Fresh stock reused policy kawri lina had control must run even while same hash.

### Scoped manual insert and replay

**Source directe.** [src/marketing_ai/application/proposals/create_draft.py:127–171](src/marketing_ai/application/proposals/create_draft.py#L127).

~~~python
    async def execute(
        self, *, seller_id: UUID, command: CreateDraftCommand, now: datetime
    ) -> CreateDraftResult:
        if not isinstance(seller_id, UUID) or not _valid(command, self._limits, now):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)

        digest = _digest(command)
        if command.idempotency_key:
            existing = await self._repository.by_idempotency_key(
                seller_id=seller_id, key=command.idempotency_key
            )
            if existing is not None:
                if existing.payload_digest == digest:
                    return CreateDraftResult(draft=existing, created=False)
                raise ApplicationError(ErrorCode.STATE_CONFLICT)

        await self._references.validate(
            seller_id=seller_id,
            product_id=command.product_id,
            creative_id=command.creative_id,
            ad_account_id=command.ad_account_id,
        )
        result: CampaignProposalCreation = await self._repository.create(
            NewCampaignProposal(
                draft_id=uuid4(),
                seller_id=seller_id,
                product_id=command.product_id,
                creative_id=command.creative_id,
                ad_account_id=command.ad_account_id,
                goal=command.goal,
                budget_centimes=command.budget_centimes,
                instructions=command.instructions,
                status="DRAFT",
                version=1,
                payload_digest=digest,
                idempotency_key=command.idempotency_key,
                created_at=now,
                updated_at=now,
            )
        )
        if not result.created:
            if result.draft.payload_digest == digest:
                return CreateDraftResult(draft=result.draft, created=False)
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        return CreateDraftResult(draft=result.draft, created=True)
~~~

**Chno katakhod w katrje3.** Seller/typed command/time → draft + created flag.
**Tbe3 l-blocs b tartib.** Validate, hash request, optional key lookup, authorized refs, insert or digest-check conflict.
**F runtime w memory.** No model. ORM result durable only after route commit.
**Trace b data synthétique.** Same seller and key and payload replays, changed goal conflict, other seller not same namespace.
**L-failure li khassek t9der tfesser.** A base draft does not authorize publication. Digest of requested intent differs from approved generated material.
**Fin tverify.** [test_campaign_draft_repository.py](tests/integration/proposals/test_campaign_draft_repository.py).
**Jarrab bo7dek.** Toy dict repo fake checking when replay skips reference calls.

### D02/D03 budget race

**Source directe.** [src/marketing_ai/application/proposals/generate_ai_proposal.py:107–180](src/marketing_ai/application/proposals/generate_ai_proposal.py#L107).

~~~python
    async def execute(
        self, *, seller_id: UUID, command: GenerateAiProposalCommand, now: datetime
    ) -> CampaignProposalCreation:
        if not self._valid(seller_id=seller_id, command=command, now=now):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        digest = _digest(command)
        if command.idempotency_key is not None:
            existing = await self._repository.by_idempotency_key(
                seller_id=seller_id, key=command.idempotency_key
            )
            if existing is not None:
                if existing.payload_digest == digest:
                    return CampaignProposalCreation(draft=existing, created=False)
                raise ApplicationError(ErrorCode.STATE_CONFLICT)
        count, spent = await self._repository.ai_usage_for_day(seller_id=seller_id, now=now)
        if count >= self._limits.maximum_proposals_per_day:
            raise ApplicationError(ErrorCode.RATE_LIMITED)
        if spent >= self._limits.maximum_cost_centimes_per_day:
            raise ApplicationError(ErrorCode.AI_BUDGET_EXCEEDED)
        await self._references.validate(
            seller_id=seller_id,
            product_id=command.product_id,
            creative_id=command.creative_id,
            ad_account_id=command.ad_account_id,
        )
        state = await self._graph.run(
            _GraphCommand(
                seller_id=seller_id,
                product_id=command.product_id,
                creative_id=command.creative_id,
                objective=command.objective,
                daily_budget_centimes=command.daily_budget_centimes,
                locations=command.locations,
                instructions=command.instructions,
            )
        )
        error_code = state.get("error_code")
        if error_code is not None:
            raise ApplicationError(ErrorCode(error_code))
        proposal, response = state.get("proposal"), state.get("response")
        if not isinstance(proposal, CampaignProposal) or not isinstance(response, LlmResponse):
            raise ApplicationError(ErrorCode.INVALID_AI_OUTPUT)
        if spent + response.estimated_cost_centimes > self._limits.maximum_cost_centimes_per_day:
            raise ApplicationError(ErrorCode.AI_BUDGET_EXCEEDED)
        result = await self._repository.create(
            NewCampaignProposal(
                draft_id=uuid4(),
                seller_id=seller_id,
                product_id=command.product_id,
                creative_id=command.creative_id,
                ad_account_id=command.ad_account_id,
                goal=proposal.objective.value,
                budget_centimes=proposal.daily_budget_centimes,
                instructions=command.instructions,
                status="DRAFT",
                version=1,
                payload_digest=digest,
                idempotency_key=command.idempotency_key,
                created_at=now,
                updated_at=now,
                ai_proposal=proposal.model_dump(mode="json"),
                ai_prompt_version=proposal.prompt_version,
                ai_model_version=proposal.model_version,
                ai_input_tokens=response.input_tokens,
                ai_output_tokens=response.output_tokens,
                ai_estimated_cost_centimes=response.estimated_cost_centimes,
                ai_generated_at=now,
            )
        )
        if not result.created:
            if result.draft.payload_digest == digest:
                return CampaignProposalCreation(draft=result.draft, created=False)
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        return result
~~~

**Chno katakhod w katrje3.** Scoped generate command/time → rich draft or error.
**Tbe3 l-blocs b tartib.** Replay/digest, read current successful usage, load references and graph, check cost, persist accepted result.
**F runtime w memory.** Await leaves concurrency gap between budget read and save. No common reservation receipt; failing generation can incur charge without stored draft usage.
**Trace b data synthétique.** Synthetic S=800 cap 1000 A/B cost 150. Both compare projected 950, total 1100. Invalid output yields no successful row.
**L-failure li khassek t9der tfesser.** Proposed shared reserve + per-attempt settlement before/after provider, not just follow-up cost check.
**Fin tverify.** [P00_P21_BACKEND_VALIDATION_REPORT.md](docs/qa/P00_P21_BACKEND_VALIDATION_REPORT.md).
**Jarrab bo7dek.** Draw race test with 2 keys and barrier before fake model.

### Material and current eligibility

**Source directe.** [src/marketing_ai/application/proposals/request_approval.py:99–157](src/marketing_ai/application/proposals/request_approval.py#L99).

~~~python
    async def validate(self, *, seller_id: UUID, draft: CampaignProposalRecord) -> PayloadHash:
        if draft.seller_id != seller_id:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if draft.ai_proposal is None:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        try:
            proposal = CampaignProposal.model_validate_json(json.dumps(draft.ai_proposal))
        except ValueError:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED) from None
        if (
            proposal.objective.value != draft.goal
            or proposal.daily_budget_centimes != draft.budget_centimes
            or proposal.creative_id != draft.creative_id
        ):
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        cta = validate_objective_cta(proposal.objective, proposal.call_to_action, _ALLOWED_CTA)
        if not cta.allowed:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        await self._references.validate(
            seller_id=seller_id,
            product_id=draft.product_id,
            creative_id=draft.creative_id,
            ad_account_id=draft.ad_account_id,
        )
        context = await self._context_loader.load(
            seller_id=seller_id, product_id=draft.product_id, creative_id=draft.creative_id
        )
        try:
            context_matches = (
                getattr(context, "seller_id") == seller_id
                and getattr(getattr(context, "product"), "product_id") == draft.product_id
                and getattr(getattr(context, "creative"), "creative_id") == draft.creative_id
                and getattr(getattr(context, "product"), "seller_id") == seller_id
                and getattr(getattr(context, "creative"), "seller_id") == seller_id
                and getattr(getattr(context, "inventory"), "seller_id") == seller_id
            )
            stock = getattr(getattr(context, "inventory"), "available_units")
            creative_status = getattr(getattr(context, "creative"), "status")
        except AttributeError:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE) from None
        if not context_matches:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if not isinstance(creative_status, str) or creative_status not in {"ACTIVE", "APPROVED"}:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        try:
            stock_decision = validate_stock_before_publish(stock, self._config)
            reserved = await self._proposals.reserved_budget_centimes(
                seller_id=seller_id, excluding_draft_id=draft.draft_id
            )
            budget_decision = validate_daily_budget(
                DailyBudget(Money(draft.budget_centimes, self._config.PLATFORM_CURRENCY)),
                Money(reserved, self._config.PLATFORM_CURRENCY),
                self._config,
            )
        except DomainError:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED) from None
        if not stock_decision.allowed or not budget_decision.allowed:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        return execution_payload_hash(material_execution_payload(draft))
~~~

**Chno katakhod w katrje3.** Owned draft and seller → canonical PayloadHash or error.
**Tbe3 l-blocs b tartib.** Verify stored proposal matches draft, CTA, references and current scoped context. Enforce current creative lifecycle, stock minimum and reserved budget. Compute hash.
**F runtime w memory.** Current facts can change independently of frozen material bytes. Application reloads again at dispatch.
**Trace b data synthétique.** When stock drops, old material unchanged but fresh validation rejects.
**L-failure li khassek t9der tfesser.** No reconstructing authority from truncated base GET. Same currency labels not implicit FX.
**Fin tverify.** [test_approval_tampering.py](tests/security/test_approval_tampering.py).
**Jarrab bo7dek.** Write independent failure tests for wrong material and current stock.

### Pending approval with source revision

**Source directe.** [src/marketing_ai/application/proposals/request_approval.py:178–229](src/marketing_ai/application/proposals/request_approval.py#L178).

~~~python
    async def execute(
        self, *, seller_id: UUID, actor_id: UUID, draft_id: UUID, now: datetime
    ) -> ApprovalRequestResult:
        if not all(isinstance(value, UUID) for value in (seller_id, actor_id, draft_id)):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        draft = await self._proposals.get(seller_id=seller_id, draft_id=draft_id)
        if draft is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if draft.status not in {"DRAFT", "PENDING_APPROVAL"}:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        payload_hash = await self._policy.validate(seller_id=seller_id, draft=draft)
        if draft.status == "PENDING_APPROVAL":
            # The request snapshot was taken immediately before the DRAFT ->
            # PENDING_APPROVAL version increment.  A matching pending record is a
            # safe retry, not a second approval request.
            existing = await self._approvals.get_for_payload(
                seller_id=seller_id,
                draft_id=draft_id,
                proposal_version=draft.version - 1,
                payload_hash=payload_hash,
            )
            if existing is not None and existing.status is ApprovalStatus.PENDING:
                return ApprovalRequestResult(existing, created=False)
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        request = ApprovalRequest(
            approval_id=uuid4(),
            seller_id=seller_id,
            campaign_id=draft_id,
            payload_hash=payload_hash,
            requested_at=now,
            expires_at=self._policy.expires_at(now),
            requested_by=actor_id,
            proposal_version=draft.version,
        )
        created: ApprovalRequestCreation = await self._approvals.create(request)
        if not created.created:
            return ApprovalRequestResult(created.approval, created=False)
        try:
            await self._proposals.set_approval_status(
                seller_id=seller_id,
                draft_id=draft_id,
                expected_version=draft.version,
                status="PENDING_APPROVAL",
                now=now,
            )
        except LookupError:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND) from None
        except RuntimeError:
            raise ApplicationError(ErrorCode.STATE_CONFLICT) from None
        return ApprovalRequestResult(created.approval, created=True)
~~~

**Chno katakhod w katrje3.** Seller, actor, draft ID/time → ApprovalRequestResult.
**Tbe3 l-blocs b tartib.** Load owned draft, validate exact material, replay matching pending or create new with scoped/versioned keys, CAS draft state.
**F runtime w memory.** Approval and draft writes staged in same session, commits by HTTP handler. Replay follows recorded base version.
**Trace b data synthétique.** v3 draft becomes pending v4. Approval stores proposal_version=3. Pending replay same digest doesn't create new approval.
**L-failure li khassek t9der tfesser.** Approval version and current draft version differ by state; expiry independent. Public canonical review read still absent.
**Fin tverify.** [P11-exact-payload-approvals.md](docs/learning/P11-exact-payload-approvals.md).
**Jarrab bo7dek.** Simulate two requests, then change material under pending state.

### Human decision and stale conflict

**Source directe.** [src/marketing_ai/application/proposals/decide_approval.py:42–120](src/marketing_ai/application/proposals/decide_approval.py#L42).

~~~python
    async def execute(
        self,
        *,
        seller_id: UUID,
        actor_id: UUID,
        draft_id: UUID,
        approval_id: UUID,
        approved: bool,
        now: datetime,
    ) -> ApprovalDecisionResult:
        if not all(
            isinstance(value, UUID) for value in (seller_id, actor_id, draft_id, approval_id)
        ):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        if not isinstance(approved, bool) or not isinstance(now, datetime) or now.tzinfo is None:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        draft = await self._proposals.get(seller_id=seller_id, draft_id=draft_id)
        if draft is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        request = await self._approvals.get(
            seller_id=seller_id, approval_id=approval_id, lock_for_update=True
        )
        if request is None or request.campaign_id != draft_id:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        desired = ApprovalStatus.APPROVED if approved else ApprovalStatus.REJECTED
        if request.status is not ApprovalStatus.PENDING:
            if request.status is desired:
                # A duplicate decision is safe to replay only while it still refers to
                # the exact approved snapshot.  This also prevents a stale approval
                # from being treated as valid after a material draft edit.
                if draft.version != request.proposal_version + 2:
                    raise ApplicationError(ErrorCode.STATE_CONFLICT)
                current_payload_hash = await self._policy.validate(seller_id=seller_id, draft=draft)
                if current_payload_hash != request.payload_hash:
                    raise ApplicationError(ErrorCode.STATE_CONFLICT)
                return ApprovalDecisionResult(request, changed=False)
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        if (
            draft.status != "PENDING_APPROVAL"
            or draft.version != request.proposal_version + 1
            or now >= request.expires_at
        ):
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        current_payload_hash = await self._policy.validate(seller_id=seller_id, draft=draft)
        if current_payload_hash != request.payload_hash:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        try:
            decided = decide_approval_request(
                request, approver_id=actor_id, approved=approved, decided_at=now
            )
        except DomainError:
            raise ApplicationError(ErrorCode.STATE_CONFLICT) from None
        saved = await self._approvals.save(decided)
        try:
            await self._proposals.set_approval_status(
                seller_id=seller_id,
                draft_id=draft_id,
                expected_version=draft.version,
                status="APPROVED" if approved else "REJECTED",
                now=now,
            )
        except LookupError:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND) from None
        except RuntimeError:
            raise ApplicationError(ErrorCode.STATE_CONFLICT) from None
        if self._audit is not None:
            await self._audit.record(
                action="APPROVAL_APPROVED" if approved else "APPROVAL_REJECTED",
                object_type="approvals",
                object_id=approval_id,
                seller_id=seller_id,
                actor_id=actor_id,
                before=SafeState(status=ApprovalStatus.PENDING.value),
                after=SafeState(status=desired.value, payload_hash=request.payload_hash.digest),
                request_id=self._request_id,
                now=now,
                approval_id=approval_id,
            )
        return ApprovalDecisionResult(saved, changed=True)
~~~

**Chno katakhod w katrje3.** Scope actor IDs and approve bool/time → decision result.
**Tbe3 l-blocs b tartib.** Read scoped draft and exact request, expiry/version/state validation, material recheck when approving, save decision and draft state.
**F runtime w memory.** Route permission establishes verified actor; DB update protects overlaid revisions, primitive bool not authority itself.
**Trace b data synthétique.** Pending v4 when approval version 3 -> approved v5. Conflicting already recorded choice cannot overwrite casually.
**L-failure li khassek t9der tfesser.** Browser display memory is not canonical review. User permission and content equality must both hold.
**Fin tverify.** [F02-proposals-approvals-publication.md](docs/learning/F02-proposals-approvals-publication.md).
**Jarrab bo7dek.** Use fixed clock and compare approve at expiry vs one moment earlier.

<a id="walk-10"></a>

## Walk 10. Publication, recovery w status actions

Follow exact owner of each commit. Unknown remote effect can coexist with stale SQL, final commit exception or no current task. Reconcile before repeat. Separate status actions require their own safety proof.

F simulation prepare and commit1 gha ykoun mapping d key. Claim commit2 gha ykoun state EXECUTING. Provider t3 can apply effect qbel socket reply. SQL update final t4 t9der tcommit w response tdi3. F doctor notebook if `commit` throw, kteb unknown until DB read. Ila provider mchekek, `find_paused_campaign` louwel. Ma tkounch 3ndek signal sufficient bash t3ayet l create again ila l-observer ma jawbch. UI observe current state bla new key.

### Intent and dedup precede remote effect

**Source directe.** [src/marketing_ai/application/campaigns/publish.py:118–198](src/marketing_ai/application/campaigns/publish.py#L118).

~~~python
    async def prepare(
        self,
        *,
        seller_id: UUID,
        actor_id: UUID,
        draft_id: UUID,
        idempotency_key: str,
        now: datetime,
    ) -> PublicationPreparation:
        self._validate_input(seller_id, actor_id, draft_id, idempotency_key, now)
        draft = await self._drafts.get(seller_id=seller_id, draft_id=draft_id, lock_for_update=True)
        if draft is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        payload_hash = await self._policy.validate(
            seller_id=seller_id, draft=cast(CampaignProposalRecord, draft)
        )
        existing = await self._idempotency.get(seller_id=seller_id, key=idempotency_key)
        if existing is not None and existing.expires_at > now:
            if existing.payload_hash != payload_hash or existing.execution_id is None:
                raise ApplicationError(ErrorCode.STATE_CONFLICT)
            execution = await self._executions.get(
                seller_id=seller_id, execution_id=existing.execution_id
            )
            if execution is None or execution.campaign_id != draft_id:
                raise ApplicationError(ErrorCode.STATE_CONFLICT)
            return PublicationPreparation(execution=execution, created=False)
        if existing is not None:
            await self._idempotency.delete_if_expired(
                seller_id=seller_id, key=idempotency_key, now=now
            )
        approval = await self._approval_for_new_execution(
            seller_id=seller_id, draft=draft, payload_hash=payload_hash, now=now
        )
        execution = await self._executions.create(
            CampaignExecution(
                execution_id=uuid4(),
                seller_id=seller_id,
                campaign_id=draft_id,
                approval_id=approval.approval_id,
                idempotency_key=idempotency_key,
                payload_hash=payload_hash,
                requested_by=actor_id,
                requested_at=now,
                updated_at=now,
            )
        )
        record = await self._idempotency.create(
            IdempotencyRecord(
                seller_id=seller_id,
                key=idempotency_key,
                payload_hash=payload_hash,
                execution_id=execution.execution_id,
                created_at=now,
                expires_at=now + timedelta(hours=self._idempotency_ttl_hours),
            )
        )
        if record.execution_id is None:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        if record.execution_id != execution.execution_id:
            await self._executions.delete(seller_id=seller_id, execution_id=execution.execution_id)
            if record.payload_hash != payload_hash:
                raise ApplicationError(ErrorCode.STATE_CONFLICT)
            replay = await self._executions.get(
                seller_id=seller_id, execution_id=record.execution_id
            )
            if replay is None:
                raise ApplicationError(ErrorCode.STATE_CONFLICT)
            return PublicationPreparation(execution=replay, created=False)
        try:
            await self._drafts.set_publication_status(
                seller_id=seller_id,
                draft_id=draft_id,
                expected_version=draft.version,
                status="EXECUTING",
                now=now,
            )
        except LookupError:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND) from None
        except RuntimeError:
            raise ApplicationError(ErrorCode.STATE_CONFLICT) from None
        return PublicationPreparation(execution=execution, created=True)
~~~

**Chno katakhod w katrje3.** Seller/actor/draft/key/time → execution and created flag.
**Tbe3 l-blocs b tartib.** Validate optional existing TTL mapping and compatibility, fresh approval/policy, create durable execution intent and idempotency mapping.
**F runtime w memory.** Insert constraints arbitrate races and route commit makes record visible. No remote effect at this step.
**Trace b data synthétique.** Client reuses key and same draft returns existing execution. Changed or incompatible material conflict.
**L-failure li khassek t9der tfesser.** Record expiration doesn't delete provider state. Do not call provider during prepare.
**Fin tverify.** [test_publish_preconditions.py](tests/unit/campaigns/test_publish_preconditions.py).
**Jarrab bo7dek.** Model two sessions, key collision and first writer rollback.

### Only eligible execution can advance

**Source directe.** [src/marketing_ai/application/campaigns/publish.py:201–214](src/marketing_ai/application/campaigns/publish.py#L201).

~~~python
    async def claim(
        self, *, seller_id: UUID, execution_id: UUID, now: datetime
    ) -> PublicationClaim:
        execution = await self._executions.get(
            seller_id=seller_id, execution_id=execution_id, lock_for_update=True
        )
        if execution is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if execution.status is not ExecutionStatus.PENDING:
            return PublicationClaim(execution=execution, claimed=False)
        claimed = await self._executions.save(
            replace(execution, status=ExecutionStatus.EXECUTING, updated_at=now)
        )
        return PublicationClaim(execution=claimed, claimed=True)
~~~

**Chno katakhod w katrje3.** Seller and execution ID/time → PublicationClaim.
**Tbe3 l-blocs b tartib.** Scoped lock/check, transition PENDING to EXECUTING only eligible row, return claim flag otherwise.
**F runtime w memory.** Commit releases row lock before dispatch; state may remain executing after process death.
**Trace b data synthétique.** A claims and commits. B reading current row can't claim. B observes state but not network effect.
**L-failure li khassek t9der tfesser.** Local serialization no exactly-once Meta. Locks held over network wouldn't add atomicity across systems.
**Fin tverify.** [test_publish_preconditions.py](tests/unit/campaigns/test_publish_preconditions.py).
**Jarrab bo7dek.** Implement local compare-and-set and show two competing writers.

### Revalidate then classify remote result

**Source directe.** [src/marketing_ai/application/campaigns/publish.py:217–308](src/marketing_ai/application/campaigns/publish.py#L217).

~~~python
    async def dispatch(
        self, *, seller_id: UUID, execution_id: UUID, now: datetime
    ) -> CampaignExecution:
        execution = await self._executions.get(seller_id=seller_id, execution_id=execution_id)
        if execution is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if execution.status is not ExecutionStatus.EXECUTING:
            return execution
        draft = await self._drafts.get(seller_id=seller_id, draft_id=execution.campaign_id)
        if draft is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        try:
            payload_hash, approval, credential_reference = await self._revalidate_for_write(
                seller_id=seller_id, draft=draft, approval_id=execution.approval_id, now=now
            )
        except ApplicationError as error:
            return await self._finish_failure(
                execution=execution,
                draft=draft,
                error=error,
                now=now,
                ambiguity=False,
            )
        if payload_hash != execution.payload_hash:
            return await self._finish_failure(
                execution=execution,
                draft=draft,
                error=ApplicationError(ErrorCode.STATE_CONFLICT),
                now=now,
                ambiguity=False,
            )
        try:
            await require_writes(
                self._writes,
                context=WriteAuditContext(
                    "PUBLISH",
                    seller_id,
                    execution.requested_by,
                    execution.campaign_id,
                    execution.approval_id,
                    execution.execution_id,
                ),
            )
        except ApplicationError as error:
            if error.code is not ErrorCode.META_WRITES_DISABLED:
                raise
            return await self._finish_failure(
                execution=execution,
                draft=draft,
                error=error,
                now=now,
                ambiguity=False,
            )
        try:
            result = await self._gateway.create_paused_campaign(
                seller_id=seller_id,
                credential_reference=credential_reference,
                request=self._meta_request(draft=draft, execution=execution),
            )
        except ApplicationError as error:
            return await self._finish_failure(
                execution=execution,
                draft=draft,
                error=error,
                now=now,
                ambiguity=error.code
                in {
                    ErrorCode.UPSTREAM_TIMEOUT,
                    ErrorCode.DEPENDENCY_UNAVAILABLE,
                    ErrorCode.UPSTREAM_INVALID_RESPONSE,
                    ErrorCode.RATE_LIMITED,
                },
            )
        if not result.is_complete_paused:
            return await self._finish_partial(
                execution=execution, draft=draft, approval=approval, result=result, now=now
            )
        completed = await self._executions.save(
            replace(
                execution,
                status=ExecutionStatus.PUBLISHED,
                updated_at=now,
                external_campaign_id=result.external_campaign_id,
                external_ad_set_id=result.external_ad_set_id,
                external_creative_id=result.external_creative_id,
                external_ad_id=result.external_ad_id,
                external_status=result.status,
            )
        )
        await self._set_draft_status(draft=draft, status="PUBLISHED", now=now)
        await self._approvals.save(approval._consume())
        return completed
~~~

**Chno katakhod w katrje3.** Execution ID, scope, now → CampaignExecution.
**Tbe3 l-blocs b tartib.** Validate owned state/material/digest/version/link/fresh policy, check write barrier, call typed gateway. Store full or partial progress or classified failure.
**F runtime w memory.** Claim already committed. Dispatch performs new SQL activity and wire I/O, result commit stays in caller.
**Trace b data synthétique.** Fake partial campaign+adset may leave uncertainty and known IDs. Successful dispatch then failed SQL commit leaves possible remote object.
**L-failure li khassek t9der tfesser.** Avoid blind retry. D04 fresh stock check and D01 consume preservation apply; read recovery relevant.
**Fin tverify.** [test_publication_audit_regressions.py](tests/unit/campaigns/test_publication_audit_regressions.py).
**Jarrab bo7dek.** Inject complete, partial and timeout fake results; build state table and gateway count.

### Three commits and response semantics

**Source directe.** [src/marketing_ai/api/v1/campaign_proposals.py:436–484](src/marketing_ai/api/v1/campaign_proposals.py#L436).

~~~python
async def publish(
    draft_id: UUID,
    context: Annotated[SellerContext, Depends(get_seller_context)],
    principal: Annotated[Principal, Depends(get_authenticated_principal)],
    _: Annotated[object, Depends(require_permission(Permission.ADS_MANAGE))],
    service: Annotated[PublishCampaign, Depends(publish_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
    response: Response,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=255)],
) -> CampaignExecutionOut:
    now = datetime.now(UTC)
    outcome = "failure"
    try:
        preparation = await service.prepare(
            seller_id=context.seller_id,
            actor_id=principal.user_id,
            draft_id=draft_id,
            idempotency_key=idempotency_key,
            now=now,
        )
        await session.commit()
        if not preparation.created:
            response.status_code = status.HTTP_200_OK
            output = execution_output(preparation.execution)
            outcome = "replayed"
            return output
        claim = await service.claim(
            seller_id=context.seller_id, execution_id=preparation.execution.execution_id, now=now
        )
        await session.commit()
        if not claim.claimed:
            response.status_code = status.HTTP_202_ACCEPTED
            output = execution_output(claim.execution)
            outcome = "already_claimed"
            return output
        result = await service.dispatch(
            seller_id=context.seller_id, execution_id=claim.execution.execution_id, now=now
        )
        await session.commit()
        result_status = getattr(getattr(result, "status"), "value", getattr(result, "status"))
        if result_status != "PUBLISHED":
            response.status_code = status.HTTP_202_ACCEPTED
        output = execution_output(result)
        outcome = str(result_status).lower()
        return output
    finally:
        # One observation per request, including claim/dispatch/final-commit failures.
        # This metric never turns an unknown external result into a safe write retry.
        PUBLICATION_ATTEMPTS.labels(outcome).inc()
~~~

**Chno katakhod w katrje3.** HTTP path/header/principal/session/use case → execution DTO/status.
**Tbe3 l-blocs b tartib.** Prepare commit → replay 200; claim commit → 202 if already claimed; dispatch commit → status by actual result; observe attempt in finally.
**F runtime w memory.** Output conversion after durable writes can fail, API response isn't proof of absent external effect. Finally runs on Python unwind.
**Trace b data synthétique.** Commit3 fails after Meta replied: locally stale state may persist. 202 carries actual business status, read it.
**L-failure li khassek t9der tfesser.** D06 counter scope per response invocation not guaranteed across hard crash. Never auto retry with different key.
**Fin tverify.** [test_publication_audit_regressions.py](tests/unit/campaigns/test_publication_audit_regressions.py).
**Jarrab bo7dek.** Spy three commits; fail each separately and predict visible local/remote state.

### Lookup before action

**Source directe.** [src/marketing_ai/application/campaigns/reconcile.py:143–232](src/marketing_ai/application/campaigns/reconcile.py#L143).

~~~python
    async def execute(
        self, *, seller_id: UUID, execution_id: UUID, now: datetime
    ) -> ReconciliationResult:
        self._validate_input(seller_id=seller_id, execution_id=execution_id, now=now)
        execution = await self._executions.get(
            seller_id=seller_id, execution_id=execution_id, lock_for_update=True
        )
        if execution is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if execution.status not in {
            ExecutionStatus.EXECUTING,
            ExecutionStatus.RECONCILIATION_REQUIRED,
        }:
            return ReconciliationResult(execution=execution, category=None)
        draft = await self._drafts.get(
            seller_id=seller_id, draft_id=execution.campaign_id, lock_for_update=True
        )
        if draft is None:
            return ReconciliationResult(
                execution=await self._finish_failed(
                    execution=execution,
                    draft=None,
                    error=ApplicationError(ErrorCode.RESOURCE_NOT_FOUND),
                    now=now,
                ),
                category=ExternalFailureCategory.PERMANENT_VALIDATION,
            )
        if draft.status not in {"EXECUTING", "RECONCILIATION_REQUIRED"}:
            return ReconciliationResult(
                execution=await self._finish_failed(
                    execution=execution,
                    draft=draft,
                    error=ApplicationError(ErrorCode.STATE_CONFLICT),
                    now=now,
                ),
                category=ExternalFailureCategory.PERMANENT_VALIDATION,
            )
        execution, draft = await self._mark_reconciliation_required(
            execution=execution, draft=draft, failure_code=execution.failure_code, now=now
        )
        connection = await self._connections.get_connected_for_ad_account(
            seller_id=seller_id, external_account_id=draft.ad_account_id, now=now
        )
        credential_reference = None if connection is None else connection.credential_reference
        if not credential_reference:
            return ReconciliationResult(
                execution=await self._finish_failed(
                    execution=execution,
                    draft=draft,
                    error=ApplicationError(ErrorCode.RESOURCE_NOT_FOUND),
                    now=now,
                ),
                category=ExternalFailureCategory.PERMANENT_AUTHORIZATION,
            )
        try:
            observed = await self._gateway.find_paused_campaign(
                seller_id=seller_id,
                credential_reference=credential_reference,
                external_account_id=draft.ad_account_id,
                idempotency_key=execution.idempotency_key,
            )
        except ApplicationError as error:
            category = self._classify_read_failure(error)
            if category in {
                ExternalFailureCategory.SAFE_TO_RETRY_READ,
                ExternalFailureCategory.RATE_LIMITED,
            }:
                execution, _ = await self._mark_reconciliation_required(
                    execution=execution, draft=draft, failure_code=error.code.value, now=now
                )
                return ReconciliationResult(execution=execution, category=category)
            return ReconciliationResult(
                execution=await self._finish_failed(
                    execution=execution, draft=draft, error=error, now=now
                ),
                category=category,
            )
        if observed is not None:
            return ReconciliationResult(
                execution=await self._apply_observed_publication(
                    execution=execution, draft=draft, observed=observed, now=now
                ),
                category=None,
            )
        return await self._retry_after_absence(
            execution=execution,
            draft=draft,
            credential_reference=credential_reference,
            now=now,
        )
~~~

**Chno katakhod w katrje3.** Scoped execution/time → ReconciliationResult.
**Tbe3 l-blocs b tartib.** Inspect local material, credentials and current state, lookup stable fingerprint, validate evidence, apply confirmed result or classify absence/ambiguity.
**F runtime w memory.** Local receiver can learn a previous remote effect after failed response, no automatic distributed rollback.
**Trace b data synthétique.** Expected external IDs found → adopt result, no new create. Unknown lookup → keep recovery-required.
**L-failure li khassek t9der tfesser.** Observing no object in incomplete read not definite absence. Periodic schedule absent from current Beat.
**Fin tverify.** [test_reconciliation.py](tests/integration/campaigns/test_reconciliation.py).
**Jarrab bo7dek.** Fake unknown then valid match, assert never re-dispatch automatically before observation.

### Repeat only through bounded conditions

**Source directe.** [src/marketing_ai/application/campaigns/reconcile.py:234–331](src/marketing_ai/application/campaigns/reconcile.py#L234).

~~~python
    async def _retry_after_absence(
        self,
        *,
        execution: CampaignExecution,
        draft: ReconciliationDraft,
        credential_reference: str,
        now: datetime,
    ) -> ReconciliationResult:
        try:
            payload_hash = await self._policy.validate(
                seller_id=execution.seller_id, draft=cast(CampaignProposalRecord, draft)
            )
            await self._approved_exact_payload(
                execution=execution, draft=draft, payload_hash=payload_hash, now=now
            )
        except ApplicationError as error:
            category = self._classify_read_failure(error)
            if category is ExternalFailureCategory.SAFE_TO_RETRY_READ:
                saved, _ = await self._mark_reconciliation_required(
                    execution=execution, draft=draft, failure_code=error.code.value, now=now
                )
                return ReconciliationResult(execution=saved, category=category)
            return ReconciliationResult(
                execution=await self._finish_failed(
                    execution=execution, draft=draft, error=error, now=now
                ),
                category=category,
            )
        if payload_hash != execution.payload_hash:
            conflict_error = ApplicationError(ErrorCode.STATE_CONFLICT)
            return ReconciliationResult(
                execution=await self._finish_failed(
                    execution=execution, draft=draft, error=conflict_error, now=now
                ),
                category=ExternalFailureCategory.PERMANENT_VALIDATION,
            )
        # Reads and observed-state repair still work while emergency writes are disabled.
        # Check before changing retry state; denied work remains reconcilable.
        await require_writes(
            self._writes,
            context=WriteAuditContext(
                "RECONCILE",
                execution.seller_id,
                None,
                execution.campaign_id,
                execution.approval_id,
                execution.execution_id,
            ),
        )
        try:
            executing_draft = await self._set_draft_status(draft=draft, status="EXECUTING", now=now)
        except ApplicationError as error:
            return ReconciliationResult(
                execution=await self._finish_failed(
                    execution=execution, draft=draft, error=error, now=now
                ),
                category=ExternalFailureCategory.PERMANENT_VALIDATION,
            )
        executing = await self._executions.save(
            replace(
                execution,
                status=ExecutionStatus.EXECUTING,
                updated_at=now,
                failure_code=None,
            )
        )
        try:
            created = await self._gateway.create_paused_campaign(
                seller_id=execution.seller_id,
                credential_reference=credential_reference,
                request=self._meta_request(draft=executing_draft, execution=executing),
            )
        except ApplicationError as error:
            category = self._classify_write_failure(error)
            if category in {
                ExternalFailureCategory.AMBIGUOUS_WRITE,
                ExternalFailureCategory.SAFE_TO_RETRY_PRE_WRITE,
                ExternalFailureCategory.RATE_LIMITED,
            }:
                saved, _ = await self._mark_reconciliation_required(
                    execution=executing,
                    draft=executing_draft,
                    failure_code=error.code.value,
                    now=now,
                )
                return ReconciliationResult(execution=saved, category=category)
            return ReconciliationResult(
                execution=await self._finish_failed(
                    execution=executing, draft=executing_draft, error=error, now=now
                ),
                category=category,
            )
        return ReconciliationResult(
            execution=await self._apply_observed_publication(
                execution=executing, draft=executing_draft, observed=created, now=now
            ),
            category=None,
        )
~~~

**Chno katakhod w katrje3.** Internal scoped absence and prior state → classified retry result.
**Tbe3 l-blocs b tartib.** Verify retry eligibility and fresh approval/control/link; use previous intent and preserve ambiguity on failure.
**F runtime w memory.** Another effect between lookup and retry possible if upstream proof weak. Local lock no external guarantee.
**Trace b data synthétique.** Synthetic absence with expired approval cannot pass revalidation. Same stable identity maintained where safe retry exists.
**L-failure li khassek t9der tfesser.** Do not interpret ordinary provider not-found uniformly. Keep scope explicit.
**Fin tverify.** [test_reconciliation.py](tests/integration/campaigns/test_reconciliation.py).
**Jarrab bo7dek.** Map combinations of absent, out-of-stock and expired approval.

### Pause/resume action and gap

**Source directe.** [src/marketing_ai/application/campaigns/pause.py:121–229](src/marketing_ai/application/campaigns/pause.py#L121).

~~~python
    async def execute(
        self,
        *,
        seller_id: UUID,
        actor_id: UUID,
        campaign_id: UUID,
        idempotency_key: str,
        now: datetime,
    ) -> CampaignActionResult:
        self._validate(
            seller_id=seller_id,
            actor_id=actor_id,
            campaign_id=campaign_id,
            idempotency_key=idempotency_key,
            now=now,
        )
        execution = await self._executions.get_latest_for_campaign(
            seller_id=seller_id, campaign_id=campaign_id, lock_for_update=True
        )
        draft = await self._drafts.get(
            seller_id=seller_id, draft_id=campaign_id, lock_for_update=True
        )
        if draft is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if execution is None:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        if execution.status is ExecutionStatus.RECONCILIATION_REQUIRED:
            return CampaignActionResult(self.action, False, _view(draft, execution))
        if draft.status != "PUBLISHED":
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        if execution.status is not ExecutionStatus.PUBLISHED or not execution.external_campaign_id:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        if execution.external_status == self.desired_external_status:
            await self._audit_outcome(
                seller_id=seller_id,
                actor_id=actor_id,
                campaign_id=campaign_id,
                outcome="replayed",
                now=now,
            )
            return CampaignActionResult(self.action, False, _view(draft, execution))
        connection = await self._connections.get_connected_for_ad_account(
            seller_id=seller_id, external_account_id=draft.ad_account_id, now=now
        )
        credential_reference = None if connection is None else connection.credential_reference
        if not credential_reference:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        # The authoritative barrier is outside the gateway ambiguity handler:
        # a denied pre-write check must never be mistaken for attempted Meta work.
        await require_writes(
            self._writes,
            context=WriteAuditContext(
                self.action,
                seller_id,
                actor_id,
                campaign_id,
                execution.approval_id,
                execution.execution_id,
            ),
        )
        try:
            result = await self._call_gateway(
                seller_id=seller_id,
                credential_reference=credential_reference,
                external_account_id=draft.ad_account_id,
                external_campaign_id=execution.external_campaign_id,
                idempotency_key=idempotency_key,
            )
            self._validate_gateway_result(
                result=result,
                external_account_id=draft.ad_account_id,
                external_campaign_id=execution.external_campaign_id,
            )
        except ApplicationError as error:
            if error.code not in {
                ErrorCode.UPSTREAM_TIMEOUT,
                ErrorCode.DEPENDENCY_UNAVAILABLE,
                ErrorCode.UPSTREAM_INVALID_RESPONSE,
            }:
                raise
            reconciled_draft, reconciled_execution = await self._mark_action_uncertain(
                draft=draft, execution=execution, failure_code=error.code.value, now=now
            )
            await self._audit_outcome(
                seller_id=seller_id,
                actor_id=actor_id,
                campaign_id=campaign_id,
                outcome="reconciliation_required",
                now=now,
            )
            return CampaignActionResult(
                self.action, False, _view(reconciled_draft, reconciled_execution)
            )
        updated = await self._executions.save(
            replace(
                execution,
                updated_at=now,
                external_status=self.desired_external_status,
                failure_code=None,
            )
        )
        await self._audit_outcome(
            seller_id=seller_id,
            actor_id=actor_id,
            campaign_id=campaign_id,
            outcome="changed",
            now=now,
        )
        return CampaignActionResult(self.action, True, _view(draft, updated))
~~~

**Chno katakhod w katrje3.** Scoped actor/campaign and key/time → CampaignActionResult.
**Tbe3 l-blocs b tartib.** Load current owned draft/execution/link, check action state/read model, write gate, typed gateway, validate result/audit or mark unknown.
**F runtime w memory.** Actions update existing execution; missing equivalent action-specific durable intent/exact approval and fresh resume safety.
**Trace b data synthétique.** Fake PAUSED resumes only through gated configured path; initial create approval doesn't prove safe later budget/stock.
**L-failure li khassek t9der tfesser.** Proposed separate action ledger before enabling. Avoid optimistic UI activation on admitted action.
**Fin tverify.** [PRODUCTION_GAPS.md](docs/verification/PRODUCTION_GAPS.md).
**Jarrab bo7dek.** Design synthetic resume precondition failure and proposed proof before fake dispatch.

### Combine durable and external status safely

**Source directe.** [src/marketing_ai/application/campaigns/list_campaigns.py:108–126](src/marketing_ai/application/campaigns/list_campaigns.py#L108).

~~~python
def campaign_view(record: CampaignReadRecord) -> CampaignView:
    status = _business_status(record)
    warning = (
        "UPSTREAM_STATE_UNCERTAIN"
        if status is CampaignBusinessStatus.RECONCILIATION_REQUIRED
        else None
    )
    return CampaignView(
        campaign_id=record.campaign_id,
        product_id=record.product_id,
        ad_account_id=record.ad_account_id,
        status=status,
        created_at=record.created_at,
        updated_at=record.updated_at,
        external_campaign_id=record.external_campaign_id,
        external_status=record.external_status,
        failure_code=record.failure_code,
        upstream_state_warning=warning,
    )
~~~

**Chno katakhod w katrje3.** Typed CampaignReadRecord -> CampaignView with business and provenance fields.
**Tbe3 l-blocs b tartib.** Derive business status from stored intent/execution and remote observations, without overwriting uncertain local records.
**F runtime w memory.** Pure transformation allocates DTO not using new remote HTTP. State priority and authoritative times remain useful.
**Trace b data synthétique.** Provider status appears PAUSED but latest local action needs reconciliation; read view must express warning/state according to mapper.
**L-failure li khassek t9der tfesser.** Never infer ACTIVE from PUBLISHED. Mapping table should be unit tested with conflicting statuses and None.
**Fin tverify.** [test_campaigns.py](tests/api/test_campaigns.py).
**Jarrab bo7dek.** Set conflicting combinations of external and execution states, predict view values.

<a id="walk-11"></a>

## Walk 11. Worker delivery, locking w background sync

Queue delivery, lease ownership, rate units and durable snapshot each protect different resource. Bound repeated work and select cumulative observations correctly.

F queue message kayn IDs w time params, machi SQL object wla approval. Mlli worker kayreceive, kayrebuild typed inputs w y3awed charge authorized target read. Ila lease expire, juj workers y9dro ytla9aw. Characteristic safety property hiya durable snapshot unique key, plus rate admission per seller/account. Redis token expired release ma kayms7ch token jdida. T9der tchof broker replay even when first attempt SQL persisted; proof needs actual stored observations.

### Broker tasks and scheduling

**Source directe.** [src/marketing_ai/workers/celery_app.py:25–128](src/marketing_ai/workers/celery_app.py#L25).

~~~python
def create_celery_app(settings: Settings | None = None) -> Celery:
    overrides = [
        name
        for name in (
            "CELERY_BROKER_URL",
            "CELERY_BROKER_READ_URL",
            "CELERY_BROKER_WRITE_URL",
            "CELERY_RESULT_BACKEND",
        )
        if os.environ.get(name)
    ]
    if overrides:
        raise ConfigurationError(
            "Unsupported Celery configuration overrides: " + ", ".join(overrides)
        )
    configuration = settings if settings is not None else load_settings()
    required = (
        "REDIS_SOCKET_TIMEOUT_SECONDS",
        "REDIS_LOCK_TTL_SECONDS",
        "CELERY_WORKER_CONCURRENCY",
        "CELERY_TASK_SOFT_TIME_LIMIT_SECONDS",
        "CELERY_TASK_TIME_LIMIT_SECONDS",
        "CELERY_VISIBILITY_TIMEOUT_SECONDS",
        "PERFORMANCE_SYNC_BATCH_SIZE",
        "META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE",
    )
    missing = [name for name in required if getattr(configuration, name) is None]
    if missing:
        raise ConfigurationError("Missing worker configuration: " + ", ".join(missing))
    assert configuration.META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE is not None
    if (
        buffered_request_capacity(
            configuration.META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE,
            configuration.META_API_RATE_LIMIT_BUFFER_PCT,
        )
        <= 0
    ):
        raise ConfigurationError("Buffered Meta read rate must permit at least one request")
    assert configuration.CELERY_VISIBILITY_TIMEOUT_SECONDS is not None
    # Redis must not redeliver an ETA retry before its largest possible countdown.
    if configuration.CELERY_VISIBILITY_TIMEOUT_SECONDS <= max(
        60, configuration.META_WRITE_TIMEOUT_SECONDS
    ):
        raise ConfigurationError(
            "Celery visibility timeout must exceed the maximum sync retry countdown"
        )
    broker = redis_url(configuration)
    app = Celery("marketing_ai", broker=broker, backend=None)
    app.conf.update(
        accept_content=["json"],
        task_serializer="json",
        result_serializer="json",
        result_accept_content=["json"],
        task_ignore_result=True,
        task_store_errors_even_if_ignored=False,
        task_remote_tracebacks=False,
        task_acks_late=True,
        task_reject_on_worker_lost=True,
        task_acks_on_failure_or_timeout=True,
        worker_prefetch_multiplier=1,
        worker_concurrency=configuration.CELERY_WORKER_CONCURRENCY,
        worker_pool="prefork",
        task_soft_time_limit=configuration.CELERY_TASK_SOFT_TIME_LIMIT_SECONDS,
        task_time_limit=configuration.CELERY_TASK_TIME_LIMIT_SECONDS,
        broker_use_ssl={"ssl_cert_reqs": ssl.CERT_REQUIRED, "ssl_check_hostname": True}
        if urlsplit(broker).scheme == "rediss"
        else None,
        broker_connection_timeout=configuration.REDIS_SOCKET_TIMEOUT_SECONDS,
        broker_connection_retry_on_startup=True,
        broker_connection_max_retries=configuration.MAX_RETRIES_META_WRITE,
        broker_transport_options={
            "visibility_timeout": configuration.CELERY_VISIBILITY_TIMEOUT_SECONDS,
            "socket_timeout": configuration.REDIS_SOCKET_TIMEOUT_SECONDS,
            "socket_connect_timeout": configuration.REDIS_SOCKET_TIMEOUT_SECONDS,
            "retry_on_timeout": False,
        },
        task_publish_retry=False,
        timezone="UTC",
        enable_utc=True,
        task_default_queue="performance",
        task_default_delivery_mode="persistent",
        worker_hijack_root_logger=False,
        worker_redirect_stdouts=False,
        worker_enable_remote_control=False,
        beat_schedule={
            "assistant-history-retention": {
                "task": "marketing_ai.purge_assistant_history",
                "schedule": configuration.PERFORMANCE_SYNC_INTERVAL_MINUTES * 60,
            },
            "campaign-performance-sync": {
                "task": "marketing_ai.start_performance_sync",
                "schedule": configuration.PERFORMANCE_SYNC_INTERVAL_MINUTES * 60,
            },
        },
    )

    def setup_safe_logging(**_: Any) -> None:
        configure_logging(environment=configuration.ENVIRONMENT, level=configuration.LOG_LEVEL)

    setup_logging.connect(setup_safe_logging, weak=False)
    instrument_celery(app, configuration)
    register_sync_tasks(app, configuration)
    register_retention_task(app, configuration)
    return app
~~~

**Chno katakhod w katrje3.** Settings → Celery object with worker/time/broker configuration.
**Tbe3 l-blocs b tartib.** Validate config, JSON serializers, ack-late/worker loss, visibility and task limits. Register sync/retention and schedule.
**F runtime w memory.** Jobs cross processes through serialized IDs, no shared ORM objects. Beat distinct from worker.
**Trace b data synthétique.** Crash after SQL commit before ACK can cause delivery again. Source schedule no reconciliation task.
**L-failure li khassek t9der tfesser.** Late ACK alone not full delivery guarantee. Distinguish execution receipt from broker visibility.
**Fin tverify.** [P15-background-performance-sync.md](docs/learning/P15-background-performance-sync.md).
**Jarrab bo7dek.** Implement simulated queue reserved list and requeue lost worker task.

### Expiry and token-specific release

**Source directe.** [src/marketing_ai/infrastructure/redis/locks.py:58–73](src/marketing_ai/infrastructure/redis/locks.py#L58).

~~~python
    async def lease(self, *, target: SyncTarget, bucket: datetime) -> AsyncIterator[bool]:
        key = f"sync:lease:{target.seller_id}:{target.campaign_id}:{int(bucket.timestamp())}"
        token = token_hex()
        try:
            acquired = bool(await self.client.set(key, token, nx=True, ex=self.lock_ttl_seconds))
        except RedisError, OSError:
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
        try:
            yield acquired
        finally:
            if acquired:
                try:
                    await cast(Awaitable[object], self.client.eval(_RELEASE, 1, key, token))
                except RedisError, OSError:
                    # Expiry is sufficient; do not mask a committed snapshot/read error.
                    pass
~~~

**Chno katakhod w katrje3.** Target/time bucket → context yields acquired bool.
**Tbe3 l-blocs b tartib.** SET NX EX with generated owner token. Finally Lua compare and delete if still owner; release failure doesn't mask work.
**F runtime w memory.** Old owner may continue after TTL, no SQL fencing token. Lua atomic inside Redis only.
**Trace b data synthétique.** A TTL 10 expires, B acquires at 11, A release at 12 must preserve B token.
**L-failure li khassek t9der tfesser.** Simple DEL isn't safe. Short TTL allows duplicate reads even with owner compare; durable dedup separately needed.
**Fin tverify.** [P15-background-performance-sync.md](docs/learning/P15-background-performance-sync.md).
**Jarrab bo7dek.** Implement mock time map and verify old owner release is no-op.

### Owned snapshot and bounded read

**Source directe.** [src/marketing_ai/application/campaigns/sync_performance.py:99–156](src/marketing_ai/application/campaigns/sync_performance.py#L99).

~~~python
    async def execute(
        self, *, seller_id: UUID, campaign_id: UUID, bucket: datetime, now: datetime
    ) -> str:
        validate_sync_window(
            seller_id=seller_id,
            campaign_id=campaign_id,
            bucket=bucket,
            now=now,
            interval_minutes=self.interval_minutes,
            backfill_max_days=self.backfill_max_days,
        )
        bucket, now = bucket.astimezone(UTC), now.astimezone(UTC)
        target = await self.repository.get_target(seller_id=seller_id, campaign_id=campaign_id)
        if target is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        if await self.repository.exists(
            seller_id=seller_id, campaign_id=campaign_id, bucket=bucket
        ):
            return "duplicate"
        async with self.coordination.lease(target=target, bucket=bucket) as acquired:
            if not acquired:
                raise ApplicationError(ErrorCode.STATE_CONFLICT)
            # Check again after acquiring the lease; DB uniqueness remains the final guard.
            if await self.repository.exists(
                seller_id=seller_id, campaign_id=campaign_id, bucket=bucket
            ):
                return "duplicate"
            await self.coordination.check_rate(target=target, now=now)
            insights = await self.reader.read(target=target, bucket=bucket, now=now)
            if (
                not isinstance(insights, MetaCampaignInsights)
                or insights.external_account_id != target.external_account_id
                or insights.external_campaign_id != target.external_campaign_id
                or insights.date_start != bucket.date()
                or insights.date_end != bucket.date()
                or any(
                    type(value) is not int
                    or not 0 <= value < (1 << 63)  # PostgreSQL BIGINT storage range.
                    for value in (insights.spend_centimes, insights.impressions, insights.clicks)
                )
                or any(
                    value is not None and (type(value) is not int or not 0 <= value < (1 << 63))
                    for value in (insights.purchase_value_centimes, insights.purchases)
                )
                or (
                    insights.reporting_timezone is not None
                    and (
                        not isinstance(insights.reporting_timezone, str)
                        or not insights.reporting_timezone.strip()
                        or len(insights.reporting_timezone) > 64
                    )
                )
            ):
                raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
            created = await self.repository.store(
                target=target, bucket=bucket, observed_at=now, insights=insights
            )
            return "created" if created else "duplicate"
~~~

**Chno katakhod w katrje3.** Seller/campaign/time/window → observation or skip/failure.
**Tbe3 l-blocs b tartib.** Validate window/bucket, reload scope, lease, durable existence, quota, read, store observation.
**F runtime w memory.** Redis gate ephemeral. Unique SQL key and scoped writer guard persisted duplicates. Reporting date isn't observation bucket.
**Trace b data synthétique.** Spend 100 then 130 one day = latest 130 under compatible view, not total 230.
**L-failure li khassek t9der tfesser.** No exactly-once Meta read. Missing link means queued ID doesn't authorize facts. Never sum cumulative captures.
**Fin tverify.** [P15-background-performance-sync.md](docs/learning/P15-background-performance-sync.md).
**Jarrab bo7dek.** Simulate same bucket redelivery and later bucket update; predict analytics.

### Worker resource composition

**Source directe.** [src/marketing_ai/workers/campaign_sync.py:111–189](src/marketing_ai/workers/campaign_sync.py#L111).

~~~python
async def run_campaign_sync(
    settings: Settings, *, seller_id: UUID, campaign_id: UUID, bucket: datetime, now: datetime
) -> str:
    validate_sync_window(
        seller_id=seller_id,
        campaign_id=campaign_id,
        bucket=bucket,
        now=now,
        interval_minutes=settings.PERFORMANCE_SYNC_INTERVAL_MINUTES,
        backfill_max_days=settings.SYNC_BACKFILL_MAX_DAYS,
    )
    bucket, now = bucket.astimezone(UTC), now.astimezone(UTC)
    redis = create_redis_client(settings)
    database = Database(settings)
    try:
        async with database.session() as session:
            repository = CampaignPerformanceRepository(session)
            # Reject foreign/missing resources before resolving protected credentials.
            if await repository.get_target(seller_id=seller_id, campaign_id=campaign_id) is None:
                raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
            if await repository.exists(seller_id=seller_id, campaign_id=campaign_id, bucket=bucket):
                await sync_commerce_observation(
                    settings,
                    session=session,
                    seller_id=seller_id,
                    campaign_id=campaign_id,
                    bucket=bucket,
                    now=now,
                )
                return "duplicate"
            resolver = load_credential_resolver(settings)
            assert settings.REDIS_LOCK_TTL_SECONDS is not None
            assert settings.META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE is not None
            assert settings.META_MCP_BASE_URL is not None
            async with httpx2.AsyncClient() as http:
                # Zero transport retries: every task retry passes the Redis rate budget again.
                gateway = MetaMcpGateway(
                    MetaMcpClient(
                        config=MetaReadClientConfig(
                            settings.META_MCP_BASE_URL, settings.META_WRITE_TIMEOUT_SECONDS, 0
                        ),
                        http_client=http,
                        credential_resolver=resolver,
                    )
                )
                service = SyncCampaignPerformance(
                    repository=repository,
                    reader=ConnectedPerformanceReader(MetaConnectionRepository(session), gateway),
                    coordination=RedisSyncCoordination(
                        client=redis,
                        lock_ttl_seconds=settings.REDIS_LOCK_TTL_SECONDS,
                        requests_per_minute=settings.META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE,
                        buffer_pct=settings.META_API_RATE_LIMIT_BUFFER_PCT,
                    ),
                    interval_minutes=settings.PERFORMANCE_SYNC_INTERVAL_MINUTES,
                    backfill_max_days=settings.SYNC_BACKFILL_MAX_DAYS,
                )
                result = await service.execute(
                    seller_id=seller_id, campaign_id=campaign_id, bucket=bucket, now=now
                )
                await session.commit()
                # Meta is already durable if Orders fails. Retry skips the Meta read
                # and resumes commerce collection with the same original bucket.
                await sync_commerce_observation(
                    settings,
                    session=session,
                    seller_id=seller_id,
                    campaign_id=campaign_id,
                    bucket=bucket,
                    now=now,
                )
                return result
    except SQLAlchemyError:
        raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
    finally:
        try:
            await redis.aclose()
        finally:
            await database.close()
~~~

**Chno katakhod w katrje3.** Worker config, scoped IDs/time plus collaborators → sync outcome.
**Tbe3 l-blocs b tartib.** Build scoped DB and Redis, compose provider reads and optional commerce; cancel/close resources under worker lifetime.
**F runtime w memory.** Separate process/async runner from API. Configure independent DB pool and session, no credentials in job payload.
**Trace b data synthétique.** A disconnected account since scheduling fails current target reload. No fake snapshot when provider unavailable.
**L-failure li khassek t9der tfesser.** Don't assume job queued implies worker/SQL stamp finished. Redis lease and read backoff distinguish dependencies.
**Fin tverify.** [P15-background-performance-sync.md](docs/learning/P15-background-performance-sync.md).
**Jarrab bo7dek.** Build fake job that reloads target after old account became revoked.

### Stale scanner exists independently of schedule

**Source directe.** [src/marketing_ai/workers/reconciliation.py:114–148](src/marketing_ai/workers/reconciliation.py#L114).

~~~python
async def reconcile_stale_executions(
    *,
    scanner: StaleExecutionScanner,
    service: ReconciliationService,
    commit: Callable[[], Awaitable[None]],
    now: datetime,
    stale_after_minutes: int,
    limit: int,
    max_safe_retries: int,
    timeout_seconds: int,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    jitter: Callable[[], float] = random.random,
    clock: Callable[[], datetime] = utc_now,
) -> tuple[ReconciliationResult, ...]:
    """Scan a caller-bounded batch; P15 owns periodic Celery scheduling."""
    candidates = await scanner.list_stale(
        now=now, stale_after_minutes=stale_after_minutes, limit=limit
    )
    results: list[ReconciliationResult] = []
    for candidate in candidates:
        results.append(
            await reconcile_execution(
                service=service,
                commit=commit,
                seller_id=candidate.seller_id,
                execution_id=candidate.execution_id,
                now=now,
                max_safe_retries=max_safe_retries,
                timeout_seconds=timeout_seconds,
                sleep=sleep,
                jitter=jitter,
                clock=clock,
            )
        )
    return tuple(results)
~~~

**Chno katakhod w katrje3.** Scanner and recovery service/limits → bounded observation results.
**Tbe3 l-blocs b tartib.** Find stale executing rows then scoped reconcile selected, integration port encapsulates backoff/eligibility.
**F runtime w memory.** Helper only runs when invoked; source doesn't wire it into periodic Beat.
**Trace b data synthétique.** Row can be resolved by another actor after list call; later scoped state must be reread.
**L-failure li khassek t9der tfesser.** Do not describe periodic job as implemented. Verify actual schedule and concurrent dedup in later isolated test.
**Fin tverify.** [test_reconciliation.py](tests/integration/campaigns/test_reconciliation.py).
**Jarrab bo7dek.** Design a fake scan where first candidate becomes terminal before execute.

<a id="walk-12"></a>

## Walk 12. Analytics projections w recognized revenue

Do not sum repeated observations for same reporting date. Scope and attribution alignment cause unavailable metrics; measured zero still valid fact. Capture calculation and assumption version, distinguish provenance.

Katqra observation day D spend 100 t1 and 130 t2. F selected projection t2 ba9a total 130, not extra 130. Orders revision R2 returned money higher, same cohort recognized revenue lower, earlier R1 ma tzidouch f sum. Ila l-delivery assumption stored 35 MAD for that snapshot, conversion exact 3,500 centimes. L-metric missing wla incompatible katb9a unavailable, even if Meta numerator readable. Tbe3 MetricOut schema 9bel ma ta3mel chart.

### Reject incompatible commerce source data

**Source directe.** [src/marketing_ai/application/analytics/commerce.py:78–148](src/marketing_ai/application/analytics/commerce.py#L78).

~~~python
def validate_batch(
    batch: CommerceBatch,
    *,
    campaign: AnalyticsCampaign,
    window: AnalyticsWindow,
    now: datetime,
    attribution_window_days: int,
) -> None:
    if not isinstance(batch, CommerceBatch) or (
        batch.seller_id,
        batch.campaign_id,
        batch.product_id,
        batch.external_campaign_id,
    ) != (
        campaign.seller_id,
        campaign.campaign_id,
        campaign.product_id,
        campaign.external_campaign_id,
    ):
        raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
    if (
        batch.window != window
        or not isinstance(batch.observed_at, datetime)
        or batch.observed_at.tzinfo is None
        or batch.observed_at.utcoffset() is None
        or batch.observed_at > now
        or type(batch.attribution_window_days) is not int
        or batch.attribution_window_days != attribution_window_days
        or not isinstance(batch.source_version, str)
        or not batch.source_version.strip()
        or len(batch.source_version) > 128
        or batch.currency != "MAD"
        or (
            batch.attribution_rule_version is not None
            and (
                not isinstance(batch.attribution_rule_version, str)
                or not batch.attribution_rule_version.strip()
                or len(batch.attribution_rule_version) > 128
            )
        )
    ):
        raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
    if (
        not isinstance(batch.days, tuple)
        or any(not isinstance(day, CommerceDay) for day in batch.days)
        or len(batch.days) != len(window.dates())
        or {day.cohort_date for day in batch.days} != set(window.dates())
    ):
        raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
    if batch.attribution_rule_version is None and any(
        any(
            getattr(day, name) is not None
            for name in (
                "placed",
                "confirmed",
                "shipped",
                "delivered",
                "cancelled",
                "returned",
                "pending",
                "confirmation_eligible",
                "delivery_attempted",
                "delivered_revenue_centimes",
                "returned_revenue_centimes",
                "cogs_centimes",
            )
        )
        or day.complete
        for day in batch.days
    ):
        raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
~~~

**Chno katakhod w katrje3.** Batch and campaign/time context → validated normalized batch or typed error.
**Tbe3 l-blocs b tartib.** Check seller/campaign/product, attribution and reporting boundaries, source/provenance and cohort days consistency. Reject malformed or conflicting money/revision facts per domain.
**F runtime w memory.** Validation operates on snapshot objects, not original order rows. Data may be authoritatively absent, distinguished from invalid payload.
**Trace b data synthétique.** Same campaign ID for another seller is not trustworthy. An incomplete cohort cannot supply missing delivered money as zero.
**L-failure li khassek t9der tfesser.** Avoid passing customer detail just to improve matching. Require explicit attribution contract; local constants cannot resolve competing real channels.
**Fin tverify.** [test_orders_analytics_contract.py](tests/contract/internal/test_orders_analytics_contract.py).
**Jarrab bo7dek.** Design fake batch with contradictory period and stable synthetic UUIDs, assert typed failure.

### Recombine compatible performance and commerce facts

**Source directe.** [src/marketing_ai/application/analytics/metrics.py:168–277](src/marketing_ai/application/analytics/metrics.py#L168).

~~~python
def summarize(
    campaign: AnalyticsCampaign,
    evidence: AnalyticsEvidence,
    window: AnalyticsWindow,
    minimum_rate_sample: int,
) -> AnalyticsSummary:
    dates = set(window.dates())
    performance = tuple(
        row
        for row in evidence.performance
        if row.campaign_id == campaign.campaign_id and row.reporting_date in dates
    )
    commerce = tuple(
        row
        for row in evidence.commerce
        if row.campaign_id == campaign.campaign_id and row.facts.cohort_date in dates
    )
    performance_complete = {row.reporting_date for row in performance} == dates and len(
        performance
    ) == len(dates)
    commerce_coverage = {row.facts.cohort_date for row in commerce} == dates and len(
        commerce
    ) == len(dates)
    rules = {(row.attribution_rule_version, row.attribution_window_days) for row in commerce}
    commerce_reason = (
        MetricReason.ATTRIBUTION_UNAVAILABLE
        if not commerce or any(not row.attribution_rule_version for row in commerce)
        else MetricReason.INCOMPATIBLE_ATTRIBUTION
        if len(rules) > 1
        else MetricReason.CURRENCY_MISMATCH
        if any(row.currency != "MAD" for row in commerce)
        else MetricReason.MISSING_COMMERCE
        if not commerce_coverage
        else None
    )
    spend = (
        sum_known(tuple(row.spend_centimes for row in performance))
        if performance_complete
        else None
    )
    purchase_value = (
        sum_known(tuple(row.purchase_value_centimes for row in performance))
        if performance_complete
        else None
    )
    usable = commerce_reason is None
    count_fields = (
        "placed",
        "confirmed",
        "shipped",
        "delivered",
        "cancelled",
        "returned",
        "pending",
        "confirmation_eligible",
        "delivery_attempted",
    )
    counts = {
        name: sum_known(tuple(getattr(row.facts, name) for row in commerce)) if usable else None
        for name in count_fields
    }
    return AnalyticsSummary(
        campaign.campaign_id,
        campaign.product_id,
        window,
        spend,
        sum_known(tuple(row.impressions for row in performance)) if performance_complete else None,
        sum_known(tuple(row.clicks for row in performance)) if performance_complete else None,
        sum_known(tuple(row.purchases for row in performance)) if performance_complete else None,
        counts,
        calculate_profitability(
            spend_centimes=spend,
            meta_purchase_value_centimes=purchase_value,
            commerce=tuple(
                CommerceEvidence(row.facts, row.delivery_cost_per_order_centimes)
                for row in commerce
            ),
            minimum_rate_sample=minimum_rate_sample,
            commerce_reason=commerce_reason,
            spend_alignment_available=all(row.reporting_timezone == "UTC" for row in performance),
        ),
        len(performance),
        len(commerce),
        performance_complete,
        commerce_coverage and usable and all(row.facts.complete for row in commerce),
        not performance_complete
        or not commerce_coverage
        or not usable
        or any(
            not row.facts.complete or row.facts.pending is None or row.facts.pending > 0
            for row in commerce
        )
        or any(row.reporting_timezone != "UTC" for row in performance)
        or any(
            row.observed_at
            < datetime.combine(row.reporting_date + timedelta(days=1), time.min, UTC)
            for row in performance
        ),
        max((row.observed_at for row in performance), default=None),
        max((row.observed_at for row in commerce), default=None),
        tuple(
            sorted(
                {row.attribution_rule_version for row in commerce if row.attribution_rule_version}
            )
        ),
        tuple(sorted({row.source_version for row in commerce})),
        tuple(sorted({row.configuration_version for row in commerce})),
        tuple(sorted({row.reporting_timezone for row in performance if row.reporting_timezone})),
        bool(performance) and all(row.reporting_timezone == "UTC" for row in performance),
    )
~~~

**Chno katakhod w katrje3.** Owned campaign, half-open window, observations and settings → AnalyticsSummary.
**Tbe3 l-blocs b tartib.** Determine coverage and alignment, construct ordered performance totals and commerce evidence, calculate availability/reason and provenance, project result fields.
**F runtime w memory.** Group compatible observations by day/revision in repository before aggregation. Runtime memory grows with selected sources, not raw orders.
**Trace b data synthétique.** Provider values complete but no attributable Orders evidence. Show informational Meta metric, delivered profitability unavailable. Missing factual zero not synthesized.
**L-failure li khassek t9der tfesser.** Never average ROAS or sum repeated cumulative pulls. Distinguish missing/estimated/available. Use caller filters and current source alignment explicitly.
**Fin tverify.** [test_analytics.py](tests/api/test_analytics.py).
**Jarrab bo7dek.** Work two days with day 2 missing spend, predict available commerce counts and unavailable combined metrics.

### Choose latest meaningful observation

**Source directe.** [src/marketing_ai/infrastructure/database/repositories/analytics.py:95–198](src/marketing_ai/infrastructure/database/repositories/analytics.py#L95).

~~~python
    async def load_observations(
        self,
        *,
        seller_id: UUID,
        campaigns: tuple[AnalyticsCampaign, ...],
        window: AnalyticsWindow,
        now: datetime,
    ) -> AnalyticsEvidence:
        if any(row.seller_id != seller_id for row in campaigns):
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        bindings = [
            (row.campaign_id, row.external_account_id, row.external_campaign_id)
            for row in campaigns
            if row.external_campaign_id
        ]
        if not bindings:
            return AnalyticsEvidence((), ())
        performance_query = (
            select(Performance)
            .where(
                Performance.seller_id == seller_id,
                tuple_(
                    Performance.campaign_id,
                    Performance.external_account_id,
                    Performance.external_campaign_id,
                ).in_(bindings),
                Performance.date_start >= window.date_start,
                Performance.date_start < window.date_end,
                Performance.date_start == Performance.date_end,
                Performance.observed_at <= now,
            )
            .distinct(Performance.campaign_id, Performance.date_start)
            .order_by(
                Performance.campaign_id,
                Performance.date_start,
                Performance.observed_at.desc(),
                Performance.time_bucket.desc(),
                Performance.snapshot_id.desc(),
            )
        )
        performance = tuple(
            PerformanceObservation(
                row.campaign_id,
                row.date_start,
                row.observed_at,
                row.spend_centimes,
                row.impressions,
                row.clicks,
                row.purchase_value_centimes,
                row.purchases,
                row.reporting_timezone,
            )
            for row in (await self.session.scalars(performance_query)).all()
        )
        commerce_query = (
            select(Commerce)
            .where(
                Commerce.seller_id == seller_id,
                tuple_(Commerce.campaign_id, Commerce.external_campaign_id).in_(
                    [(row[0], row[2]) for row in bindings]
                ),
                Commerce.cohort_date >= window.date_start,
                Commerce.cohort_date < window.date_end,
                Commerce.observed_at <= now,
            )
            .distinct(Commerce.campaign_id, Commerce.cohort_date)
            .order_by(
                Commerce.campaign_id,
                Commerce.cohort_date,
                Commerce.observed_at.desc(),
                Commerce.time_bucket.desc(),
                Commerce.snapshot_id.desc(),
            )
        )
        commerce = tuple(
            CommerceObservation(
                row.campaign_id,
                CommerceDay(
                    row.cohort_date,
                    row.placed,
                    row.confirmed,
                    row.shipped,
                    row.delivered,
                    row.cancelled,
                    row.returned,
                    row.pending,
                    row.confirmation_eligible,
                    row.delivery_attempted,
                    row.delivered_revenue_centimes,
                    row.returned_revenue_centimes,
                    row.cogs_centimes,
                    row.complete,
                ),
                row.observed_at,
                row.currency,
                row.attribution_rule_version,
                row.attribution_window_days,
                row.source_version,
                row.configuration_version,
                row.delivery_cost_per_order_centimes,
            )
            for row in (await self.session.scalars(commerce_query)).all()
        )
        return AnalyticsEvidence(performance, commerce)
~~~

**Chno katakhod w katrje3.** Scoped owned campaign and range → AnalyticsEvidence with normalized observations.
**Tbe3 l-blocs b tartib.** Read performance and commerce scoped rows, select current candidate windows/revisions via deterministic ordering and compatibility rules, return observations grouped for application summarizer.
**F runtime w memory.** SQL reads may use index with seller/campaign/time keys; repository avoids treating bucket captures as spend increments. Test query plan separately.
**Trace b data synthétique.** Two reporting-day observations 100 and 130 coexist: later eligible 130 authoritative for day. Late authoritative Orders revision can alter contribution.
**L-failure li khassek t9der tfesser.** Don't arbitrarily select by insert order alone. Balance database grouping versus Python materialization with requirement evidence and measured volume.
**Fin tverify.** [test_snapshot_repository.py](tests/integration/analytics/test_snapshot_repository.py).
**Jarrab bo7dek.** Feed out-of-order synthetic observations and state which records get chosen, with two same-day captures.

### Exact centimes, ratios and unavailable evidence

**Source directe.** [src/marketing_ai/domain/advertising/analytics.py:139–302](src/marketing_ai/domain/advertising/analytics.py#L139).

~~~python
def calculate_profitability(
    *,
    spend_centimes: int | None,
    meta_purchase_value_centimes: int | None,
    commerce: tuple[CommerceEvidence, ...],
    minimum_rate_sample: int,
    commerce_reason: MetricReason | None = None,
    spend_alignment_available: bool = True,
) -> ProfitabilityMetrics:
    if type(minimum_rate_sample) is not int or minimum_rate_sample <= 0:
        raise ValueError("Rate confidence must be configured")
    for value in (spend_centimes, meta_purchase_value_centimes):
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError("Observed money requires nonnegative integer centimes")
    if any(
        type(item.delivery_cost_per_order_centimes) is not int
        or item.delivery_cost_per_order_centimes < 0
        for item in commerce
    ):
        raise ValueError("Delivery assumptions require nonnegative integer centimes")
    meta_roas = ratio(
        meta_purchase_value_centimes,
        spend_centimes,
        unit="ratio",
        missing=MetricReason.META_VALUE_UNAVAILABLE
        if meta_purchase_value_centimes is None
        else MetricReason.MISSING_PERFORMANCE,
        zero=MetricReason.ZERO_AD_SPEND,
    )
    reason = commerce_reason or (MetricReason.MISSING_COMMERCE if not commerce else None)
    if reason:
        return ProfitabilityMetrics(
            meta_roas,
            unavailable("ratio", reason),
            unavailable("centimes_per_order", reason),
            unavailable("percent", reason),
            unavailable("percent", reason),
            unavailable("centimes", reason),
            unavailable("centimes", reason),
            unavailable("centimes", reason),
            unavailable("centimes", reason),
            unavailable("ratio", reason),
        )
    facts = tuple(item.facts for item in commerce)
    delivered = sum_known(tuple(day.delivered for day in facts))
    gross = sum_known(tuple(day.delivered_revenue_centimes for day in facts))
    reversals = sum_known(tuple(day.returned_revenue_centimes for day in facts))
    net = None if gross is None or reversals is None else gross - reversals
    cogs = sum_known(tuple(day.cogs_centimes for day in facts))
    delivery = sum_known(
        tuple(
            None
            if item.facts.delivered is None
            else item.facts.delivered * item.delivery_cost_per_order_centimes
            for item in commerce
        )
    )
    # Per-cohort inconsistencies must not cancel out against another cohort's revenue.
    inconsistent = any(
        day.delivered_revenue_centimes is not None
        and day.returned_revenue_centimes is not None
        and day.returned_revenue_centimes > day.delivered_revenue_centimes
        for day in facts
    )
    financial_reason = (
        MetricReason.INCONSISTENT_ACCOUNTING
        if inconsistent
        else MetricReason.MISSING_REVENUE
        if net is None
        else None
    )
    net_metric = (
        unavailable("centimes", financial_reason) if financial_reason else Metric(net, "centimes")
    )
    delivered_roas = (
        unavailable("ratio", financial_reason or MetricReason.PERIOD_ALIGNMENT_UNAVAILABLE)
        if financial_reason or not spend_alignment_available
        else ratio(
            net,
            spend_centimes,
            unit="ratio",
            missing=MetricReason.MISSING_PERFORMANCE,
            zero=MetricReason.ZERO_AD_SPEND,
        )
    )
    cpd = ratio(
        spend_centimes,
        delivered,
        unit="centimes_per_order",
        missing=MetricReason.MISSING_PERFORMANCE
        if spend_centimes is None
        else MetricReason.MISSING_COMMERCE,
        zero=MetricReason.NO_DELIVERED_ORDERS,
    )
    if not spend_alignment_available:
        cpd = unavailable("centimes_per_order", MetricReason.PERIOD_ALIGNMENT_UNAVAILABLE)
    delivery_metric = (
        unavailable("centimes", MetricReason.MISSING_COMMERCE)
        if delivery is None
        else Metric(delivery, "centimes", MetricStatus.ESTIMATED)
    )
    cogs_metric = (
        unavailable("centimes", MetricReason.MISSING_COGS)
        if cogs is None
        else Metric(cogs, "centimes")
    )
    contribution_reason = (
        financial_reason
        or (MetricReason.PERIOD_ALIGNMENT_UNAVAILABLE if not spend_alignment_available else None)
        or (
            MetricReason.MISSING_COGS
            if cogs is None
            else MetricReason.MISSING_COMMERCE
            if delivery is None
            else MetricReason.MISSING_PERFORMANCE
            if spend_centimes is None
            else None
        )
    )
    if contribution_reason:
        contribution = unavailable("centimes", contribution_reason)
    else:
        assert (
            net is not None
            and spend_centimes is not None
            and delivery is not None
            and cogs is not None
        )
        contribution = Metric(
            net - spend_centimes - delivery - cogs, "centimes", MetricStatus.ESTIMATED
        )
    if financial_reason or cogs is None or delivery is None:
        breakeven = unavailable(
            "ratio",
            financial_reason
            or (MetricReason.MISSING_COGS if cogs is None else MetricReason.MISSING_COMMERCE),
        )
    elif net is None or net <= 0 or net - cogs - delivery <= 0:
        breakeven = unavailable("ratio", MetricReason.NOT_VIABLE)
    else:
        breakeven = Metric(Fraction(net, net - cogs - delivery), "ratio", MetricStatus.ESTIMATED)

    def rate(count: tuple[int | None, ...], denominator: tuple[int | None, ...]) -> Metric:
        numerator, sample = sum_known(count), sum_known(denominator)
        if numerator is None or sample is None:
            return unavailable("percent", MetricReason.MISSING_DENOMINATOR)
        if sample < minimum_rate_sample:
            return unavailable("percent", MetricReason.INSUFFICIENT_DATA)
        return Metric(Fraction(numerator * 100, sample), "percent")

    return ProfitabilityMetrics(
        meta_roas,
        delivered_roas,
        cpd,
        rate(
            tuple(day.cancelled for day in facts), tuple(day.confirmation_eligible for day in facts)
        ),
        rate(tuple(day.returned for day in facts), tuple(day.delivery_attempted for day in facts)),
        net_metric,
        delivery_metric,
        cogs_metric,
        contribution,
        breakeven,
    )
~~~

**Chno katakhod w katrje3.** Spend/provider numerator, tuple of CommerceEvidence, confidence/settings → typed ProfitabilityMetrics.
**Tbe3 l-blocs b tartib.** Validate integer inputs/assumptions, parse Meta ratio separately, sum known gross/reversals/delivery/COGS, validate per-cohort invariants, form actual ratios and labels with zero-denominator reasons.
**F runtime w memory.** Integers survive arithmetic exact, ratios use exact intermediate types checked at serialization. A None input propagates meaningful missing evidence rather than false zero.
**Trace b data synthétique.** Gross 40,000, returns 2,000, 2 delivered at 3,500, COGS 16,000 and spend 6,000. Net 38,000, costs 29,000, contribution 9,000. ROAS net/spend can repeat.
**L-failure li khassek t9der tfesser.** Delivery assumption captured per cohort; inconsistent reversal greater than gross invalid before combining. CPA only when delivered denominator known and nonzero.
**Fin tverify.** [test_profitability.py](tests/unit/analytics/test_profitability.py).
**Jarrab bo7dek.** Calculate a second cohort with missing costs and zero spend and verify why contribution and ratio differ.

### Serialize availability and exact units

**Source directe.** [src/marketing_ai/api/schemas/analytics.py:41–50](src/marketing_ai/api/schemas/analytics.py#L41).

~~~python
def metric_output(metric: Metric) -> MetricOut:
    rational = metric.value if isinstance(metric.value, Fraction) else None
    return MetricOut(
        value=display_ratio(rational) if rational is not None else metric.value,
        unit=metric.unit,
        status=metric.status,
        reason=metric.reason,
        numerator=None if rational is None else rational.numerator,
        denominator=None if rational is None else rational.denominator,
    )
~~~

**Chno katakhod w katrje3.** Domain Metric → MetricOut based on units/value/status/reason.
**Tbe3 l-blocs b tartib.** Normalize internal ratio and formatting contract separately from money integer. Null stays null; retain reason and exact display semantics as provided by schema.
**F runtime w memory.** Serialization allocates JSON-compatible representation; TypeScript consumers parse tagged schema and must not coerce null to zero.
**Trace b data synthétique.** When available amount is 0, API includes 0. When no observation, null with reason. Combining both in same truthiness condition is bug.
**L-failure li khassek t9der tfesser.** Display rounding doesn't feed storage amount. Contract tests should check shape and semantic values, not just type signatures.
**Fin tverify.** [test_analytics.py](tests/api/test_analytics.py).
**Jarrab bo7dek.** Write sample output for each status and a formatter guard preserving explicit zero.

<a id="walk-13"></a>

## Walk 13. Diagnosis, semantic grounding w reservations

Reserve feature-specific metered allowance before provider. Preserve ambiguity on cancellation. Grounding validates known evidence references, no autonomous application of advice.

F diagnosis, reserve + commit 9bel generation. Imagine model uses 12 units charge w source fingerprint tbdel whilst inference. T9der trefed advice w ba9i tsettli usage. D03 issue f generation separate because rejected graph ma kaypersistich durable attempts. Evidence reference correct name may still be paired b value makaynch f fact set. Grounding checks compare source exactness and accepted scope, no proof causal truth from fluent formal copy.

### Reserve before analyzing then settle

**Source directe.** [src/marketing_ai/application/recommendations/analyze_campaign.py:53–172](src/marketing_ai/application/recommendations/analyze_campaign.py#L53).

~~~python
    async def execute(
        self,
        *,
        seller_id: UUID,
        actor_id: UUID,
        campaign_id: UUID,
        window: AnalyticsWindow,
        idempotency_key: str,
        now: datetime,
    ) -> tuple[AnalysisRun, bool]:
        if (
            not all(isinstance(value, UUID) for value in (seller_id, actor_id, campaign_id))
            or not isinstance(idempotency_key, str)
            or not idempotency_key.strip()
            or len(idempotency_key) > 255
            or now.tzinfo is None
        ):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        window.validate(self.window_limits, now)
        facts = await self.repository.campaign_facts(seller_id=seller_id, campaign_id=campaign_id)
        if facts is None or facts.seller_id != seller_id or facts.campaign_id != campaign_id:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        digest = sha256(
            json.dumps(
                {
                    "campaign_id": str(campaign_id),
                    "date_start": str(window.date_start),
                    "date_end": str(window.date_end),
                    "prompt_version": PROMPT_VERSION,
                },
                sort_keys=True,
            ).encode()
        ).hexdigest()
        existing = await self.repository.by_key(seller_id=seller_id, key=idempotency_key)
        if existing is not None:
            replayed = self.replay(existing, digest, now)
            logger.info("campaign_analysis_replayed")
            return replayed, False
        context = await self.context.load(
            seller_id=seller_id, campaign_id=campaign_id, window=window, now=now
        )
        if context.campaign.seller_id != seller_id or context.campaign.campaign_id != campaign_id:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        run, created = await self.repository.reserve(
            seller_id=seller_id,
            campaign_id=campaign_id,
            actor_id=actor_id,
            key=idempotency_key,
            digest=digest,
            evidence_digest=context.digest(),
            evidence_snapshot={
                "date_start": context.date_start,
                "date_end": context.date_end,
                "as_of": context.as_of.isoformat(),
                "evidence": list(context.canonical_evidence()),
                "provenance": list(context.provenance),
            },
            now=now,
            limits=self.limits,
            prompt_version=PROMPT_VERSION,
        )
        await self.transaction.commit()  # Reserve before any model call, releasing SQL locks.
        if not created:
            return self.replay(run, digest, now), False
        logger.info("campaign_analysis_reserved")
        try:
            result = await self.graph.run(
                context, reserved_cost_centimes=run.reserved_cost_centimes
            )
            current = await self.repository.campaign_facts(
                seller_id=seller_id, campaign_id=campaign_id
            )
            failure = result.error_code
            if failure is None and result.diagnosis is None:
                failure = ErrorCode.INVALID_AI_OUTPUT
            if current is None or current.fingerprint != context.campaign.fingerprint:
                failure = ErrorCode.STATE_CONFLICT
            cost = run.reserved_cost_centimes if result.uncertain_cost else result.cost_centimes
            final = await self.repository.finish(
                run=run,
                diagnosis=result.diagnosis if failure is None else None,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                cost_centimes=cost,
                model_versions=result.model_versions,
                failure_code=None if failure is None else failure.value,
                cost_is_uncertain=result.uncertain_cost,
            )
            await self.transaction.commit()
            if failure is not None:
                logger.warning("campaign_analysis_failed")
                raise ApplicationError(failure)
            logger.info("campaign_analysis_complete")
            return final, True
        except ApplicationError:
            raise
        except BaseException as error:
            # Unknown/cancelled provider work conservatively retains its full reservation.
            await self.transaction.rollback()

            async def fail() -> None:
                await self.repository.finish(
                    run=run,
                    diagnosis=None,
                    input_tokens=0,
                    output_tokens=0,
                    cost_centimes=run.reserved_cost_centimes,
                    model_versions=(),
                    failure_code=ErrorCode.DEPENDENCY_UNAVAILABLE.value,
                    cost_is_uncertain=True,
                )
                await self.transaction.commit()

            await asyncio.shield(fail())
            logger.warning(
                "campaign_analysis_cancelled"
                if isinstance(error, asyncio.CancelledError)
                else "campaign_analysis_failed"
            )
            raise
~~~

**Chno katakhod w katrje3.** Actor/scope/campaign/window/key/time → AnalysisRun and fresh/replayed flag.
**Tbe3 l-blocs b tartib.** Validate identity/time/window, use scoped facts and stable digest, replay if prior, load evidence and reserve/commit. Graph runs outside reservation lock. Check current fingerprint; finish usage/result and commit; cancellation path conservatively settles uncertainty.
**F runtime w memory.** SQL transaction boundaries separate short admission and slow calls. Crash after reserve can leave durable allowance and in-progress state. Invocation holds context objects across awaits.
**Trace b data synthétique.** Fake reserve 40 cents; valid model uses 12 cents, campaign changes before final save: no valid advice, usage effect still considered. Unknown cost retains allowance.
**L-failure li khassek t9der tfesser.** D02/D03 generation path does not inherit this feature reservation. Do not settle uncertain usage as zero. Safe ledger and stale reservation policy need design.
**Fin tverify.** [test_campaign_analysis_eval.py](tests/ai_evals/test_campaign_analysis_eval.py).
**Jarrab bo7dek.** Trace what durable rows show at 4 points including provider error and final commit failure.

### Seller-scoped advisory coordination

**Source directe.** [src/marketing_ai/infrastructure/database/repositories/recommendations.py:137–230](src/marketing_ai/infrastructure/database/repositories/recommendations.py#L137).

~~~python
    async def reserve(
        self,
        *,
        seller_id: UUID,
        campaign_id: UUID,
        actor_id: UUID,
        key: str,
        digest: str,
        evidence_digest: str,
        evidence_snapshot: dict[str, object],
        now: datetime,
        limits: AnalysisLimits,
        prompt_version: str,
    ) -> tuple[AnalysisRun, bool]:
        lock = int.from_bytes(
            sha256(b"p17-analysis:" + seller_id.bytes).digest()[:8], "big", signed=True
        )
        await self.session.execute(select(func.pg_advisory_xact_lock(lock)))
        existing = await self.by_key(seller_id=seller_id, key=key)
        if existing is not None:
            return existing, False
        if await self.campaign_facts(seller_id=seller_id, campaign_id=campaign_id) is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        start = datetime.combine(now.astimezone(UTC).date(), time.min, UTC)
        end = start + timedelta(days=1)
        count, cost = (
            await self.session.execute(
                select(
                    func.count(),
                    func.coalesce(
                        func.sum(
                            case(
                                (
                                    Recommendation.status == "RUNNING",
                                    Recommendation.reserved_cost_centimes,
                                ),
                                else_=Recommendation.cost_centimes,
                            )
                        ),
                        0,
                    ),
                ).where(
                    Recommendation.seller_id == seller_id,
                    Recommendation.requested_at >= start,
                    Recommendation.requested_at < end,
                )
            )
        ).one()
        # Include already-persisted P10 usage; this does not rewrite its legacy
        # reservation behavior or assert a hard provider billing guarantee.
        proposal_count, proposal_cost = (
            await self.session.execute(
                select(
                    func.count(), func.coalesce(func.sum(Draft.ai_estimated_cost_centimes), 0)
                ).where(
                    Draft.seller_id == seller_id,
                    Draft.ai_generated_at >= start,
                    Draft.ai_generated_at < end,
                )
            )
        ).one()
        # PostgreSQL SUM(bigint) returns NUMERIC. Convert the exact integral
        # totals before arithmetic so Decimal context cannot round money and
        # newly reserved records retain the integer-centime contract.
        count, cost = int(count), int(cost)
        proposal_count, proposal_cost = int(proposal_count), int(proposal_cost)
        if count + proposal_count >= limits.maximum_runs_per_day:
            raise ApplicationError(ErrorCode.RATE_LIMITED)
        remaining = limits.maximum_cost_centimes_per_day - cost - proposal_cost
        if remaining <= 0:
            raise ApplicationError(ErrorCode.AI_BUDGET_EXCEEDED)
        row = Recommendation(
            run_id=uuid4(),
            seller_id=seller_id,
            campaign_id=campaign_id,
            actor_id=actor_id,
            idempotency_key=key,
            request_digest=digest,
            evidence_digest=evidence_digest,
            evidence_snapshot=evidence_snapshot,
            status="RUNNING",
            requested_at=now,
            expires_at=now + timedelta(hours=limits.idempotency_ttl_hours),
            reserved_cost_centimes=remaining,
            prompt_version=prompt_version,
            cost_centimes=0,
            input_tokens=0,
            output_tokens=0,
            model_versions=[],
            cost_is_uncertain=False,
        )
        self.session.add(row)
        await self.session.flush()
        return record(row), True
~~~

**Chno katakhod w katrje3.** Verified owned campaign, keys/digests/evidence and limits → durable candidate plus created flag.
**Tbe3 l-blocs b tartib.** Use transaction advisory lock around quota/read/replay/insert and persist attempt allowance. Caller commits before model. Track known evidence/version.
**F runtime w memory.** PostgreSQL advisory locks protect code paths that agree on lock key. Held until commit, released on failure; unrelated paths can bypass unless common ledger.
**Trace b data synthétique.** A reserves then commits. B entering same lock sees updated reservations and might be denied. Direct proposal generator does not share this lock/total.
**L-failure li khassek t9der tfesser.** Never use advisory lock as proof no other feature races. Signed material and usage ownership separate. Deadlock risk if lock-order changes in multi-key design.
**Fin tverify.** [PRODUCTION_GAPS.md](docs/verification/PRODUCTION_GAPS.md).
**Jarrab bo7dek.** Create manual arithmetic overlap and verify a per-feature common-ledger counterexample.

### Rule-first diagnosis and limited repairs

**Source directe.** [src/marketing_ai/ai/graphs/campaign_analysis.py:77–157](src/marketing_ai/ai/graphs/campaign_analysis.py#L77).

~~~python
    async def run(
        self, context: DiagnosisContext, *, reserved_cost_centimes: int
    ) -> AnalysisGraphResult:
        initial_state: AnalysisState = {
            "attempt": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "cost_centimes": 0,
            "uncertain_cost": False,
            "model_versions": (),
            "reserved_cost_centimes": reserved_cost_centimes,
        }
        observed: dict[str, Any] = dict(initial_state)
        graph = StateGraph(AnalysisState)

        def load(state: AnalysisState) -> dict[str, Any]:
            return dict(state) | load_campaign_metrics(context, self.policy)

        async def analyze(state: AnalysisState) -> dict[str, Any]:
            result = dict(state) | await analyze_performance(
                dict(state),
                provider=self.provider,
                context=context,
                policy=self.policy,
                max_input_tokens=self.limits.max_input_tokens,
                max_output_tokens=self.limits.max_output_tokens,
                timeout_seconds=self.limits.request_timeout_seconds,
            )
            observed.update(result)
            return result

        def validate(state: AnalysisState) -> dict[str, Any]:
            try:
                diagnosis = CampaignDiagnosis.model_validate_json(state["raw_output"])
            except ValidationError, ValueError:
                safe_record(lambda: AI_INVALID.labels("analysis").inc())
                return dict(state) | {"error_code": ErrorCode.INVALID_AI_OUTPUT.value}
            if not validate_grounding(diagnosis, context, self.policy):
                return dict(state) | {"error_code": ErrorCode.AI_POLICY_REJECTED.value}
            return dict(state) | {"diagnosis": diagnosis, "error_code": None}

        graph.add_node("load_campaign_metrics", load)
        graph.add_node("analyze_performance", analyze)
        graph.add_node("validate_grounding", validate)
        graph.add_edge(START, "load_campaign_metrics")
        graph.add_conditional_edges(
            "load_campaign_metrics",
            lambda value: END if value.get("diagnosis") is not None else "analyze_performance",
        )
        graph.add_conditional_edges(
            "analyze_performance",
            lambda value: END if value.get("error_code") is not None else "validate_grounding",
        )
        graph.add_conditional_edges(
            "validate_grounding",
            lambda value: (
                "analyze_performance"
                if value.get("error_code") == ErrorCode.INVALID_AI_OUTPUT.value
                and value["attempt"] <= self.limits.max_structured_output_retries
                else END
            ),
        )
        try:
            result = await graph.compile().ainvoke(
                initial_state, {"recursion_limit": self.limits.max_steps}
            )
        except GraphRecursionError:
            result = observed | {
                "error_code": ErrorCode.INVALID_AI_OUTPUT.value,
                "uncertain_cost": True,
            }
        code = result.get("error_code")
        return AnalysisGraphResult(
            result.get("diagnosis"),
            None if code is None else ErrorCode(code),
            result["input_tokens"],
            result["output_tokens"],
            result["cost_centimes"],
            result["uncertain_cost"],
            tuple(result["model_versions"]),
        )
~~~

**Chno katakhod w katrje3.** Context plus reserved allowance → AnalysisGraphResult with diagnosis/error and usage.
**Tbe3 l-blocs b tartib.** Initialize state and capture usage; load metrics node may short-circuit deterministic insufficiency. Analyze node builds provider response; validate grounding node checks schema/evidence. Conditional retry bounded for invalid output, fatal policy stops.
**F runtime w memory.** Graph callbacks close over observed partial usage so typed failure can include cost; reserve pre-exists in SQL caller. No provider tool registry authority for actions.
**Trace b data synthétique.** Three insufficient days under configured threshold: deterministic advisory path when source supports no model. Fabricated evidence quote rejected despite syntactic schema.
**L-failure li khassek t9der tfesser.** Semantic hallucination differs from JSON parse error. Distinguish graph step caps, model timeout and per-attempt reservation remainder.
**Fin tverify.** [test_campaign_analysis_eval.py](tests/ai_evals/test_campaign_analysis_eval.py).
**Jarrab bo7dek.** Design state sequence with insufficient evidence and invalid-reference provider reply, compare cost/response.

### Constrain recommendation references to owned evidence

**Source directe.** [src/marketing_ai/ai/analysis_schemas.py:110–175](src/marketing_ai/ai/analysis_schemas.py#L110).

~~~python
def validate_grounding(
    diagnosis: CampaignDiagnosis, context: DiagnosisContext, policy: DiagnosisPolicy
) -> bool:
    signal = classify(context, policy)
    supplied = {item["id"]: item for item in context.canonical_evidence()}
    required = set(signal_evidence(signal))

    def grounded(items: list[EvidenceReference]) -> bool:
        identifiers = [item.id for item in items]
        return len(identifiers) == len(set(identifiers)) and all(
            item.model_dump(mode="json") == supplied.get(item.id) for item in items
        )

    if (
        signal is DiagnosisSignal.INSUFFICIENT_DATA
        or diagnosis.status != "READY"
        or diagnosis.signal is not signal
        or diagnosis.summary != SUMMARIES[signal]
        or diagnosis.confidence is not Confidence.MODERATE
        or diagnosis.caveats != caveats(context)
        or not grounded(diagnosis.evidence)
        or not required <= {item.id for item in diagnosis.evidence}
        or not diagnosis.recommendations
        or not diagnosis.likely_causes
    ):
        return False
    if any(
        cause.signal is not signal
        or cause.statement != CAUSES[signal]
        or not required <= set(cause.evidence_ids)
        or any(identifier not in supplied for identifier in cause.evidence_ids)
        or len(cause.evidence_ids) != len(set(cause.evidence_ids))
        for cause in diagnosis.likely_causes
    ):
        return False
    if len({item.type for item in diagnosis.recommendations}) != len(diagnosis.recommendations):
        return False
    for advice in diagnosis.recommendations:
        if (
            advice.type not in allowed_types(signal)
            or not grounded(advice.evidence)
            or not required <= {item.id for item in advice.evidence}
            or advice.requires_approval is not requires_approval(advice.type)
            or advice.confidence is not Confidence.MODERATE
            or advice.caveats != caveats(context)
        ):
            return False
        if advice.type is RecommendationType.PAUSE and context.campaign.external_status != "ACTIVE":
            return False
        if advice.type in {RecommendationType.INCREASE_BUDGET, RecommendationType.REDUCE_BUDGET}:
            if (
                advice.suggested_change is None
                or context.value("budget.current_centimes")
                != context.campaign.current_budget_centimes
                or context.value("budget.seller_active_centimes")
                != context.campaign.seller_active_budget_centimes
                or not {"budget.current_centimes", "budget.seller_active_centimes"}
                <= {item.id for item in advice.evidence}
                or not budget_suggestion_allowed(
                    context, policy, advice.type, advice.suggested_change.daily_budget_centimes
                )
            ):
                return False
        elif advice.suggested_change is not None:
            return False
    return True
~~~

**Chno katakhod w katrje3.** Typed CampaignDiagnosis/context/policy → boolean grounding decision.
**Tbe3 l-blocs b tartib.** Compare recommendations/causes/signals references to supported evidence and current fact strength, ensure policy-compatible advice and executable limits.
**F runtime w memory.** Structured LLM data becomes objects; evidence identity and numeric values compared in deterministic code. One fabricated value can cause overall rejection.
**Trace b data synthétique.** Provider says stock=99 citing a real key whose supplied evidence says 6. Correct ID alone doesn't establish grounding. Follow actual value checks.
**L-failure li khassek t9der tfesser.** No automatic causal proof even when references valid. Improve eval with source-fixture truth tables, not provider free-text grading alone.
**Fin tverify.** [test_campaign_analysis_eval.py](tests/ai_evals/test_campaign_analysis_eval.py).
**Jarrab bo7dek.** Construct recommendation with malformed/unknown evidence ref and valid-looking language, assert reject.

<a id="walk-14"></a>

## Walk 14. Assistant intent, durable receipt w streaming

Post verified intent and stable key, store durable receipt before tracking in-process task. Stream reads events and bounded transport, a saved operation can be meaningful after disconnect.

Chof f browser chunk parse where bytes end. Ila `é` m9soma, TextDecoder streaming accumulates pending bytes. Complete data line b newline wa7da ma katseddch frame, parser kaytsenna blank separator. HTTP 200 tsift at response start, SSE error frame business failure later. At abort, read loop stops local, current asyncio task remains if protected observation. SQL receipt might be after successful result or RUNNING; f recovery d one same key no task new.

### Cross-field intent-specific validation

**Source directe.** [src/marketing_ai/api/schemas/assistant.py:37–50](src/marketing_ai/api/schemas/assistant.py#L37).

~~~python
    def consistent(self) -> "SendMessageBody":
        if self.intent is AssistantIntent.START_PROPOSAL:
            if self.proposal is None or any(
                value is not None for value in (self.campaign_id, self.date_start, self.date_end)
            ):
                raise ValueError("Proposal input is required")
        elif self.campaign_id is None or self.proposal is not None:
            raise ValueError("Campaign input is required")
        elif self.intent is AssistantIntent.INSPECT_METRICS:
            if self.date_start is None or self.date_end is None or self.date_start >= self.date_end:
                raise ValueError("An ordered reporting range is required")
        elif self.date_start is not None or self.date_end is not None:
            raise ValueError("Dates belong to metrics requests")
        return self
~~~

**Chno katakhod w katrje3.** Parsed body with intent, text and optional parameters → same body or validation error.
**Tbe3 l-blocs b tartib.** Check required/excluded fields for each intent. Schema handles request structure before command construction and application capability.
**F runtime w memory.** Pydantic after-validation sees typed dates, UUIDs and optional None. Auth dependency still independent of schema.
**Trace b data synthétique.** inspect_metrics needs campaign/date context; start_proposal expects proposal payload. Adding irrelevant sensitive parameters isn't accepted semantics.
**L-failure li khassek t9der tfesser.** TypeScript compile types don't replace this server cross-field validator. Defense in depth repeats business input checks where command constructed elsewhere.
**Fin tverify.** [test_assistant_sse.py](tests/api/test_assistant_sse.py).
**Jarrab bo7dek.** Build four synthetic JSON bodies and invalid extra field combinations, trace status 422 vs stream error.

### Explicit capability dispatch authorization

**Source directe.** [src/marketing_ai/application/assistant/router.py:64–88](src/marketing_ai/application/assistant/router.py#L64).

~~~python
    def authorize(principal: Principal, command: AssistantCommand) -> None:
        if not isinstance(command.intent, AssistantIntent):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        if not principal.has_permission(Permission.ADS_READ) or (
            command.intent is AssistantIntent.START_PROPOSAL
            and not principal.has_permission(Permission.ADS_MANAGE)
        ):
            raise ApplicationError(ErrorCode.FORBIDDEN)
        if command.intent is AssistantIntent.START_PROPOSAL:
            if command.proposal is None or any(
                value is not None
                for value in (command.campaign_id, command.date_start, command.date_end)
            ):
                raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        elif command.campaign_id is None or command.proposal is not None:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        elif command.intent is AssistantIntent.INSPECT_METRICS:
            if (
                command.date_start is None
                or command.date_end is None
                or command.date_start >= command.date_end
            ):
                raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        elif command.date_start is not None or command.date_end is not None:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
~~~

**Chno katakhod w katrje3.** Principal + AssistantCommand → no return on success or typed error.
**Tbe3 l-blocs b tartib.** Check known intent, required fields/action-specific rights. Request as text cannot change which route operation is allowed.
**F runtime w memory.** Enum selection and checks occur before task scheduling/SQL receipt. No model dynamically selects tools.
**Trace b data synthétique.** User with read can inspect owned metrics given required fields. Proposal command requires appropriate management in addition to route-level admission.
**L-failure li khassek t9der tfesser.** Never authorize based on prompt claiming admin. Permissions and caller field validation must match intent dispatch.
**Fin tverify.** [test_assistant_tool_permissions.py](tests/security/ai/test_assistant_tool_permissions.py).
**Jarrab bo7dek.** Make in-memory action spy and prove unauthorized intent calls no action.

### Commit receipt before creating background Task

**Source directe.** [src/marketing_ai/application/assistant/send_message.py:44–97](src/marketing_ai/application/assistant/send_message.py#L44).

~~~python
    async def prepare(
        self,
        *,
        principal: Principal,
        thread_id: UUID,
        command: AssistantCommand,
        key: str,
        now: datetime,
    ) -> tuple[AssistantOperation, asyncio.Task[AssistantOperation] | None]:
        self.router.authorize(principal, command)
        encoded = json.dumps(
            asdict(command), sort_keys=True, separators=(",", ":"), default=str
        ).encode()
        if (
            not isinstance(thread_id, UUID)
            or not key.strip()
            or len(key) > 255
            or not command.text.strip()
            or len(command.text) > self.limits.instruction_chars
            or len(encoded) > self.limits.input_tokens
        ):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        digest = hashlib.sha256(str(thread_id).encode() + encoded).hexdigest()
        async with self.store() as unit:
            operation, created = await unit.repository.reserve(
                seller_id=principal.seller_id,
                thread_id=thread_id,
                actor_id=principal.user_id,
                key=key,
                digest=digest,
                intent=command.intent.value,
                text=command.text,
                input_units=len(encoded),
                now=now,
                limits=self.limits,
            )
            await unit.transaction.commit()
        if not created:
            # A durable RUNNING receipt is observed, never automatically redispatched.
            return operation, None
        if command.proposal is not None:
            command = replace(
                command,
                proposal=replace(
                    command.proposal,
                    instructions=command.text,
                    idempotency_key=f"assistant:{operation.operation_id}",
                ),
            )
        LOGGER.info("assistant_run_started")
        task = asyncio.create_task(self._execute(principal, operation, command, now))
        self.tasks.add(task)
        task.add_done_callback(self._task_finished)
        return operation, task
~~~

**Chno katakhod w katrje3.** Principal/thread/command/stable key/time → operation + optional asyncio.Task.
**Tbe3 l-blocs b tartib.** Authorize, canonicalize command and key/limits, compute digest including thread. Reserve in fresh store/commit. Replay returns None task. Delegated proposal stable key derived from operation ID. Track newly started task.
**F runtime w memory.** Task retains command, principal and references in coroutine frame. Durable operation in SQL survives when in-memory task is lost. Process crash between commit and spawn can leave RUNNING.
**Trace b data synthétique.** Same key same text/scope returns current receipt, no new task. Changed body same key rejected by repo. Disconnect may leave task running.
**L-failure li khassek t9der tfesser.** Same receipt isn't business success. Don't automatically spawn on a replayed RUNNING operation. Proposal generation accounting remains independent.
**Fin tverify.** [test_assistant_sse.py](tests/api/test_assistant_sse.py).
**Jarrab bo7dek.** Use fake store and fake create_task to assert ordering with commit failure and same-key replay.

### Persist terminal result after allowed action

**Source directe.** [src/marketing_ai/application/assistant/send_message.py:105–180](src/marketing_ai/application/assistant/send_message.py#L105).

~~~python
    async def _execute(
        self,
        principal: Principal,
        operation: AssistantOperation,
        command: AssistantCommand,
        now: datetime,
    ) -> AssistantOperation:
        started, outcome = perf_counter(), "failure"
        result: dict[str, object] | None = None
        error: str | None = None
        cost = operation.cost_allowance_centimes
        try:
            async with asyncio.timeout(self.limits.stream_seconds):
                answer = await self.router.execute(principal=principal, command=command, now=now)
                expected_event = {
                    AssistantIntent.START_PROPOSAL: "proposal_ready",
                    AssistantIntent.LIST_RECOMMENDATIONS: "recommendation_ready",
                }.get(command.intent, "text")
                if (
                    answer.event != expected_event
                    or not isinstance(answer.display, str)
                    or type(answer.data) is not dict
                    or any(
                        type(value) is not int or value < 0
                        for value in (
                            answer.input_tokens,
                            answer.output_tokens,
                            answer.cost_centimes,
                        )
                    )
                    or answer.input_tokens > self.limits.input_tokens
                    or answer.output_tokens > self.limits.output_tokens
                    or answer.cost_centimes > operation.cost_allowance_centimes
                ):
                    raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
                result = {
                    "event": answer.event,
                    "display": answer.display,
                    "data": answer.data,
                    "executable": False,
                    "approval_required": command.intent is AssistantIntent.START_PROPOSAL,
                }
                if (
                    len(json.dumps(result, separators=(",", ":")).encode())
                    > self.limits.input_tokens
                ):
                    raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
                cost, outcome = answer.cost_centimes, "success"
        except ApplicationError as exc:
            error, result = exc.code.value, None
        except TimeoutError:
            error, result = ErrorCode.UPSTREAM_TIMEOUT.value, None
        except asyncio.CancelledError:
            error, result, outcome = ErrorCode.DEPENDENCY_UNAVAILABLE.value, None, "cancelled"
        except Exception:
            error, result = ErrorCode.DEPENDENCY_UNAVAILABLE.value, None
        try:
            async with self.store() as unit:
                finished = await unit.repository.finish(
                    seller_id=principal.seller_id,
                    operation_id=operation.operation_id,
                    result=result,
                    failure_code=error,
                    cost_centimes=cost,
                    now=datetime.now(UTC),
                    limits=self.limits,
                )
                await unit.transaction.commit()
                return finished
        except BaseException:
            outcome = "persistence_failure"
            raise
        finally:
            RUNS.labels(command.intent.value, outcome).inc()
            DURATION.labels(command.intent.value).observe(perf_counter() - started)
            LOGGER.info("assistant_run_finished", extra={"outcome": outcome})
~~~

**Chno katakhod w katrje3.** Internal principal, reserved operation, command/time → terminal AssistantOperation or persistence error.
**Tbe3 l-blocs b tartib.** Dispatch approved intent, validate result/bounds, account cost, open store to finish result/status. Exception/cancellation paths retain controlled outcome per source.
**F runtime w memory.** Task own session, not one borrowed by HTTP dependency after response. Failure to finalize can leave durable receipt uncertain. Some delegated effect may exist already.
**Trace b data synthétique.** Client disconnects after status; task continues and finish stores result. Poll later shows terminal state. Kill process instead: Task gone, receipt may remain.
**L-failure li khassek t9der tfesser.** Avoid running retry just because EOS isn't received. Maintain same operation ID, type and current identity. Purge retention shouldn't remove otherwise required audit.
**Fin tverify.** [test_assistant_intents.py](tests/ai_evals/test_assistant_intents.py).
**Jarrab bo7dek.** Stub failure before and after guarded finish; assert different durable result and why replay can't start again.

### Frame stream from receipt and tracked task

**Source directe.** [src/marketing_ai/api/v1/assistant.py:234–285](src/marketing_ai/api/v1/assistant.py#L234).

~~~python
async def events(
    operation: AssistantOperation,
    task: asyncio.Task[AssistantOperation] | None,
    request_id: UUID,
    duration: int,
) -> AsyncIterator[str]:
    yield frame("status", operation, request_id, {"status": operation.status}, 0)
    try:
        if task is not None:
            async with asyncio.timeout(duration):
                operation = await asyncio.shield(task)
        if operation.status == "FAILED":
            code = ErrorCode(operation.failure_code or ErrorCode.INTERNAL_ERROR)
            yield frame(
                "error",
                operation,
                request_id,
                {
                    "error": {"code": code.value, "message": ERRORS[code][1], "details": []},
                    "request_id": str(request_id),
                },
                1,
            )
        elif operation.result is not None:
            yield frame(str(operation.result["event"]), operation, request_id, operation.result, 1)
    except TimeoutError:
        # This is a stream deadline, not proof that the committed operation failed.
        yield frame(
            "status", operation, request_id, {"status": "RUNNING", "poll_required": True}, 1
        )
    except Exception:
        yield frame(
            "error",
            operation,
            request_id,
            {
                "error": {
                    "code": ErrorCode.DEPENDENCY_UNAVAILABLE.value,
                    "message": ERRORS[ErrorCode.DEPENDENCY_UNAVAILABLE][1],
                    "details": [],
                },
                "request_id": str(request_id),
            },
            1,
        )
    yield frame(
        "done",
        operation,
        request_id,
        {"status": operation.status, "poll_required": operation.status == "RUNNING"},
        2,
    )
~~~

**Chno katakhod w katrje3.** Operation receipt, optional Task and time/limits context → async SSE byte frames.
**Tbe3 l-blocs b tartib.** Emit status, await observed task under bounded timing/shield semantics, return validated event(s)/error then done. Existing RUNNING without task can require polling.
**F runtime w memory.** Async generator suspends across yield. Render consumes bytes with ASGI send, total deadline wrapper covers slow sender. Shield preserves work when observation cancelled.
**Trace b data synthétique.** Resource missing after POST started: 200 headers, RUNNING then error RESOURCE_NOT_FOUND then done FAILED. Operation read recovers status.
**L-failure li khassek t9der tfesser.** HTTP 200 is only transport start. Malformed cursor/operation cannot be presented as success. Don't expose exception detail in frame.
**Fin tverify.** [test_assistant_sse.py](tests/api/test_assistant_sse.py).
**Jarrab bo7dek.** Build minimum generator emitting valid SSE and cancel client-side after first frame, compare observed vs task status.

### Scope-key receipt and admission

**Source directe.** [src/marketing_ai/infrastructure/database/repositories/assistant.py:147–229](src/marketing_ai/infrastructure/database/repositories/assistant.py#L147).

~~~python
    async def reserve(
        self,
        *,
        seller_id: UUID,
        thread_id: UUID,
        actor_id: UUID,
        key: str,
        digest: str,
        intent: str,
        text: str,
        input_units: int,
        now: datetime,
        limits: AssistantLimits,
    ) -> tuple[AssistantOperation, bool]:
        await self._lock(seller_id)
        await self._cleanup(seller_id, now)
        thread = await self._thread(seller_id, thread_id, now)
        existing = await self.session.scalar(
            select(Operation).where(
                Operation.seller_id == seller_id, Operation.idempotency_key == key
            )
        )
        if existing is not None:
            if existing.thread_id != thread_id or existing.request_digest != digest:
                raise ApplicationError(ErrorCode.STATE_CONFLICT)
            return operation_view(existing), False
        if thread.expires_at <= now + timedelta(seconds=limits.stream_seconds):
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        minute, day = (
            now - timedelta(minutes=1),
            now.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0),
        )
        recent = (
            await self.session.scalar(
                select(func.count())
                .select_from(Operation)
                .where(Operation.seller_id == seller_id, Operation.requested_at > minute)
            )
            or 0
        )
        count, cost = (
            await self.session.execute(
                select(func.count(), func.coalesce(func.sum(Operation.cost_centimes), 0)).where(
                    Operation.seller_id == seller_id, Operation.requested_at >= day
                )
            )
        ).one()
        if recent >= limits.requests_per_minute or count >= limits.runs_per_day:
            raise ApplicationError(ErrorCode.RATE_LIMITED)
        reserved = (
            max(0, limits.cost_centimes_per_day - int(cost)) if intent == "start_proposal" else 0
        )
        if intent == "start_proposal" and reserved == 0:
            raise ApplicationError(ErrorCode.AI_BUDGET_EXCEEDED)
        row = Operation(
            operation_id=uuid4(),
            seller_id=seller_id,
            thread_id=thread_id,
            actor_id=actor_id,
            idempotency_key=key,
            request_digest=digest,
            intent=intent,
            status="RUNNING",
            requested_at=now,
            input_units=input_units,
            cost_centimes=reserved,
        )
        self.session.add(row)
        await self.session.flush()
        self.session.add(
            Message(
                message_id=uuid4(),
                seller_id=seller_id,
                thread_id=thread_id,
                operation_id=row.operation_id,
                role="user",
                text=text,
                created_at=now,
            )
        )
        await self.session.flush()
        await self._prune(seller_id, thread_id, limits.history_size)
        return operation_view(row), True
~~~

**Chno katakhod w katrje3.** Scoped thread/actor/key/digest/intent/text/usage/time limits → receipt plus created.
**Tbe3 l-blocs b tartib.** Acquire scoped advisory lock; verify thread lifetime and tenant/pending state, handle key digest replays, check bounded usage/inflight and create user message/receipt where source inserts.
**F runtime w memory.** One transaction coordinates memory projections and durable state. Thread+operation keys and unique constraints support exact scope; caps not shared with all model usage.
**Trace b data synthétique.** Same key in different seller different scoped identity. Reused key same seller wrong thread/digest conflict. Expired thread read no authorized context.
**L-failure li khassek t9der tfesser.** Allowing same key changed text would redispatch mutated intent or map wrong data. Do not rely solely on cache key for database scope.
**Fin tverify.** [test_assistant_sse.py](tests/api/test_assistant_sse.py).
**Jarrab bo7dek.** Toy dict reserve map with digest and thread, exercise dup, mismatch and expiry.

<a id="walk-15"></a>

## Walk 15. Audit, emergency control w notifications

Emergency write barrier and irreversible remote state differ. Audit uses scoped allowlisted reason/state, SQL immutable controls do not imply trace preservation. Notification marks read independently.

Admin setting `enabled=false` change version; privileged capability plus platform admin check. In flight barrier doesn't mean Meta campaigns stop. L-operator khas y3ref kifach new eligibility fenced w kifach previous effects observed. Write audit fields stage actual DB state vs provider state evidence, w notification read is user feedback not observed provider proof. Ila bghiti ttesti race, dar version fixture w fake provider call timestamps, ma tbdlch real control.

### Global write authority plus version check

**Source directe.** [src/marketing_ai/application/admin/controls.py:69–87](src/marketing_ai/application/admin/controls.py#L69).

~~~python
    async def set(
        self,
        *,
        principal: Principal,
        disabled: bool,
        expected_version: int,
        request_id: UUID | None,
        now: datetime,
    ) -> ControlState:
        authorize_admin(principal)
        if type(disabled) is not bool or type(expected_version) is not int or expected_version < 1:
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        return await self.store.set(
            disabled=disabled,
            expected_version=expected_version,
            actor_id=principal.user_id,
            request_id=request_id,
            now=now,
        )
~~~

**Chno katakhod w katrje3.** Platform admin Principal, enabled flag/version/reason context → ControlState.
**Tbe3 l-blocs b tartib.** Verify dual authority and input, invoke persistent control store and audit mechanism. Transport commit different layer.
**F runtime w memory.** Singleton DB row independent of seller. Version prevents lost update, gate controls new outbound dispatch and remains observable.
**Trace b data synthétique.** A sets enabled false v3→4, B submitted prior v3 attempts stale update: conflict. Already-active remote ad can remain active.
**L-failure li khassek t9der tfesser.** Do not use seller admin permission alone or toggle service as a test. A global switch is not remote kill command.
**Fin tverify.** [test_admin_controls.py](tests/api/test_admin_controls.py).
**Jarrab bo7dek.** Use fixture memory versioned store, stale expected version and double privilege checks.

### Check current SQL barrier and durable audit

**Source directe.** [src/marketing_ai/infrastructure/database/repositories/audit.py:140–154](src/marketing_ai/infrastructure/database/repositories/audit.py#L140).

~~~python
    async def assert_allowed(self, *, context: WriteAuditContext | None = None) -> None:
        started, outcome = perf_counter(), "unavailable"
        try:
            row = await self._row(shared=True)
            try:
                await self._record_admission(context, disabled=row.disabled)
            except SQLAlchemyError, TimeoutError:
                raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
            outcome = "disabled" if row.disabled else "allowed"
            if row.disabled:
                raise ApplicationError(ErrorCode.META_WRITES_DISABLED)
        finally:
            CONTROL_CHECKS.labels(outcome).inc()
            CONTROL_DURATION.labels(outcome).observe(perf_counter() - started)
            logger.info("meta_write_control_checked")
~~~

**Chno katakhod w katrje3.** Optional WriteAuditContext → no value or canonical disabled/error.
**Tbe3 l-blocs b tartib.** Read singleton with relevant transaction coordination. Record decision evidence including request actor/object provenance where appropriate. Disabled prevents write path.
**F runtime w memory.** Runtime may call in dedicated SQL session and commit admission/audit before remote request. In-flight work has explicit timing gap; no claim sweeps provider.
**Trace b data synthétique.** At t0 request passed gate, t1 switch toggled, t2 possible outgoing call timeline under actual barrier context. Distinguish committed disable and already dispatched work.
**L-failure li khassek t9der tfesser.** Compare inner gateway barrier and use-case barrier. Observability separated from actual remote cessation; stronger fencing requires contract proof.
**Fin tverify.** [PRODUCTION_GAPS.md](docs/verification/PRODUCTION_GAPS.md).
**Jarrab bo7dek.** Draw race timeline and define which statement asserts before start, after admission, and remote result.

### Durable typed evidence payload

**Source directe.** [src/marketing_ai/application/audit/service.py:54–86](src/marketing_ai/application/audit/service.py#L54).

~~~python
    async def record(
        self,
        *,
        action: str,
        object_type: str,
        object_id: UUID,
        actor_id: UUID | None,
        seller_id: UUID | None,
        before: SafeState,
        after: SafeState,
        request_id: UUID | None,
        now: datetime,
        approval_id: UUID | None = None,
        execution_id: UUID | None = None,
        source: AuditSource = AuditSource.HUMAN,
    ) -> None:
        await self.writer.append(
            AuditEvent(
                uuid4(),
                actor_id,
                seller_id,
                action,
                object_type,
                object_id,
                before.as_dict(),
                after.as_dict(),
                request_id,
                approval_id,
                execution_id,
                source,
                now,
            )
        )
~~~

**Chno katakhod w katrje3.** Scoped actor/object/action/changes/source → audit writer call.
**Tbe3 l-blocs b tartib.** Build allowlisted structured event with safe state and identifiers. Storage append path and DB triggers protect ordinary mutation of audit rows.
**F runtime w memory.** Audit event part of transaction when passed same session; log cannot replace SQL evidence. DDL privileges outside append-only trigger model.
**Trace b data synthétique.** Failure after auditing but before DB commit can roll back both changes. Metrics may still have observed request independently.
**L-failure li khassek t9der tfesser.** Never dump raw credentials, model prompt or exception into audit. Incident lookup should use safe correlated identifiers.
**Fin tverify.** [p19-validation.md](docs/architecture/p19-validation.md).
**Jarrab bo7dek.** Construct two bounded synthetic before/after objects, verify unsupported fields omitted/rejected by actual schema.

### Seller-owned read marker

**Source directe.** [src/marketing_ai/infrastructure/database/repositories/notifications.py:102–118](src/marketing_ai/infrastructure/database/repositories/notifications.py#L102).

~~~python
    async def acknowledge(
        self, *, seller_id: UUID, notification_id: UUID, now: datetime
    ) -> Notification | None:
        row = await self.session.scalar(
            select(Model)
            .where(
                Model.seller_id == seller_id,
                Model.notification_id == notification_id,
            )
            .with_for_update()
        )
        if row is None:
            return None
        if row.read_at is None:
            row.read_at = now
            await self.session.flush()
        return notification(row)
~~~

**Chno katakhod w katrje3.** Scope, notification ID and time → owned Notification or missing.
**Tbe3 l-blocs b tartib.** Lookup/update scoped to seller, preserve existing mark-read meaning, return normalized value and caller commits.
**F runtime w memory.** Repeated mark read handles prior timestamp rather than new message. Idempotent outcome no provider work. Cursor ordering independent of read state.
**Trace b data synthétique.** A tries existing B notification: no row reachable under scope. A reads own twice: second doesn't imply new event.
**L-failure li khassek t9der tfesser.** Do not synthesize exact unread total from current page. Admin action evidence isn't automatically UI notification trust without owned row.
**Fin tverify.** [test_notifications.py](tests/api/test_notifications.py).
**Jarrab bo7dek.** Build fake feed across A/B then acknowledge under wrong scope and verify no unseen side effect.

<a id="walk-16"></a>

## Walk 16. Troubleshoot, deploy coordination w recovery

Associate each solution with actual wiring. Deployment validates/reviews before rollout and safe promotion, backup reads one MVCC snapshot. Neither restore nor rollback silently rewinds Meta.

F fake deploy host, 7fed list dyal calls; migration throw => ma kaynch rollout. Rollout smoke fail => compatible earlier image if available. Schema durability b9at persistent independent. F restore Toy t5 snapshot and remote object t8; restoring t5 SQL cannot erase t8. Need prior authenticated artifact validation, table checks and exact scoped application read. RPO and RTO explain outputs from actual local drill, hosted evidence separate.

### Allowlisted export surface

**Source directe.** [src/marketing_ai/core/telemetry.py:183–208](src/marketing_ai/core/telemetry.py#L183).

~~~python
    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        try:
            clean = [
                ReadableSpan(
                    name=span.name if span.name in OPERATIONS else "http.request",
                    context=clean_span_context(span.context),
                    parent=clean_span_context(span.parent),
                    resource=Resource({"service.name": "marketing_ai"}),
                    attributes=safe_attributes(span.attributes),
                    events=(),
                    links=(),
                    kind=span.kind,
                    status=Status(span.status.status_code),
                    start_time=span.start_time,
                    end_time=span.end_time,
                )
                for span in spans
            ]
            result = self.exporter.export(clean)
            if result is not SpanExportResult.SUCCESS:
                safe_record(lambda: TELEMETRY_FAILURES.labels("traces").inc())
            return result
        except Exception:
            safe_record(lambda: TELEMETRY_FAILURES.labels("traces").inc())
            logger.warning("telemetry_failed")
            return SpanExportResult.FAILURE
~~~

**Chno katakhod w katrje3.** Sequence of spans → exporter result with safe recreated span data.
**Tbe3 l-blocs b tartib.** Normalize approved attributes/name/context and delegate scrubbed trace output, prevent raw application args/exceptions becoming exported fields.
**F runtime w memory.** Tracing spans have IDs/parent and timing, request ID is app correlation. Sanitization allocates safe attribute mappings and should be cheap/bounded.
**Trace b data synthétique.** Downstream adapter records typed operation outcome and no raw HTTP body. Auth key stays outside labels. Third-party trace sink acceptance unverified.
**L-failure li khassek t9der tfesser.** Export filter does not make all logs safe. Label cardinality and payload confidentiality separate. Never assume accepted hosted collector from template.
**Fin tverify.** [p21-validation.md](docs/architecture/p21-validation.md).
**Jarrab bo7dek.** Build fake span with safe outcome and sensitive unallowed field; inspect only filtered key names.

### Configuration-driven alert text

**Source directe.** [src/marketing_ai/observability/alerts.py:15–39](src/marketing_ai/observability/alerts.py#L15).

~~~python
def render_monitoring(settings: Settings, templates: Path) -> dict[str, str]:
    if not settings.ALERTS_ENABLED:
        raise ConfigurationError("ALERTS_ENABLED: explicit complete alert policy is required")
    values = {
        name: str(value)
        for name, value in settings.model_dump().items()
        if name.startswith(("ALERT_", "PROMETHEUS_", "MONITORING_")) and value is not None
    }
    assert settings.ALERT_LLM_COST_SPIKE_MAD is not None
    values["ALERT_LLM_COST_SPIKE_CENTIMES"] = str(
        settings.money_centimes("ALERT_LLM_COST_SPIKE_MAD")
    )
    values["MONITORING_RUNBOOK_BASE_URL"] = (settings.MONITORING_RUNBOOK_BASE_URL or "").rstrip("/")
    rendered: dict[str, str] = {}
    for filename in ("alerts.yml", "prometheus.yml"):
        try:
            content = Template((templates / filename).read_text()).substitute(values)
            if not isinstance(yaml.safe_load(content), dict):
                raise ValueError
        except KeyError, ValueError, yaml.YAMLError:
            raise ConfigurationError(
                "Invalid monitoring template or missing central policy"
            ) from None
        rendered[filename] = content
    return rendered
~~~

**Chno katakhod w katrje3.** Typed settings and template path → dictionary rendered files or validation error.
**Tbe3 l-blocs b tartib.** Resolve owner-approved thresholds/windows and fill templates, demand valid settings. No runtime deploy performed by render.
**F runtime w memory.** Pure-ish template produces strings/files through caller; separate scrape/threshold evidence. Configuration names define policy owner, not assumptions.
**Trace b data synthétique.** Missing alert windows reject when explicit production render prerequisites needed. Synthetic config can validate render structurally.
**L-failure li khassek t9der tfesser.** Do not hard-code guessed prod thresholds. Worker backlog gauge stale if collector not running; alerts need delivery drills.
**Fin tverify.** [alert-response.md](docs/runbooks/alert-response.md).
**Jarrab bo7dek.** Use placeholders in fake template and prove unset threshold can't silently resolve.

### Verified artefact and ordered phases

**Source directe.** [src/marketing_ai/operations/deploy.py:21–76](src/marketing_ai/operations/deploy.py#L21).

~~~python
def deploy_release(
    settings: Settings,
    host: DeploymentHost,
    release: Release,
    rollback_image: str | None,
    *,
    smoke: Callable[[Settings], object] = run_smoke,
    monotonic: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    require_settings(
        settings,
        (
            "DEPLOY_HEALTH_TIMEOUT_SECONDS",
            "DEPLOY_MONITOR_WINDOW_SECONDS",
            "DEPLOY_MONITOR_INTERVAL_SECONDS",
            "SMOKE_BASE_URL",
            "SMOKE_AUTH_TOKEN",
            "SMOKE_TIMEOUT_SECONDS",
        ),
    )
    window = settings.DEPLOY_MONITOR_WINDOW_SECONDS
    interval = settings.DEPLOY_MONITOR_INTERVAL_SECONDS
    assert window is not None and interval is not None
    if interval > window:
        raise ReleaseError("Monitor interval cannot exceed its window")
    # A failed migration must never stop or replace the running application.
    host.migrate(release)
    host.verify_schema(release.schema_head)
    try:
        host.rollout(release.image)
        smoke(settings)
        if settings.ENVIRONMENT != "production":
            host.sandbox(release)
        deadline = monotonic() + window
        while monotonic() < deadline:
            sleep(min(interval, max(0, deadline - monotonic())))
            smoke(settings)
        host.record_success(release)
    except Exception:
        try:
            if rollback_image is not None:
                host.rollout(rollback_image)
                smoke(settings)
            else:
                host.stop_bootstrap()
        except Exception:
            raise ReleaseError(
                "Deployment and compatible image rollback failed; operator recovery required"
            ) from None
        message = (
            "Deployment failed; bootstrap candidate stopped"
            if rollback_image is None
            else "Deployment failed; candidate not promoted, compatible image rollback completed"
        )
        raise ReleaseError(message) from None
~~~

**Chno katakhod w katrje3.** DeploymentHost port and approved release context → operations result or typed stop.
**Tbe3 l-blocs b tartib.** Require settings and validate monitor durations, run migration/schema verification before rollout, staged sandbox and repeated smoke checks, record success. Earlier validation of digest/receipt lives in release validator, not this function.
**F runtime w memory.** Each host call is an external effect with separate evidence. Reusing image digest preserves exact bytes; rollback app vs DB schema differ.
**Trace b data synthétique.** Fake migrate returns error: rollout must not proceed. Fake mismatch between receipt digest and production candidate rejects validation.
**L-failure li khassek t9der tfesser.** Do not run host adapter here. Referenced CI validators may be absent; source code partial production composition. Separate operational owner approval.
**Fin tverify.** [p22-validation.md](docs/architecture/p22-validation.md).
**Jarrab bo7dek.** Write fake host event log for known stage failure and assert no later operation.

### Single MVCC snapshot, signed/encrypted artifact

**Source directe.** [src/marketing_ai/operations/recovery.py:441–571](src/marketing_ai/operations/recovery.py#L441).

~~~python
def capture_backup(
    settings: Settings,
    *,
    output: Path,
    keyring: Path,
    signing_key: str,
    recipient: str,
    seller_id: UUID,
    draft_id: UUID,
    pg_dump: list[str] | None = None,
    request_id: UUID | None = None,
) -> None:
    """Read-only exported snapshot keeps dump, counts and smoke evidence consistent.

    pg_dump command injection is a trusted test seam; public CLI always uses pg_dump.
    Capture is not verified-backup acceptance until verify_restore succeeds.
    """
    commands = Commands(settings, request_id=request_id)
    private_path(keyring, directory=True)
    fingerprint(signing_key)
    fingerprint(recipient)
    private_path(output.parent, directory=True)
    if output.exists() or output.is_symlink():
        raise RecoveryFailure("OUTPUT_ALREADY_EXISTS")
    url = make_url(settings.DATABASE_URL.get_secret_value())
    conninfo = url.set(drivername="postgresql").render_as_string(hide_password=False)
    with tempfile.TemporaryDirectory(prefix="p23-capture-", dir=output.parent) as tmp:
        work = Path(tmp)
        dump = work / "database.dump"
        parameters = {
            key: str(value)
            for key, value in conninfo_to_dict(conninfo).items()
            if value is not None
        }
        if any("\n" in value or "\r" in value for value in parameters.values()):
            raise RecoveryFailure("INVALID_BACKUP_CONNECTION")
        service_file = work / "pg_service.conf"
        service_file.write_text(
            "[p23_backup]\n" + "".join(f"{key}={value}\n" for key, value in parameters.items())
        )
        service_file.chmod(0o600)
        # Preserve libpq TLS/query settings; never silently drop verify-full/cert paths.
        with psycopg.connect(
            conninfo, connect_timeout=settings.DATABASE_CONNECT_TIMEOUT_SECONDS
        ) as connection:
            connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            connection.execute(
                "SELECT set_config('statement_timeout', %s, true)", (str(commands.timeout * 1000),)
            )
            snapshot_row = connection.execute(
                "SELECT pg_export_snapshot(), transaction_timestamp()"
            ).fetchone()
            if snapshot_row is None:
                raise RecoveryFailure("SNAPSHOT_UNAVAILABLE")
            snapshot, point = snapshot_row
            counts = table_counts(connection)
            schema = schema_hash(connection)
            row = connection.execute(
                "SELECT budget_centimes,version,status,payload_digest FROM campaign_drafts WHERE seller_id=%s AND draft_id=%s",
                (seller_id, draft_id),
            ).fetchone()
            if row is None:
                raise RecoveryFailure("SMOKE_RECORD_NOT_FOUND")
            head = connection.execute("SELECT version_num FROM alembic_version").fetchall()
            if len(head) != 1:
                raise RecoveryFailure("SCHEMA_REVISION_MISMATCH")
            # Export time is a conservative point for the snapshot (never dump completion).
            with dump.open("wb") as stream:
                commands.run(
                    "dump",
                    (pg_dump or ["pg_dump"])
                    + ["--format=custom", "--no-owner", "--no-acl", "--snapshot", snapshot],
                    output=stream,
                    env={
                        "PGSERVICEFILE": str(service_file),
                        "PGSERVICE": "p23_backup",
                        # Explicit secret environment only for the trusted Docker test seam.
                        "PGPASSWORD": str(url.password),
                    },
                )
            manifest = BackupManifest(
                format="maroc-affiliate-pg-custom-v1",
                recovery_point=point,
                schema_head=head[0][0],
                dump_sha256=file_hash(dump),
                schema_sha256=schema,
                table_counts=counts,
                smoke=SmokeRecord(
                    seller_id=seller_id,
                    draft_id=draft_id,
                    budget_centimes=row[0],
                    version=row[1],
                    status=row[2],
                    payload_digest=row[3],
                ),
            )
        (work / "manifest.json").write_text(manifest.model_dump_json())
        bundle = work / "bundle.tar"
        with tarfile.open(bundle, "w") as archive:
            for name in ("manifest.json", "database.dump"):
                archive.add(work / name, arcname=name)
        # Publish exclusively after successful encryption. Competing captures cannot
        # overwrite/delete another run's completed artifact, even after a race.
        encrypted = work / "artifact.gpg"
        commands.run(
            "encrypt",
            [
                "gpg",
                "--homedir",
                str(keyring),
                "--batch",
                "--pinentry-mode",
                "error",
                "--trust-model",
                "always",
                "--local-user",
                signing_key + "!",  # Pin the reviewed key; do not auto-select a subkey.
                "--recipient",
                recipient,
                "--output",
                str(encrypted),
                "--sign",
                "--encrypt",
                str(bundle),
            ],
        )
        encrypted.chmod(0o600)
        try:
            os.link(encrypted, output)
        except FileExistsError:
            raise RecoveryFailure("OUTPUT_ALREADY_EXISTS") from None
~~~

**Chno katakhod w katrje3.** Protected local operator inputs + command adapter → backup manifest/artifacts on approved target.
**Tbe3 l-blocs b tartib.** Open read-only capture transaction, export snapshot, align schema and table counts with pg_dump, package+sign/encrypt safely, verify controlled metadata and cleanup.
**F runtime w memory.** Exported snapshot remains valid while transaction stays open. PostgreSQL WAL/MVCC allow concurrent changes invisible in capture. Copied archive can't rewind provider state.
**Trace b data synthétique.** Row A committed before snapshot included, row B afterwards excluded; manifest counts aligned to same view. Action executed at Meta after snapshot could still exist after restore.
**L-failure li khassek t9der tfesser.** Backup existence doesn't prove restore quality or production PITR. Never expose key material/raw environment, use isolated review-only example.
**Fin tverify.** [p23-validation.md](docs/architecture/p23-validation.md).
**Jarrab bo7dek.** Make an in-memory versioned table, read at timestamp before and after change, model why manifest count must use same snapshot.

### Isolated restore and consistency checks

**Source directe.** [src/marketing_ai/operations/recovery.py:687–889](src/marketing_ai/operations/recovery.py#L687).

~~~python
def verify_restore(
    settings: Settings,
    *,
    backup: Path,
    keyring: Path,
    trusted_signer: str,
    postgres_image: str,
    incident_at: datetime,
    migrations: Path,
    request_id: UUID | None = None,
) -> dict[str, object]:
    """Accepts NO existing target URL. Configured live DB is never contacted."""
    started = time.monotonic()
    if incident_at.tzinfo is None:
        raise RecoveryFailure("INVALID_RECOVERY_TIME")
    pre_elapsed = (datetime.now(UTC) - incident_at).total_seconds()
    if pre_elapsed < 0 or pre_elapsed > settings.RTO_MINUTES * 60:
        raise RecoveryFailure("RTO_EXCEEDED")
    if not re.fullmatch(r"postgres@sha256:[a-f0-9]{64}", postgres_image):
        raise RecoveryFailure("PINNED_POSTGRES_IMAGE_REQUIRED")
    commands = Commands(
        settings, deadline=started + settings.RTO_MINUTES * 60 - pre_elapsed, request_id=request_id
    )
    container = "p23-restore-" + uuid4().hex
    owned = False
    manifest: BackupManifest | None = None
    with tempfile.TemporaryDirectory(prefix="p23-restore-") as tmp:
        work = Path(tmp)
        try:
            with recovery_deadline(
                settings.RTO_MINUTES * 60 - pre_elapsed - (time.monotonic() - started)
            ):
                require_local_docker(commands)
                with commands.observe("authenticate_backup"):
                    manifest = decrypt_bundle(
                        commands,
                        backup=backup,
                        keyring=keyring,
                        trusted_signer=trusted_signer,
                        work=work,
                    )
                require_schema_head(manifest, migrations)
                check_objectives(
                    settings,
                    incident_at=incident_at,
                    recovery_point=manifest.recovery_point,
                    elapsed_seconds=pre_elapsed + time.monotonic() - started,
                )
                socket = work / "socket"
                socket.mkdir(mode=0o777)
                socket.chmod(
                    0o777
                )  # Private 0700 parent; PostgreSQL container UID needs this mount.
                password = secrets.token_urlsafe()
                envfile = work / "postgres.env"
                envfile.write_text(
                    "POSTGRES_USER=p23_owner\nPOSTGRES_PASSWORD="
                    + password
                    + "\nPOSTGRES_DB=p23_restored\nPGHOST=/dr-socket\n"
                )
                envfile.chmod(0o600)
                # --network none prevents dump functions/foreign servers contacting providers.
                # Only this UUID container and tmpfs are removed; no named volumes or ports.
                owned = True  # A timed-out docker run may still have created this name.
                commands.run(
                    "sandbox_start",
                    [
                        "docker",
                        "run",
                        "--pull=never",
                        "--name",
                        container,
                        "--network",
                        "none",
                        "--label",
                        "marketing-ai.recovery=" + commands.request_id,
                        "--env-file",
                        str(envfile),
                        "--tmpfs",
                        "/var/lib/postgresql/data:rw",
                        "--mount",
                        "type=bind,src=" + str(socket) + ",dst=/dr-socket",
                        "-d",
                        postgres_image,
                        "postgres",
                        "-c",
                        "unix_socket_directories=/var/run/postgresql,/dr-socket",
                        "-c",
                        "listen_addresses=",
                    ],
                )
                # pg_isready exit 1/2 is expected during initialization, bounded by watchdog.
                commands.run(
                    "sandbox_ready",
                    [
                        "docker",
                        "exec",
                        container,
                        "sh",
                        "-c",
                        'until [ "$(cat /proc/1/comm)" = postgres ] && pg_isready -h /dr-socket -U p23_owner -d p23_restored >/dev/null 2>&1; do sleep "$1"; done',
                        "dr-ready",
                        str(settings.DATABASE_CONNECT_TIMEOUT_SECONDS),
                    ],
                )
                commands.run(
                    "sandbox_copy",
                    [
                        "docker",
                        "cp",
                        str(work / "database.dump"),
                        container + ":/tmp/database.dump",
                    ],
                )
                commands.run(
                    "restore",
                    [
                        "docker",
                        "exec",
                        container,
                        "pg_restore",
                        "-h",
                        "/dr-socket",
                        "-U",
                        "p23_owner",
                        "-d",
                        "p23_restored",
                        "--no-owner",
                        "--no-acl",
                        "--exit-on-error",
                        "--single-transaction",
                        "/tmp/database.dump",
                    ],
                )
                sandbox_url = URL.create(
                    "postgresql+psycopg",
                    username="p23_owner",
                    password=password,
                    host="localhost",
                    database="p23_restored",
                    query={"host": str(socket)},
                )
                conninfo = sandbox_url.set(drivername="postgresql").render_as_string(
                    hide_password=False
                )
                with psycopg.connect(
                    conninfo,
                    connect_timeout=settings.DATABASE_CONNECT_TIMEOUT_SECONDS,
                    autocommit=True,
                ) as connection:
                    connection.execute(
                        "CREATE ROLE p23_reader LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE"
                    )
                    connection.execute("GRANT CONNECT ON DATABASE p23_restored TO p23_reader")
                    connection.execute("GRANT USAGE ON SCHEMA public TO p23_reader")
                    connection.execute("GRANT SELECT ON ALL TABLES IN SCHEMA public TO p23_reader")
                    connection.execute("ALTER ROLE p23_reader SET default_transaction_read_only=on")
                readonly_url = sandbox_url.set(username="p23_reader")
                from pydantic import SecretStr

                readonly = settings.model_copy(
                    update={
                        "DATABASE_URL": SecretStr(
                            readonly_url.render_as_string(hide_password=False)
                        )
                    }
                )
                with commands.observe("verify_database"):
                    verify_database(readonly, manifest)
        finally:
            if owned:
                # Cleanup gets its own configured watchdog even after RTO exhaustion.
                cleanup = Commands(settings, request_id=UUID(commands.request_id))
                cleanup.run("sandbox_cleanup", ["docker", "rm", "-f", container])
    elapsed = pre_elapsed + time.monotonic() - started
    assert manifest is not None
    rpo = check_objectives(
        settings,
        incident_at=incident_at,
        recovery_point=manifest.recovery_point,
        elapsed_seconds=elapsed,
    )
    return {
        "status": "PASS",
        "scope": "isolated_logical_restore_verification",
        "request_id": commands.request_id,
        "correlation_id": commands.request_id,
        "rpo_seconds": rpo,
        "verification_elapsed_seconds": elapsed,
        "rpo_limit_seconds": settings.RPO_MINUTES * 60,
        "rto_limit_seconds": settings.RTO_MINUTES * 60,
        "table_counts": manifest.table_counts,
        "checks": [
            "encrypted_signed_bundle",
            "snapshot_checksum",
            "migration_head",
            "schema_constraints_indexes_triggers",
            "exact_snapshot_counts",
            "readonly_tenant_repository",
            "owned_sandbox_cleanup",
        ],
        "production_acceptance": "NOT_PROVEN: managed PITR, incident reconciliation, key recovery and full service cutover require DR01 evidence",
    }
~~~

**Chno katakhod w katrje3.** Approved isolated drill settings + encrypted backup/manifest tools → measured verification evidence or failure.
**Tbe3 l-blocs b tartib.** Verify local-only constraints/signature/schema, restore into controlled isolated DB, compare counts/constraints and scoped application read, record measured outcomes and cleanup.
**F runtime w memory.** Separate target DB process/container with controlled networking. PostgreSQL state reconstructed, Media/Meta does not roll back. Time measurement differs from lost data horizon.
**Trace b data synthétique.** Restored rows equal backup proportions but known external fake object newer. Need mutation fence and scoped reconciliation before talking about cutover.
**L-failure li khassek t9der tfesser.** Do not run this on existing DB. RTO/RPO target vs local measured evidence, real PITR and full-system cutover still unverified.
**Fin tverify.** [database-restore.md](docs/runbooks/database-restore.md).
**Jarrab bo7dek.** Write synthetic acceptance checklist with one missing audit trigger and one external newer effect and expected verdict.

### Backend image build graph and runtime

**Source directe.** [Dockerfile:1–31](Dockerfile#L1).

~~~dockerfile
# Builds the locked package; runtime owns only serving the ASGI factory.
# Verified by image build, UID check, import and HTTP smoke checks in P01.
FROM ghcr.io/astral-sh/uv:0.11.26@sha256:3d868e555f8f1dbc324afa005066cd11e1053fc4743b9808ca8025283e65efa5 AS uv
FROM python:3.14-slim-trixie@sha256:a2b82f3c48559aa0a8446d9af49826b6e2b2016f4cd2afabfe6013ec53729170 AS builder
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy
COPY pyproject.toml uv.lock README.md ./
COPY src/ ./src/
RUN uv sync --locked --no-dev --no-editable --no-cache


FROM python:3.14-slim-trixie@sha256:a2b82f3c48559aa0a8446d9af49826b6e2b2016f4cd2afabfe6013ec53729170 AS runtime
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
RUN groupadd --system app && useradd --system --gid app --no-create-home app
RUN install -d -o app -g app /var/lib/marketing-ai/beat
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
COPY alembic.ini ./
COPY migrations/ ./migrations/
ARG VCS_REF=unknown
ARG BUILD_DATE=unknown
LABEL org.opencontainers.image.title="Maroc Affiliate Marketing AI" \
      org.opencontainers.image.revision="$VCS_REF" \
      org.opencontainers.image.created="$BUILD_DATE"
USER app:app
HEALTHCHECK CMD ["python", "-m", "marketing_ai.operations.healthcheck", "api"]
EXPOSE 8000
CMD ["uvicorn", "marketing_ai.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
~~~

**Chno katakhod w katrje3.** Build context with pyproject, lock, source and migrations -> OCI image process spec.
**Tbe3 l-blocs b tartib.** Pin uv/Python base, locked no-dev build, copy venv and migrations into non-root runtime; CMD ASGI factory.
**F runtime w memory.** Filesystem layers and metadata distinguish build-time vs runtime. Runner uses process env outside image. Source copied into builder changes build cache.
**Trace b data synthétique.** Changing source layer invalidates packaged install but base cache can stay. Missing runtime required settings still fails create_app even with successful image build.
**L-failure li khassek t9der tfesser.** Image has successful build != application providers ready. No secrets in context. Preserve exact digest and accepted dependency scan.
**Fin tverify.** [p22-validation.md](docs/architecture/p22-validation.md).
**Jarrab bo7dek.** Design small two-stage Dockerfile with locked artifact and explain what layer changes for a new code module.

### Package exact static artifact bytes

**Source directe.** [frontend/Dockerfile.production:1–20](frontend/Dockerfile.production#L1).

~~~dockerfile
# Package already tested production bytes; do not rebuild the frontend for promotion.
FROM node:22.22.1-bookworm-slim@sha256:4f77a690f2f8946ab16fe1e791a3ac0667ae1c3575c3e4d0d4589e9ed5bfaf3d AS verify
WORKDIR /app
COPY dist/ ./dist/
COPY scripts/artifact.mjs ./scripts/artifact.mjs
ARG SOURCE_SHA
RUN test -n "$SOURCE_SHA" && node scripts/artifact.mjs check --source-sha "$SOURCE_SHA"

FROM ghcr.io/nginx/nginx-unprivileged:1.30.5-alpine3.24@sha256:56b8272e43a0525f67aed68d1e0794a712d10e3e45a563e118e9a77c817e6f86 AS runtime
# Remove unused image/geo/XSLT/njs modules; install the available vendor zlib fix.
USER root
RUN apk del --no-network nginx-module-image-filter nginx-module-xslt nginx-module-geoip nginx-module-njs && apk add --no-cache zlib=1.3.2-r1
ARG SOURCE_SHA
LABEL org.opencontainers.image.title="Maroc Affiliate static frontend"       org.opencontainers.image.revision="$SOURCE_SHA"
COPY --from=verify /app/dist/ /usr/share/nginx/html/
COPY deployment/nginx.conf.template deployment/security-headers.conf deployment/proxy.conf /etc/frontend/
COPY deployment/start.sh /etc/frontend/start.sh
USER 101:101
EXPOSE 8080
ENTRYPOINT ["/bin/sh", "/etc/frontend/start.sh"]
~~~

**Chno katakhod w katrje3.** Manifest and tested dist context -> unprivileged static host image.
**Tbe3 l-blocs b tartib.** Verification stage checks exact bundle manifest then copies dist into nginx runtime with configuration. No recompilation inside release stage.
**F runtime w memory.** Image layers carry static assets, HTML and server config. Browser runtime receives only public build config, no signing keys. API host separate boundary.
**Trace b data synthétique.** One hashed asset content modified after tests then validation fails, exact byte digest no longer tested.
**L-failure li khassek t9der tfesser.** Do not silently rebuild different artifact while promoting. Distinct Vite dev Dockerfile. HTML fallback must preserve API and SSE routes.
**Fin tverify.** [static-deployment.md](frontend/docs/static-deployment.md).
**Jarrab bo7dek.** Sketch asset manifest with path/bytes/hash then mutate one data byte and predict build validation outcome.

### Digest and schema migration compatibility review

**Source directe.** [src/marketing_ai/operations/releases.py:102–174](src/marketing_ai/operations/releases.py#L102).

~~~python
def validate_release(
    release: Release,
    review: CompatibilityReview,
    repository: str,
    current_head: str | None,
    previous_image: str | None,
    revisions: Path,
) -> None:
    if release.image.split("@")[0] != "ghcr.io/" + repository.lower():
        raise ReleaseError("Candidate image belongs to a different repository")
    if release.source_sha != review.source_sha or release.schema_head != review.target_head:
        raise ReleaseError("Compatibility review does not match candidate source/schema")
    if current_head is None:
        if not review.bootstrap or previous_image is not None or review.rollback_image is not None:
            raise ReleaseError("Empty database requires a reviewed bootstrap release")
    elif current_head not in review.allowed_current_heads:
        raise ReleaseError("Current schema is outside the reviewed release window")
    if previous_image is not None:
        if previous_image != review.rollback_image:
            raise ReleaseError("Rollback digest does not match the running previous image")
        if release.schema_head not in review.rollback_supported_heads:
            raise ReleaseError("Previous image cannot use the post-migration schema")
    elif not review.bootstrap:
        raise ReleaseError("Missing previous image outside bootstrap")
    # Alembic files are Python, so parse assignments without executing revision modules.
    chain: dict[str, tuple[str | None, Path, ast.Module]] = {}
    for path in revisions.glob("*.py"):
        tree = ast.parse(path.read_text())
        values = {}
        for node in tree.body:
            if isinstance(node, ast.Assign):
                names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                names = [node.target.id]
            else:
                continue
            for name in names:
                if name in ("revision", "down_revision"):
                    values[name] = ast.literal_eval(node.value) if node.value else None
        revision = values.get("revision")
        parent = values.get("down_revision")
        if not isinstance(revision, str) or (parent is not None and not isinstance(parent, str)):
            raise ReleaseError("Only a linear reviewed migration chain is supported")
        if revision in chain:
            raise ReleaseError("Duplicate migration revision")
        chain[revision] = (parent, path, tree)
    if release.schema_head not in chain:
        raise ReleaseError("Candidate schema revision is unknown")
    head: str | None = release.schema_head
    visited: set[str] = set()
    while head != current_head:
        if head is None or head in visited or head not in chain:
            raise ReleaseError("Current schema is not an ancestor of candidate head")
        visited.add(head)
        parent, path, tree = chain[head]
        expected = review.reviewed_revision_hashes.get(head)
        if expected != hashlib.sha256(path.read_bytes()).hexdigest():
            raise ReleaseError("Every pending migration needs an exact reviewed file hash")
        if any(
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in {"drop_table", "drop_column", "rename_table", "alter_column"}
            for function in tree.body
            if isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef))
            and function.name == "upgrade"
            for node in ast.walk(function)
        ):
            raise ReleaseError(
                "Potentially destructive migration requires a separate maintenance plan"
            )
        head = parent
    if not re.fullmatch(r"[A-Za-z0-9_]+", release.schema_head):
        raise ReleaseError("Invalid target schema")
~~~

**Chno katakhod w katrje3.** Release/review/repo/current head/previous image and revision directory → none or ReleaseError.
**Tbe3 l-blocs b tartib.** Verify image repo+source/schema, explicit bootstrap or current allowed head, previous compatible rollback digest. Parse revision AST, follow chain and validate reviewed hashes and operations.
**F runtime w memory.** AST parse obtains revision assignments without running migrations; time proportional to scanned revision source and chain iteration. Compatibility evidence from metadata before deployment actions.
**Trace b data synthétique.** Previous image supports old head only, target new head -> reject release before rollout; same tag cannot substitute exact digest.
**L-failure li khassek t9der tfesser.** A matching hash validates reviewed bytes, not migration runtime performance. Multiple roots/heads may need explicitly evolved policy. CI verifier scripts missing in current worktree.
**Fin tverify.** [p22-validation.md](docs/architecture/p22-validation.md).
**Jarrab bo7dek.** Use two synthetic revisions with expected hashes then modify a character and prove compatibility validation rejects.

<a id="walk-17"></a>

## Walk 17. Frontend runtime, contract w state continuity

Runtime value checking differs from static type. Identity epoch and abort both matter when promises settle. Rich review memory and canonical server persistence still different authorities.

At render A, closure kaptat epoch 5 and id A. Host arrives new session B epoch 6. Controller aborts streams, query data cleared, B exposes empty view 7ta data arrives. If promise A ignores abort and resolves success, compare captured 5 with current 6 before put. In TypeScript type matrix of incoming shape exists only compile; Zod catches mistyped status at runtime. Same-seller reload loses memory review as expected; server canonical API read absent, not route rendering bug.

### External store snapshot, epoch and stale results

**Source directe.** [frontend/src/features/auth/store.ts:29–62](frontend/src/features/auth/store.ts#L29).

~~~typescript
  private publish(snapshot: IdentitySnapshot) {
    this.snapshot = snapshot;
    for (const listener of this.listeners) listener();
  }
  start() {
    if (this.host && !this.unsubscribe) {
      this.unsubscribe = this.host.subscribe(() => {
        void this.reload();
      });
      void this.reload();
    }
    return () => {
      this.unsubscribe?.();
      this.unsubscribe = undefined;
    };
  }
  reload = async () => {
    if (!this.host) return;
    const epoch = this.snapshot.epoch + 1;
    this.publish({ phase: 'checking', epoch, session: null, expired: false });
    try {
      const raw = await this.host.getSession();
      const session = raw === null ? null : sessionSchema.parse(raw);
      if (this.snapshot.epoch !== epoch) return;
      this.publish({
        phase: session ? 'authenticated' : 'signed-out',
        epoch,
        session,
        expired: false,
      });
    } catch {
      if (this.snapshot.epoch === epoch)
        this.publish({ phase: 'unavailable', epoch, session: null, expired: false });
    }
~~~

**Chno katakhod w katrje3.** IdentityStore methods publish and reload read host session and update observable snapshot.
**Tbe3 l-blocs b tartib.** Publish swaps object before notify. Reload tracks epoch/loading and checks actual trusted session parsed by host contract. Async responses have ordering guard as implemented.
**F runtime w memory.** React consumes immutable snapshot references through useSyncExternalStore, old listeners unsubscribe. Host token function called out-of-band per request. UI memory doesn't equal auth authority.
**Trace b data synthétique.** A visible then host B. Old A request finishes after clearing; consumer must reject old epoch. A premature render before host load shows setup/loading state.
**L-failure li khassek t9der tfesser.** Mutating snapshot object in place can prevent React noticing new state. Epoch check after await essential even with AbortController.
**Fin tverify.** [store.test.ts](frontend/src/features/auth/store.test.ts).
**Jarrab bo7dek.** Implement small subscribe/unsubscribe store and a delayed read that must discard old result.

### Build stable clients and clear scoped state

**Source directe.** [frontend/src/app/runtime.ts:23–78](frontend/src/app/runtime.ts#L23).

~~~typescript
export function createRuntime(
  host: HostIdentityAdapter | undefined = resolveHost(),
  origin = apiOrigin(import.meta.env.VITE_API_BASE_URL),
  proposalReadiness: Readonly<ProposalReadiness> = releaseReadiness,
  readiness: Readonly<MonitoringReadiness> = monitoringReadiness,
) {
  const identity = new IdentityStore(host);
  const query = new QueryClient({
    defaultOptions: {
      queries: {
        networkMode: 'always',
        retry: readRetry,
        retryDelay: transportPolicy.readRetryDelayMs,
        refetchOnWindowFocus: false,
        refetchOnReconnect: false,
        staleTime: 30_000,
      },
      mutations: { retry: false, networkMode: 'always' },
    },
  });
  const api = new ApiClient(identity, origin);
  const proposals = new ProposalWorkspace(identity, new ProposalApi(api), proposalReadiness);
  const assistant = new AssistantWorkspace(identity, new AssistantApi(api), proposalReadiness);
  const monitoring = new MonitoringOperations(identity, new MonitoringApi(api), readiness);
  let epoch = identity.getSnapshot().epoch;
  const stopIsolation = identity.subscribe(() => {
    if (epoch !== identity.getSnapshot().epoch) {
      epoch = identity.getSnapshot().epoch;
      api.abortAll();
      proposals.clear();
      monitoring.clear();
      assistant.clear();
      query.clear();
    }
  });
  const router = createAppRouter();
  return {
    identity,
    api,
    query,
    proposals,
    monitoring,
    assistant,
    router,
    dispose() {
      api.abortAll();
      query.clear();
      proposals.clear();
      monitoring.clear();
      assistant.clear();
      router.dispose();
      stopIsolation();
      identity.clear();
    },
  };
}
~~~

**Chno katakhod w katrje3.** Host adapter and optional readiness fixture params → runtime object shared by React.
**Tbe3 l-blocs b tartib.** Instantiate stores/query client/API features; wire epoch transition to abort pending I/O, clear queries and workspaces, compose per-feature readiness.
**F runtime w memory.** Object graph built outside normal render lifetime, subscriptions point to live store. Cleaning query cache removes references but promises may settle later.
**Trace b data synthétique.** Changing seller while charts page loading should not let old data flash. Relevant closures receive epoch state, later validation handles races.
**L-failure li khassek t9der tfesser.** Passing fixture readiness booleans into normal runtime would bypass intended test separation. Avoid rebuilding QueryClient inside render.
**Fin tverify.** [acceptance.spec.ts](frontend/tests/acceptance.spec.ts).
**Jarrab bo7dek.** Create runtime fixture with identity swap mid-stream, then inspect only results from current seller.

### Abort deadlines, epoch and decoded response

**Source directe.** [frontend/src/shared/api/client.ts:83–246](frontend/src/shared/api/client.ts#L83).

~~~typescript
  private async execute<T>(
    path: string,
    options: RequestOptions<T>,
    stream?: StreamOptions,
  ): Promise<{ data: T; status: number; requestId?: string }> {
    if (
      !path.startsWith('/') ||
      path.startsWith('//') ||
      path.includes('#') ||
      new URL(path, this.origin).origin !== this.origin
    ) {
      throw new ApiError('INVALID_REQUEST');
    }
    if (options.idempotencyKey && !z.string().uuid().safeParse(options.idempotencyKey).success)
      throw new ApiError('INVALID_REQUEST');
    const authenticated = options.authenticated !== false;
    const epoch = this.identity.getSnapshot().epoch;
    if (authenticated && !this.identity.isCurrent(epoch))
      throw new ApiError('UNAUTHENTICATED', 401);
    const controller = new AbortController();
    this.controllers.add(controller);
    const abort = () => controller.abort();
    options.signal?.addEventListener('abort', abort, { once: true });
    if (options.signal?.aborted) controller.abort();
    let timedOut = false;
    const timeout = window.setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, options.deadlineMs ?? transportPolicy.deadlineMs);
    const ensureCurrent = () => {
      if (controller.signal.aborted || (authenticated && !this.identity.isCurrent(epoch)))
        throw new ApiError(timedOut ? 'TIMEOUT' : 'CANCELLED');
    };
    // Enforce the same deadline even if a host adapter or transport ignores abort.
    const bounded = <V>(operation: () => Promise<V>): Promise<V> =>
      new Promise((resolve, reject) => {
        const onAbort = () => reject(new ApiError(timedOut ? 'TIMEOUT' : 'CANCELLED'));
        if (controller.signal.aborted) {
          onAbort();
          return;
        }
        controller.signal.addEventListener('abort', onAbort, { once: true });
        operation()
          .then(resolve, reject)
          .finally(() => controller.signal.removeEventListener('abort', onAbort));
      });
    try {
      const requestId = crypto.randomUUID();
      const headers = new Headers({
        Accept: stream ? 'text/event-stream' : 'application/json',
        'X-Request-ID': requestId,
        'X-Correlation-ID': requestId,
      });
      if (options.body !== undefined) headers.set('Content-Type', 'application/json');
      if (options.idempotencyKey) headers.set('Idempotency-Key', options.idempotencyKey);
      if (authenticated) {
        const token = await bounded(async () =>
          this.identity.host?.getAccessToken({ signal: controller.signal }),
        );
        ensureCurrent();
        if (!token || !token.trim() || /[\r\n]/.test(token)) {
          this.identity.expire(epoch);
          throw new ApiError('UNAUTHENTICATED', 401);
        }
        headers.set('Authorization', `Bearer ${token}`);
      }
      ensureCurrent();
      const response = await bounded(() =>
        this.fetcher(new URL(path, this.origin), {
          method: options.method ?? 'GET',
          headers,
          credentials: 'omit',
          cache: 'no-store',
          signal: controller.signal,
          redirect: 'error',
          ...(options.body === undefined ? {} : { body: JSON.stringify(options.body) }),
        }),
      );
      ensureCurrent();
      const safeId = z.string().uuid().safeParse(response.headers.get('X-Request-ID'));
      const responseId = safeId.success ? safeId.data : undefined;
      if (stream) stream.onHeaders(response.headers);
      if (stream && response.ok) {
        if (
          response.headers.get('Content-Type')?.split(';')[0]?.trim().toLowerCase() !==
            'text/event-stream' ||
          !response.body
        )
          throw new ApiError('INVALID_RESPONSE', response.status, responseId);
        const reader = response.body.getReader();
        try {
          while (true) {
            const chunk = await bounded(() => reader.read());
            ensureCurrent();
            if (chunk.done) break;
            stream.onChunk(chunk.value);
          }
          ensureCurrent();
          stream.onEnd();
          return {
            data: options.schema.parse(undefined),
            status: response.status,
            requestId: responseId,
          };
        } finally {
          void reader.cancel().catch(() => {});
          reader.releaseLock();
        }
      }
      if (response.status === 204 && response.ok)
        return { data: options.schema.parse(undefined), status: 204, requestId: responseId };
      const raw = await bounded(() => response.text());
      ensureCurrent();
      let payload: unknown;
      try {
        payload = safeJson(raw);
      } catch {
        if (response.status === 401 && authenticated) this.identity.expire(epoch);
        throw new ApiError(
          response.ok
            ? 'INVALID_RESPONSE'
            : response.status === 401
              ? 'UNAUTHENTICATED'
              : response.status === 403
                ? 'FORBIDDEN'
                : 'HTTP_ERROR',
          response.status,
          responseId,
        );
      }
      if (!response.ok) {
        const parsed = errorEnvelope.safeParse(payload);
        if (response.status === 401 && authenticated) this.identity.expire(epoch);
        throw parsed.success
          ? new ApiError(
              parsed.data.error.code,
              response.status,
              parsed.data.request_id,
              parsed.data.error.details,
            )
          : new ApiError(
              response.status === 401
                ? 'UNAUTHENTICATED'
                : response.status === 403
                  ? 'FORBIDDEN'
                  : 'HTTP_ERROR',
              response.status,
              responseId,
            );
      }
      const parsed = options.schema.safeParse(payload);
      if (!parsed.success) throw new ApiError('INVALID_RESPONSE', response.status, responseId);
      return { data: parsed.data, status: response.status, requestId: responseId };
    } catch (error) {
      if (error instanceof ApiError) throw error;
      if (controller.signal.aborted || (authenticated && !this.identity.isCurrent(epoch)))
        throw new ApiError(timedOut ? 'TIMEOUT' : 'CANCELLED');
      throw new ApiError('NETWORK_ERROR');
    } finally {
      window.clearTimeout(timeout);
      options.signal?.removeEventListener('abort', abort);
      this.controllers.delete(controller);
    }
  }
~~~

**Chno katakhod w katrje3.** ApiClient internal execute uses typed schema and request/stream options to return valid decoded value or throw ApiError.
**Tbe3 l-blocs b tartib.** Validate URL/ref constraints, obtain bearer per request, use AbortController and abort listeners, enforce bounded transport and identity epoch, parse response or invoke stream handlers.
**F runtime w memory.** Promises resume via microtasks. Network streaming response body readers hold resources and cleanup differs from simple JSON. TS types disappear, Zod runs over decoded data.
**Trace b data synthétique.** A request aborted/timed out after server stored data can return CANCELLED or TIMEOUT client-side. Use operation receipt or observe SQL/GET rather than retry new write.
**L-failure li khassek t9der tfesser.** Fetch resolves on HTTP 4xx and 5xx; must inspect response status. Keep credentials omitted and HTTP redirect treatment source-defined. Never log bearer.
**Fin tverify.** [client.test.ts](frontend/src/shared/api/client.test.ts).
**Jarrab bo7dek.** Fake fetch returning 200 wrong schema, 403 canonical body and delayed abort; compare failure types.

### Promise dedup before entering generation

**Source directe.** [frontend/src/features/proposals/workspace.ts:136–185](frontend/src/features/proposals/workspace.ts#L136).

~~~typescript
  private once<T>(key: string, action: () => Promise<T>): Promise<T> {
    const prior = this.tasks.get(key);
    if (prior) return prior as Promise<T>;
    // Install before work begins: rapid clicks share the same logical action.
    const task = Promise.resolve().then(action);
    this.tasks.set(key, task);
    return task;
  }
  generate(input: GenerateInput): Promise<GeneratedProposal> {
    this.guard('ads.manage');
    if (!this.readiness.generation) throw new ApiError('GENERATION_UNAVAILABLE');
    const fingerprint = JSON.stringify(input);
    if (this.generationInput && this.generationInput !== fingerprint)
      throw new ApiError('STATE_CONFLICT', 409);
    this.generationInput = fingerprint;
    return this.once('generate', async () => {
      const epoch = this.identity.getSnapshot().epoch;
      const reference = crypto.randomUUID();
      const controller = new AbortController();
      this.generationController = controller;
      this.update({ generation: { phase: 'sending', reference } });
      try {
        const full = await this.api.generate(input, reference, controller.signal);
        if (!this.identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
        const { product, creative } = this.snapshot.input;
        const reviews = new Map(this.snapshot.reviews);
        reviews.set(full.draft_id, {
          full,
          product: product?.productId === full.product_id ? product : undefined,
          creative: creative?.creativeId === full.creative_id ? creative : undefined,
        });
        this.update({
          reviews,
          dirty: false,
          generation: { phase: 'confirmed', reference, result: full },
          step: 3,
        });
        return full;
      } catch (error) {
        if (this.identity.isCurrent(epoch))
          this.update({
            generation: {
              reference,
              phase: unknownOutcome(error) ? 'unknown' : 'failed',
              error: error instanceof ApiError ? error : new ApiError('INVALID_RESPONSE'),
            },
          });
        throw error;
      }
    });
~~~

**Chno katakhod w katrje3.** Input passed to generate; native state and in-flight map yield same promise for current logical invocation.
**Tbe3 l-blocs b tartib.** once stores deferred Promise before asynchronous callback executes. Generate checks permission/readiness, stable input/reference, epoch and response schema/material then caches full review.
**F runtime w memory.** Microtasks cannot run until synchronous stack returns. Two same-tick calls share the map entry. Workspaces hold maps/reviews as long as store owns them.
**Trace b data synthétique.** Double click same settings while sending sees same logical key. Unknown network result retained; local stop waiting doesn't undo possible draft.
**L-failure li khassek t9der tfesser.** Generating new key when outcome unknown may charge/create again. Browser guard is not durable backend quota reservation. Never force live readiness to test.
**Fin tverify.** [workspace.test.ts](frontend/src/features/proposals/workspace.test.ts).
**Jarrab bo7dek.** Model once using Map and Promise.resolve().then, assert two callers trigger one fake transport.

### Verify current material before gated publish

**Source directe.** [frontend/src/features/proposals/workspace.ts:266–314](frontend/src/features/proposals/workspace.ts#L266).

~~~typescript
  publish(id: string): Promise<Execution> {
    this.guard('ads.manage');
    if (!this.readiness.publication) throw new ApiError('PUBLICATION_UNAVAILABLE');
    return this.once(`publish:${id}`, async () => {
      const review = this.snapshot.reviews.get(id);
      if (!review?.approval || review.approval.status !== 'APPROVED')
        throw new ApiError('REVIEW_UNAVAILABLE');
      const epoch = this.identity.getSnapshot().epoch;
      const reference = crypto.randomUUID();
      const base = await this.api.get(id);
      if (
        !materialMatches(base, review.full) ||
        base.status !== 'APPROVED' ||
        base.version !== review.approval.proposal_version + 2
      )
        throw new ApiError('REVIEW_CHANGED', 409);
      if (!this.identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
      this.put(id, { publication: { phase: 'sending', reference } });
      try {
        const result = await this.api.publish(id, reference);
        if (!this.identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
        if (result.approval_id !== review.approval.approval_id)
          throw new ApiError('INVALID_RESPONSE', 200);
        this.put(id, {
          publication: {
            phase:
              result.status === 'PUBLISHED'
                ? 'confirmed'
                : result.status === 'FAILED'
                  ? 'failed'
                  : 'pending',
            reference,
            result,
          },
        });
        return result;
      } catch (error) {
        if (this.identity.isCurrent(epoch))
          this.put(id, {
            publication: {
              phase: unknownOutcome(error) ? 'unknown' : 'failed',
              reference,
              error: error instanceof ApiError ? error : new ApiError('INVALID_RESPONSE'),
            },
          });
        throw error;
      }
    });
  }
~~~

**Chno katakhod w katrje3.** Draft ID → Promise<Execution> or error.
**Tbe3 l-blocs b tartib.** Check permission/readiness and APPROVED record, fetch base DTO and compare material/status/version, capture epoch, derive command reference, call typed publish and check response approval/phase.
**F runtime w memory.** Client cannot read canonical full persisted snapshot via base GET. Generated materials in same-session memory are transient, hosted release gate false.
**Trace b data synthétique.** Reload wipes rich review, publish blocks earlier even if approved brief status is readable. Unknown network does not transition to Active.
**L-failure li khassek t9der tfesser.** Local fake full preview is not server-side independent review. No optimistic spending activation. Server additionally verifies deterministic hash/policies.
**Fin tverify.** [workspace.test.ts](frontend/src/features/proposals/workspace.test.ts).
**Jarrab bo7dek.** Model v+1 vs v+2 and lost HTTP acknowledgement using controlled fixture, no real write.

### Compare richer result and base DTO

**Source directe.** [frontend/src/features/proposals/contracts.ts:119–129](frontend/src/features/proposals/contracts.ts#L119).

~~~typescript
export function materialMatches(base: Proposal, full: GeneratedProposal) {
  return (
    base.draft_id === full.draft_id &&
    base.product_id === full.product_id &&
    base.creative_id === full.creative_id &&
    base.ad_account_id === full.ad_account_id &&
    base.goal === full.goal &&
    base.budget_centimes === full.budget_centimes &&
    base.instructions === full.instructions
  );
}
~~~

**Chno katakhod w katrje3.** Two validated TypeScript-shaped values are compared, returns boolean.
**Tbe3 l-blocs b tartib.** Match base references/goal/budget/instructions and material invariants present in bodies. Runtime schemas separate from compile types.
**F runtime w memory.** Reference equality on object would reject structurally same data. Explicit scalar checks preserve actual values across API serialization.
**Trace b data synthétique.** Base budget changed by one centime with same ID and label mismatches. Base DTO cannot prove full prior targeting/copy by itself.
**L-failure li khassek t9der tfesser.** From-scratch compare should not call JSON.stringify over unsorted unknown fields, or claim hash equality from partial compare.
**Fin tverify.** [Proposals.test.tsx](frontend/src/features/proposals/Proposals.test.tsx).
**Jarrab bo7dek.** Create fixture pair with one differing attribute; prove expected disabled review state.

### Status action UI with no optimistic remote transition

**Source directe.** [frontend/src/features/campaigns/operations.ts:66–118](frontend/src/features/campaigns/operations.ts#L66).

~~~typescript
  action(id: string, action: 'PAUSE' | 'RESUME'): Promise<StatusAction> {
    this.guard();
    if (!this.readiness.operations) throw new ApiError('OPERATIONS_UNAVAILABLE');
    const taskKey = `action:${id}`;
    const prior = this.snapshot.actions.get(id);
    const task = this.tasks.get(taskKey);
    if (task && (!prior || prior.action === action)) return task as Promise<StatusAction>;
    if (prior && ['sending', 'pending', 'unknown', 'failed'].includes(prior.phase))
      throw new ApiError('STATE_CONFLICT', 409);
    const epoch = this.identity.getSnapshot().epoch;
    const reference = crypto.randomUUID();
    this.putAction(id, { action, reference, phase: 'sending' });
    const pending = Promise.resolve().then(async () => {
      let sent = false;
      try {
        const fresh = await this.api.campaign(id);
        if (!this.identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
        if (
          fresh.status === 'RECONCILIATION_REQUIRED' ||
          fresh.upstream_state_warning ||
          !['ACTIVE', 'PAUSED', 'PUBLISHED'].includes(fresh.status)
        )
          throw new ApiError('STATE_CONFLICT', 409);
        sent = true;
        const response = await this.api.action(id, action, reference);
        if (!this.identity.isCurrent(epoch)) throw new ApiError('CANCELLED');
        const result = response.data;
        const desired = action === 'PAUSE' ? 'PAUSED' : 'ACTIVE';
        const confirmed =
          response.status === 200 &&
          result.campaign.status === desired &&
          result.campaign.external_status === desired &&
          !result.campaign.upstream_state_warning;
        this.putAction(id, {
          action,
          reference,
          phase: confirmed ? 'confirmed' : 'pending',
          result,
        });
        return result;
      } catch (error) {
        if (this.identity.isCurrent(epoch))
          this.putAction(id, {
            action,
            reference,
            phase: sent && unknownOutcome(error) ? 'unknown' : 'failed',
            error: error instanceof ApiError ? error : new ApiError('INVALID_RESPONSE'),
          });
        throw error;
      }
    });
    this.tasks.set(taskKey, pending);
    return pending;
~~~

**Chno katakhod w katrje3.** Campaign ID and action enum → promise of typed status action or error.
**Tbe3 l-blocs b tartib.** Guard readiness/capability, associate attempted reference/stable state, call API, validate result and distinguish pending/unknown/failure. Observe campaign separately where needed.
**F runtime w memory.** Browser state map holds per-action/campaign progress; authorized response may arrive after identity epoch changes. Query invalidation doesn't fabricate external status.
**Trace b data synthétique.** Resume suppressed when gate false. Fake active status response still constrained by observed current state and local execution uncertainty.
**L-failure li khassek t9der tfesser.** A loading chip is not ad status, and a failed fetch is not definite remote rejection. Do not enable speculative automatic action retries.
**Fin tverify.** [monitoring.test.ts](frontend/src/features/campaigns/monitoring.test.ts).
**Jarrab bo7dek.** Model UI reducer transitions for confirmed action vs timeout vs 403.

### Incremental bytes to canonical frames

**Source directe.** [frontend/src/features/assistant/sse.ts:28–94](frontend/src/features/assistant/sse.ts#L28).

~~~typescript
  push(bytes: Uint8Array) {
    try {
      this.feed(this.decoder.decode(bytes, { stream: true }));
    } catch (error) {
      throw error instanceof ApiError ? error : new ApiError('INVALID_RESPONSE');
    }
  }
  finish() {
    try {
      this.feed(this.decoder.decode());
    } catch {
      throw new ApiError('INVALID_RESPONSE');
    }
    // A final CR terminates a line, but an unterminated data frame is discarded.
    if (this.buffer.endsWith('\r')) {
      this.line(this.buffer.slice(0, -1));
      this.buffer = '';
    }
  }
  private feed(text: string) {
    this.total += text.length;
    if (this.total > this.limits.maxStreamChars) throw new ApiError('INVALID_RESPONSE');
    this.buffer += text;
    while (true) {
      const index = this.buffer.search(/[\r\n]/);
      if (index < 0 || (this.buffer[index] === '\r' && index === this.buffer.length - 1)) break;
      const width = this.buffer[index] === '\r' && this.buffer[index + 1] === '\n' ? 2 : 1;
      const line = this.buffer.slice(0, index);
      this.buffer = this.buffer.slice(index + width);
      this.line(line);
    }
    if (this.buffer.length + this.frameChars > this.limits.maxFrameChars)
      throw new ApiError('INVALID_RESPONSE');
  }
  private line(line: string) {
    this.frameChars += line.length + 1;
    if (this.frameChars > this.limits.maxFrameChars) throw new ApiError('INVALID_RESPONSE');
    if (!line) {
      if (this.data.length) {
        if (++this.frames > this.limits.maxFrames) throw new ApiError('INVALID_RESPONSE');
        const frame = { id: this.id, event: this.event, data: this.data.join('\n') };
        const signature = JSON.stringify([frame.event, frame.data]);
        if (!frame.id || frame.id.includes('\0')) throw new ApiError('INVALID_RESPONSE');
        const prior = this.seen.get(frame.id);
        if (prior !== undefined && prior !== signature) throw new ApiError('INVALID_RESPONSE');
        if (prior === undefined) {
          this.seen.set(frame.id, signature);
          this.dispatch(frame);
        }
      }
      this.data = [];
      this.id = '';
      this.event = '';
      this.frameChars = 0;
      return;
    }
    if (line.startsWith(':')) return;
    const colon = line.indexOf(':');
    const name = colon < 0 ? line : line.slice(0, colon);
    let value = colon < 0 ? '' : line.slice(colon + 1);
    if (value.startsWith(' ')) value = value.slice(1);
    if (name === 'data') this.data.push(value);
    else if (name === 'event') this.event = value;
    else if (name === 'id') this.id = value;
    // Standard unknown SSE fields (including retry) never trigger resubmission.
  }
}
~~~

**Chno katakhod w katrje3.** Class push/finish/feed/line consumes Uint8Array chunks and calls frame receiver.
**Tbe3 l-blocs b tartib.** Decode streaming UTF-8, append buffer, split LF/CRLF and blank line frames, aggregate data, validate event/id and total/frame ceilings; handle duplicates/malformed according to source.
**F runtime w memory.** One chunk can split accented character or CRLF. Decoder keeps incomplete bytes between calls, buffer retains incomplete line; seen map bounds replay evidence.
**Trace b data synthétique.** Read two chunks where line/data split multibyte. Event not delivered until blank separator. Conflicting duplicate event ID must be rejected according to parser.
**L-failure li khassek t9der tfesser.** Use TextDecoder stream mode, not chunk.toString split into fully parsed JSON. Full protocol validates operation separately in workspace.
**Fin tverify.** [sse.test.ts](frontend/src/features/assistant/sse.test.ts).
**Jarrab bo7dek.** Write tiny decoder with fake split UTF-8 and compare output under partial EOF.

### Observe authenticated stream without confusing work identity

**Source directe.** [frontend/src/features/assistant/workspace.ts:159–252](frontend/src/features/assistant/workspace.ts#L159).

~~~typescript
  private async listen(thread: string, attempt: Attempt) {
    const epoch = this.identity.getSnapshot().epoch;
    const controller = new AbortController();
    this.streams.set(thread, controller);
    const current = () =>
      this.identity.isCurrent(epoch) &&
      this.snapshot.attempts.get(thread)?.reference === attempt.reference;
    let done = false;
    const parser = new SseParser((frame) => {
      if (!current()) throw new ApiError('CANCELLED');
      const existing = this.snapshot.attempts.get(thread)!;
      const value = decodeFrame(frame, existing.operationId);
      if (done) throw new ApiError('INVALID_RESPONSE');
      this.update(thread, { operationId: value.operation_id });
      if (value.type === 'error')
        this.update(thread, {
          error: new ApiError(
            value.data.error.code,
            0,
            value.data.request_id,
            value.data.error.details,
          ),
        });
      else if (
        value.type === 'text' ||
        value.type === 'proposal_ready' ||
        value.type === 'recommendation_ready'
      ) {
        if (value.type !== value.data.event) throw new ApiError('INVALID_RESPONSE');
        this.update(thread, {
          result: decodeResult(attempt.input.intent, value.data, attempt.input),
          display: value.data.display,
        });
      } else if (value.type === 'done') {
        done = true;
        const now = this.snapshot.attempts.get(thread)!;
        const phase =
          value.data.poll_required || value.data.status === 'RUNNING'
            ? 'pending'
            : value.data.status === 'COMPLETED' && now.result && !now.error
              ? 'completed'
              : value.data.status === 'FAILED' && now.error
                ? 'failed'
                : 'pending';
        this.update(thread, { phase });
      }
    });
    try {
      await this.api.client.stream(`/api/v1/assistant/threads/${thread}/messages`, {
        body: attempt.input,
        idempotencyKey: attempt.reference,
        signal: controller.signal,
        deadlineMs: assistantTransport.deadlineMs,
        onHeaders: (headers) => {
          if (!current()) throw new ApiError('CANCELLED');
          const id = headers.get('X-Assistant-Operation-ID');
          if (id !== null) {
            const parsed = uuid.safeParse(id);
            if (!parsed.success) throw new ApiError('INVALID_RESPONSE');
            this.update(thread, { operationId: parsed.data });
          }
        },
        onChunk: (chunk) => parser.push(chunk),
        onEnd: () => parser.finish(),
      });
      if (current() && !done)
        this.update(thread, {
          phase: this.snapshot.attempts.get(thread)?.operationId ? 'pending' : 'unknown',
        });
    } catch (error) {
      if (current()) {
        const safe = error instanceof ApiError ? error : new ApiError('INVALID_RESPONSE');
        const accepted = this.snapshot.attempts.get(thread)?.operationId;
        const rejection = !accepted && safe.status >= 400 && safe.status < 500;
        this.update(thread, {
          phase: rejection ? 'failed' : accepted ? 'pending' : 'unknown',
          error: safe,
        });
      }
    } finally {
      if (this.streams.get(thread) === controller) this.streams.delete(thread);
      if (current()) {
        this.update(thread, { listening: false });
        const now = this.snapshot.attempts.get(thread);
        if (
          now?.operationId &&
          now.phase === 'pending' &&
          this.active === thread &&
          document.visibilityState === 'visible'
        ) {
          await this.recover(thread).catch(() => {});
        }
      }
    }
~~~

**Chno katakhod w katrje3.** Listen gets thread and reference/attempt → updates workspace state and recovery metadata.
**Tbe3 l-blocs b tartib.** Track abort controller and epoch, parse header operation ID, validate correlated frames and event state sequence, handle error/done and incomplete EOF with operation observation.
**F runtime w memory.** Callbacks can arrive before React render, each state update immutable map. Aborting stream stops observation, durable work can continue.
**Trace b data synthétique.** Transport lost after header, stored attempt retains op id; recovery GET of current epoch can display result. Unknown duplicate frame must not mutate render silently.
**L-failure li khassek t9der tfesser.** Stop listening shouldn't create a replacement message. Validate identity after async read and before updating store.
**Fin tverify.** [workspace.test.ts](frontend/src/features/assistant/workspace.test.ts).
**Jarrab bo7dek.** Mock status then truncated stream and fake durable completed GET, check only one POST.

### Browser route evidence compared with fixture injection

**Source directe.** [frontend/tests/acceptance.spec.ts:367–458](frontend/tests/acceptance.spec.ts#L367).

~~~typescript
test('route regression: missing host preserves distinct access context without data requests', async ({
  page,
}) => {
  const requests: string[] = [];
  page.on('request', (request) => {
    const path = new URL(request.url()).pathname;
    if (path.startsWith('/api/v1/') || path.startsWith('/meta/connections')) requests.push(path);
  });
  const records = [];
  for (const [path, title, requirement] of [
    ['/connections', 'Connections', 'Before connecting an advertising account'],
    ['/campaigns', 'Campaigns', 'Your campaign workspace'],
    ['/campaigns/new', 'Campaign studio', 'What you need to prepare a proposal'],
    [`/campaigns/${campaignId}`, 'Campaign detail', 'Before opening this campaign'],
    [`/proposals/${campaignId}`, 'Proposal review', 'Evidence required for review'],
    ['/analytics', 'Analytics', 'How reporting becomes available'],
    ['/assistant', 'Assistant', 'A focused assistant with your campaign context'],
    ['/notifications', 'Notifications', 'Your notification feed'],
  ]) {
    await page.goto(path!);
    await expect(page.getByRole('heading', { name: title!, exact: true })).toBeVisible();
    await expect(page.getByRole('heading', { name: requirement!, exact: true })).toBeVisible();
    await expect(page.getByRole('link', { name: 'View workspace setup' })).toBeVisible();
    records.push({ path, title, requirement, mode: 'BLOCKED: missing trusted host' });
    if (['/connections', '/campaigns', '/analytics'].includes(path!)) {
      await page.screenshot({
        path: `../docs/verification/evidence/frontend/after-${path!.slice(1)}.png`,
        fullPage: true,
      });
    }
  }
  expect(requests).toEqual([]);
  writeFileSync(
    '../docs/verification/evidence/frontend/routes-after-blocked.json',
    JSON.stringify(records, null, 2),
  );
});

test('route regression: distinct authenticated workflows and their precise API calls survive hard reload', async ({
  page,
}) => {
  test.setTimeout(60_000);
  await host(page);
  const calls = await fixtures(page);
  const cases = [
    {
      path: '/dashboard',
      heading: 'Your next move.',
      content: 'No campaign selected',
      api: '/api/v1/campaigns',
    },
    {
      path: '/connections',
      heading: 'Connected, with care.',
      content: 'Currency isn’t supported',
      api: '/meta/connections/ad-accounts',
    },
    {
      path: '/campaigns',
      heading: 'Campaigns, in context.',
      content: 'Business status',
      api: '/api/v1/campaigns',
    },
    {
      path: '/campaigns/new',
      heading: 'An idea, with intention.',
      content: 'Proposal chapters',
      api: '/meta/connections/ad-accounts',
    },
    {
      path: `/campaigns/${campaignId}`,
      heading: 'Campaign',
      content: 'Current state',
      api: `/api/v1/campaigns/${campaignId}`,
    },
    {
      path: `/proposals/${campaignId}`,
      heading: 'Read every detail.',
      content: 'Full proposal review unavailable',
      api: `/api/v1/campaign-proposals/${campaignId}`,
    },
    {
      path: '/analytics',
      heading: 'Evidence, in perspective.',
      content: 'Choose a shown authorized campaign',
      api: '/api/v1/analytics/campaigns',
    },
    {
      path: `/assistant/${threadId}`,
      heading: 'An answer, with context.',
      content: 'Assistant request controls',
      api: `/api/v1/assistant/threads/${threadId}`,
~~~

**Chno katakhod w katrje3.** Playwright fixtures and target artifact → browser assertions and categorized behavior.
**Tbe3 l-blocs b tartib.** Navigate multiple paths, inspect unique headings/navigation controls and specific request routes, repeat deep reload. Error states use controlled browser fixture and acceptance data.
**F runtime w memory.** Built browser runs actual JS against test transport distinctions. Screenshots show pixels not server financial proof. Role and missing host tests exercise different code paths.
**Trace b data synthétique.** Three pages under absent host may share gate, route-specific context must still distinguish. Authenticated fixture reports exactly scoped data.
**L-failure li khassek t9der tfesser.** Don't count green harness as live host/Meta integration. Keep fixture injection away from normal production build artifact.
**Fin tverify.** [PFE_DEMO.md](frontend/docs/PFE_DEMO.md).
**Jarrab bo7dek.** Write Playwright test for direct route, reload and aborted old seller response without live provider.

### Separate available chart segments

**Source directe.** [frontend/src/features/analytics/Trends.tsx:19–47](frontend/src/features/analytics/Trends.tsx#L19).

~~~typescript
export function segments(rows: Analytics[], read: (row: Analytics) => Metric) {
  const result: Point[][] = [];
  let current: Point[] = [];
  let previous: string | undefined;
  for (const row of rows) {
    const metric = read(row);
    if (previous && nextUtcDay(previous) !== row.date_start) {
      if (current.length) result.push(current);
      current = [];
    }
    if (
      metric.status === 'UNAVAILABLE' ||
      metric.value === null ||
      typeof metric.value !== 'number' ||
      !Number.isSafeInteger(metric.value)
    ) {
      if (current.length) result.push(current);
      current = [];
    } else
      current.push({
        day: row.date_start,
        value: metric.value,
        estimated: metric.status === 'ESTIMATED',
      });
    previous = row.date_start;
  }
  if (current.length) result.push(current);
  return result;
}
~~~

**Chno katakhod w katrje3.** Series points and date ordering → valid chart segments for plotting.
**Tbe3 l-blocs b tartib.** Inspect metric evidence and break line at unavailable points instead of interpolating data. Render table/label according to actual component code.
**F runtime w memory.** React derives array/segments on render from normalized runtime JSON; numeric chart coordinate is display projection, not DB money storage.
**Trace b data synthétique.** Days 1 and 3 measured, day 2 missing: chart must visually break, not show fabricated middle value.
**L-failure li khassek t9der tfesser.** Avoid JS truthy checks for 0. A decimal display transformation not source money rounding.
**Fin tverify.** [semantics.test.ts](frontend/src/features/analytics/semantics.test.ts).
**Jarrab bo7dek.** Use 4 points including measured zero and null; compare segmented polyline and accessible values.

### Scoped polling and visible-tab admissions

**Source directe.** [frontend/src/features/notifications/queries.ts:8–31](frontend/src/features/notifications/queries.ts#L8).

~~~typescript
export function useNotifications(unreadOnly = false, cursor?: string) {
  const { api, identity } = useRuntime();
  const snapshot = useIdentity(),
    scope = useScope(),
    visible = usePageVisible();
  return useQuery({
    queryKey: [...scope, 'notifications', unreadOnly, cursor ?? null],
    enabled:
      snapshot.phase === 'authenticated' &&
      identity.has('ads.read') &&
      (!cursor || uuid.safeParse(cursor).success),
    queryFn: ({ signal }) => {
      const params = new URLSearchParams();
      if (unreadOnly) params.set('unread_only', 'true');
      if (cursor) params.set('cursor', uuid.parse(cursor));
      return api.request(`/api/v1/notifications${params.size ? '?' + params : ''}`, {
        schema: notificationPage,
        signal,
      });
    },
    refetchInterval: visible ? notificationPolicy.pollIntervalMs : false,
    refetchIntervalInBackground: false,
  });
}
~~~

**Chno katakhod w katrje3.** Optional unread filter/cursor → TanStack Query result.
**Tbe3 l-blocs b tartib.** Compute query key from identity scope and filters; enable only authenticated ads.read + valid cursor. Construct exact query params, pass abort signal, polling only while visible.
**F runtime w memory.** Hooks execute across renders; query client owns cache and inflight signal. Cached page isn't total, stale scope clearing outside local query.
**Trace b data synthétique.** Page hidden -> poll interval false. Seller change and cursor produce different cache namespace; current renderer sees its own allowed data only.
**L-failure li khassek t9der tfesser.** Avoid infinite polling storms and mixed identity cache. Server imposes independent Redis admission and seller scoping.
**Fin tverify.** [Notifications.test.tsx](frontend/src/features/notifications/Notifications.test.tsx).
**Jarrab bo7dek.** Test visible/hidden state with fake timers and ensure stale cursor invalid disables query.

### Versioned confirmation and uncertain response

**Source directe.** [frontend/src/features/admin/Controls.tsx:45–80](frontend/src/features/admin/Controls.tsx#L45).

~~~typescript
  async function confirm() {
    if (!review || inFlight.current) return;
    inFlight.current = true;
    const epoch = identity.getSnapshot().epoch;
    setBusy(true);
    setError(undefined);
    setMessage('');
    try {
      if (!identity.getSnapshot().session?.isPlatformAdmin || !identity.has('ads.admin'))
        throw new ApiError('FORBIDDEN', 403);
      await api.request('/api/v1/admin/meta-write-control', {
        method: 'PUT',
        body: { disabled: review.disabled, expected_version: review.version },
        schema: controlSchema,
      });
      if (!identity.isCurrent(epoch) || !mounted.current) return;
      setReview(undefined);
      await control.refetch();
      if (identity.isCurrent(epoch) && mounted.current)
        setMessage('The authoritative global control state was refreshed.');
    } catch (failure) {
      if (!identity.isCurrent(epoch) || !mounted.current) return;
      setReview(undefined);
      setError(failure);
      await control.refetch();
      if (identity.isCurrent(epoch) && mounted.current)
        setMessage(
          failure instanceof ApiError && failure.status === 409
            ? 'The version changed. Review the fresh state and confirm a new action; nothing was automatically reapplied.'
            : 'The update outcome is not confirmed. Review the fresh global state before another action.',
        );
    } finally {
      inFlight.current = false;
      if (identity.isCurrent(epoch) && mounted.current) setBusy(false);
    }
  }
~~~

**Chno katakhod w katrje3.** UI current reviewed state and inFlight/mounted refs, no external caller args.
**Tbe3 l-blocs b tartib.** Suppress duplicate callback immediately, capture epoch, verify dual authorities, PUT reviewed disabled/expected_version, refresh authoritative read on success or error if still current.
**F runtime w memory.** Refs mutable inside handler, state updates scheduled next render; disabling button alone may miss same-tick events without inFlight guard.
**Trace b data synthétique.** Review v3 then another actor moves to v4; response 409 refetch state, new explicit review required, no auto apply. Old session result discarded.
**L-failure li khassek t9der tfesser.** Do not optimistic update global control on best effort. Backend version/privilege independent of UI. Read-after-failure possible even if PUT effect unknown.
**Fin tverify.** [Controls.test.tsx](frontend/src/features/admin/Controls.test.tsx).
**Jarrab bo7dek.** Design two overlapping confirm callbacks under fake fetch and prove only one PUT.

<a id="test-evidence"></a>

## L3aqd bin source w tests

P00–P24 katban f expected runtime and validation, machi feature checklist. P00 hiya source d named policy contracts; verify actual fixture reads settings instead of copying thresholds. P01 locked dependencies and process image commands are separately observable via correct interpreter. P02 middleware and validation cards, P03 session plus migration, P04 authority, P05 value object and pure decisions. P06–P08 adapters and lifecycle. P09–P14 atomic intent and provider effects. P15–P18 worker/analytics/diagnosis/assistant. P19–P23 controls, safety telemetry/release/recovery. P24 handoff test checks docs artifact truth; passing documentation checks cannot establish requested publisher state. F01–F05 browser cards include separate code/runtime and controlled browser assertions.

### Mini-exercice P00/P01/P24

Dir invariant named threshold w trace fin test fixture kayresolve Settings; change only value inside fake settings with approved test design. A linter can pass a project that doesn't run with system Python venv, so inspect runner context. For P24 compare current paths in README m3a git ls-files output: untracked script kayn f machine may be absent at checkout. Mark source existing/trackable/deploy-integrated separately. Chof [P24 documentation tests](tests/test_p24_documentation.py), [locked environment](pyproject.toml), and [CI](.github/workflows/ci.yml). This is check on reproducibility and docs, no production roll out.

### Three event queues in one flow

~~~mermaid
flowchart LR
  A[Browser Promise microtask] --> B[ASGI socket and event loop]
  B --> C[SQL receipt committed]
  C --> D[Tracked asyncio task]
  D --> E[SSE observational stream]
  F[Beat scheduler] --> G[Redis broker]
  G --> H[Celery task process]
  H --> I[SQL observation]
~~~

L-arrow bin receipt w asyncio howa call in same process, crash can leave receipt pending. Arrow Beat/Redis is wire delivery to another process. Promise microtask JS is local resumed stack, abort client doesn't veto already-made SQL writes. Trying to share AsyncSession across these boundaries mixes process semantics and resource ownership.

### Two state tables to reproduce on paper

| Last completed application instruction | Python local object | SQL durable state | External fact |
|---|---|---|---|
| prepare staged, commit pending | preparation created True | previous draft state until commit | no new call |
| commit claim success | claim claimed True | EXECUTING | may still be untouched |
| returned complete result, final commit pending | validated external ids in entity | previous row may still show executing | provider replied with side-effect evidence |
| final commit response lost | application raised ambiguity/failure | read actual DB state | provider independent |
| final HTTP output lost | Python could have finished request | completed if commit observed | read via observation, keep key |

| Setup | Wire event | Client projection | Retry rule |
|---|---|---|---|
| browser has old epoch | old response 200 arrives | result dropped | scope check, no effect inference |
| stream opened | error then done FAILED | show failure, verify receipt | no replay new operation automatically |
| post publish timed out | no complete response | unknown | observe, preserve intent identity |
| request explicitly denied before dispatch | typed failure and zero fake call | known validation error in fixture | fix fresh input based on evidence |

### Tfrre9 f debugging

F failure phase 3, service can have changed execution object in memory and provider state durable by another system. Application test with fake commit object proves caller ordering. Integration test with real isolated SQL proves row changes and rollback. Contract fake validates wire operation and ids. Full route with deployed host/provider needs separate acceptance. Khtar l-level 3la 7sab causal claim rather than promoting any interesting PASS.

### Test functions w exact assertions

#### test_consuming_approval_retains_decision_actor_and_time

**Preuve f source.** [tests/unit/campaigns/test_publication_audit_regressions.py:19–40](tests/unit/campaigns/test_publication_audit_regressions.py#L19).
**Ach kaythbet.** Fixture approved, _consume and from_persistence. Check actor + timestamp, correct consumed status, old object still approved. Katprove reconstruction integrity, ma katprovech remote Meta.

~~~python
def test_consuming_approval_retains_decision_actor_and_time(settings: Settings) -> None:
    _, approval = approved_fixture(settings)
    consumed = approval._consume()
    assert consumed.status is ApprovalStatus.CONSUMED
    assert consumed.decided_by == approval.decided_by
    assert consumed.decided_at == approval.decided_at
    assert approval.status is ApprovalStatus.APPROVED
    assert approval.requested_by is not None
    restored = ApprovalRequest.from_persistence(
        approval_id=consumed.approval_id,
        seller_id=consumed.seller_id,
        campaign_id=consumed.campaign_id,
        payload_hash=consumed.payload_hash,
        requested_at=consumed.requested_at,
        expires_at=consumed.expires_at,
        requested_by=approval.requested_by,
        proposal_version=consumed.proposal_version,
        status=consumed.status,
        decided_by=consumed.decided_by,
        decided_at=consumed.decided_at,
    )
    assert restored == consumed
~~~

#### test_final_dispatch_rechecks_named_stock_minimum

**Preuve f source.** [tests/unit/campaigns/test_publication_audit_regressions.py:45–66](tests/unit/campaigns/test_publication_audit_regressions.py#L45).
**Ach kaythbet.** Prepare and claim f fixture then change stock relative l named min. Assert failed under min and len(gateway.calls)=0, equality+above positive fixture paths.

~~~python
async def test_final_dispatch_rechecks_named_stock_minimum(settings: Settings, offset: int) -> None:
    item, approval = approved_fixture(settings)
    context = Context(stock=settings.MIN_STOCK_UNITS_TO_ADVERTISE)
    publisher, _, gateway, _ = service(settings, item, approval, context=context)
    now = datetime.now(UTC)
    prepared = await publisher.prepare(
        seller_id=item.seller_id,
        actor_id=uuid4(),
        draft_id=item.draft_id,
        idempotency_key="audit-stock",
        now=now,
    )
    await publisher.claim(
        seller_id=item.seller_id, execution_id=prepared.execution.execution_id, now=now
    )
    context.stock = settings.MIN_STOCK_UNITS_TO_ADVERTISE + offset
    result = await publisher.dispatch(
        seller_id=item.seller_id, execution_id=prepared.execution.execution_id, now=now
    )
    expected = ExecutionStatus.FAILED if offset < 0 else ExecutionStatus.PUBLISHED
    assert result.status is expected
    assert len(gateway.calls) == (0 if offset < 0 else 1)
~~~

#### test_publication_exception_in_every_phase_is_counted_once

**Preuve f source.** [tests/unit/campaigns/test_publication_audit_regressions.py:73–125](tests/unit/campaigns/test_publication_audit_regressions.py#L73).
**Ach kaythbet.** Inject application exception f prepare/claim/dispatch and each commit. Assert one failure metric increment. Counter test doesn't produce SQL or remote guarantee.

#### test_ambiguous_timeout_keeps_approval_for_reconciliation

**Preuve f source.** [tests/unit/campaigns/test_publish_preconditions.py:567–589](tests/unit/campaigns/test_publish_preconditions.py#L567).
**Ach kaythbet.** Fake gateway raises typed timeout after allowed publication path. Inspect execution and approval after exception classification. Fake provider writes separately required if testing duplicate external objects.

#### test_one_material_byte_change_invalidates_an_approved_payload

**Preuve f source.** [tests/security/test_approval_tampering.py:17–43](tests/security/test_approval_tampering.py#L17).
**Ach kaythbet.** Hash material then change one byte. Same format ma kaykafich; validates exact payload approval equality.

~~~python
def test_one_material_byte_change_invalidates_an_approved_payload() -> None:
    seller_id, draft_id, actor_id, now = uuid4(), uuid4(), uuid4(), datetime.now(UTC)
    payload = {"budget_centimes": 5000, "headline": "Original"}
    approval = ApprovalRequest(
        approval_id=uuid4(),
        seller_id=seller_id,
        campaign_id=draft_id,
        payload_hash=execution_payload_hash(payload),
        requested_at=now,
        expires_at=now + timedelta(minutes=1),
        requested_by=actor_id,
        proposal_version=1,
    )
    approved = decide_approval_request(
        approval, approver_id=actor_id, approved=True, decided_at=now
    )
    assert approved.status is ApprovalStatus.APPROVED
    assert validate_exact_payload_approval(
        approved, seller_id, draft_id, execution_payload_hash(payload), now
    ).allowed
    assert not validate_exact_payload_approval(
        approved,
        seller_id,
        draft_id,
        execution_payload_hash(payload | {"headline": "Modified"}),
        now,
    ).allowed
~~~

#### test_connection_failure_after_vault_store_revokes_new_reference

**Preuve f source.** [tests/unit/meta/test_token_vault.py:166–213](tests/unit/meta/test_token_vault.py#L166).
**Ach kaythbet.** Fake vault stores then repository fails connection update. Assert local compensation call. Final commit failure outside use case different scenario.

#### test_oauth_state_rejects_noncanonical_signature_aliases

**Preuve f source.** [tests/unit/meta/test_token_vault.py:216–223](tests/unit/meta/test_token_vault.py#L216).
**Ach kaythbet.** Verify canonical encoded signatures and reject aliases even if decoded bytes equivalent, not using real state from provider.

#### test_context_returns_no_partial_result_when_one_required_read_fails

**Preuve f source.** [tests/contract/internal/test_catalog_contract.py:274–302](tests/contract/internal/test_catalog_contract.py#L274).
**Ach kaythbet.** Inject failure among typed reads. Context can't return partial authority. Test doesn't prove canceled sibling network request unless explicit assertion.

#### test_context_rejects_foreign_facts_from_a_replacement_reader

**Preuve f source.** [tests/contract/internal/test_catalog_contract.py:195–230](tests/contract/internal/test_catalog_contract.py#L195).
**Ach kaythbet.** Inject foreign scope even through same test interface, verify context validation doesn't trust arbitrary adapter output.

#### test_zero_spend_does_not_erase_contribution

**Preuve f source.** [tests/unit/analytics/test_profitability.py:112–120](tests/unit/analytics/test_profitability.py#L112).
**Ach kaythbet.** Spend zero forces ROAS unavailable where denominator zero. Contribution amount can still be computed under known data. Unit proof exact result given facts.

~~~python
def test_zero_spend_does_not_erase_contribution(settings: Settings) -> None:
    result = calculate_profitability(
        spend_centimes=0,
        meta_purchase_value_centimes=0,
        commerce=(CommerceEvidence(day(settings), 0),),
        minimum_rate_sample=settings.MIN_ORDERS_FOR_RATE_CONFIDENCE,
    )
    assert result.delivered_order_roas.reason == MetricReason.ZERO_AD_SPEND
    assert result.estimated_contribution_centimes.value == 700_000
~~~

#### test_cross_cohort_bad_reversal_cannot_cancel_out

**Preuve f source.** [tests/unit/analytics/test_profitability.py:191–200](tests/unit/analytics/test_profitability.py#L191).
**Ach kaythbet.** Two cohorts can hide negative inconsistency if naive total sum. Domain refuses invalid facts before aggregate.

#### test_admin_requires_both_explicit_capability_and_platform_flag

**Preuve f source.** [tests/api/test_admin_controls.py:86–109](tests/api/test_admin_controls.py#L86).
**Ach kaythbet.** ASGI fixture auth tests boolean conjunction. A valid tenant ads admin not enough for global switch. Does not prove hosted identity integration.

#### test_stream_errors_are_canonical_and_persisted

**Preuve f source.** [tests/api/test_assistant_sse.py:100–121](tests/api/test_assistant_sse.py#L100).
**Ach kaythbet.** Synthetic failing action after stream started, parse error frame and durable fixture result. HTTP transport status differs from business underlying result.

#### test_real_asgi_disconnect_preserves_dispatch_then_reconnects_without_duplicate

**Preuve f source.** [tests/api/test_assistant_sse.py:124–183](tests/api/test_assistant_sse.py#L124).
**Ach kaythbet.** ASGI disconnect event under controlled integrations; observe tracked task and same-key replay. Not process restart proof, no external provider evidence inferred.


## Qra l-code b breakpoints w predictions

### 1. Config error avant import effect
Khdem b factory f fixture only. Qbel ma tcali, khezen names dyal 2 champs req li baghi tf9ed. T9der ttesti f Pydantic settings instance li ma kat9rach env réel. Ila l-exception kayn fiha value raw, nta katfout redaction boundary. Ila khlja after creation, 7edded wach validator f factory wla delayed adapter loading. Mat9issch remote service f test li l’objectif dyalo parsing.

### 2. Mix-up dyal request context
Dir juj tasks: A kayset request_id R1 w kaywait Event, B kayset R2 w kaykmmel. Mlli A trj3, chno kayn f ContextVar? Hna t9der tvalidi isolation d tasks. Mlli txls, verify reset restoring entry context. Test with mutable global gha yb9a R2 f A, hadchi mochkil evidence, hatta ila business result independent. Scope header ma kay3tich capability.

### 3. Limiter check w DB lookup
A verified request with ads.read but quota exhausted: tbe3 which dependency fails before application call. Logs kaynin classified limited. Qelleb wach repository called, qbel ma tshouf HTTP 429. If invalid UUID with no valid token, dependency resolution order mashi same across argument layouts; use known actual registered handler and test separately. Expected canonical shape based actual failure branch present.

### 4. Wrong seller in callback of reader
Fake read ky3ti object type valid w UUID product correct, seller B. Ila code checks IDs b product only, A y9der ysta3mel facts dyal B. L-order of checks in source returns concealment scope first. In your clone-like pure workshop, assert no result object despite three correct feeds. Pick bit of code where this state turns exception. Katfhem why checking host route identity does not excuse inbound adapter data validation.

### 5. Money compared after parse
Calculate exact 0.29 using binary float int conversion and Decimal ratio. Be aware `int(0.29*100)` example executes 28 in common CPython IEEE754. Compare to 29. Repo rejects bool and fractional centime rather than rounding. Then try currency "USD" same amount. It's Money shape valid under general constructor but business layer MAD typically rejects cross-currency. Output math valid in one layer, failure in policy.

### 6. Draft CAS stale
Use two local copies with version 1. Change state with A and commit, then try B update with version 1. In pure model detect cmp mismatch. In SQL test row lock/constraint proof takes separate sessions and deterministic barrier. Don't share one AsyncSession: identity map may mask concurrent visibility. Advance version exactly once, record actor decision metadata in preservation model.

### 7. Verify approval against old time
Clock fixed UTC. At expires_at boundary body still valid, permission still granted, seller still matched, hash still equal. Expect lifecycle failure. Write conditional branch `now >= expiry` in toy then compare with source. Parame clock means test no sleep, avoids flaky times. Check error doesn't suggest creating a new provider write under old intent.

### 8. Local revoke then vault exception
Pretend `revoke_local` returned V1 and commit succeeds. Vault returns controlled failure. Query same connection later still locally revoked. Test asserts durable scope state via mock session assumption then separate disposable SQL if verifying commit. Rollback after external cleanup not same effect. Remind startup adapter owner full token lifecycle and KMS unverified.

### 9. Stable key and raw body
Prepare synthetic body with decimal exact amount, normalize to typed payload. Two successful digest runs with keys sorted create same hash. If provider wire body field idempotency key added next, don't silently include per-request time or generate random key per resend. Repo application holds stable key for execution; operator reconciliation reads fingerprint external and maps result to existing ID.

### 10. Diagnose graph step counter
On fake graph, load -> strategy -> validate -> strategy -> validate -> approval -> END. How many provider calls? Jouj. How many nodes executed? Sitta. Error can stop earlier without confirming model billed, but timed-out call might cost. Use approved fixture request metadata and per-attempt outcomes as tests. Separate cap on graph recursion, retry counter and actual timeout.

### 11. Usage failed before persistence
Fake provider returns valid usage counts and bad copy. First await returns LlmResponse, observer metric may increment, second node rejects output. Draw table: tokens used 120/40, booked draft usage zero, accepted draft none. Do not derive total financially from table of successful drafts only. Design record of start/accepted/reject/unknown states and owner scope, simulate competing requests and failure while settling.

### 12. Preserve partial IDs
Fake mutation result campaign+adset, missing final ad. Which parts stored? Follow `_finish_partial` and map returned external identifiers. If typed validation rejects before normalized result, there may be less evidence available, but still ambiguous. Bounded negative returns vs absence proof distinction. If gateway says complete wrong status, already validated PAUSED or invalid as schema exact. Inspect current state not raw HTTP 200.

### 13. Dead worker and lease owner
Imagine A starts at 10:00 with owner token T-A, TTL 10 sec. B takes at 10:00:11. A calls RELEASE at 10:00:12. Predicate compare false, B still holds. Both may read since old A kept doing work. SQL same observation bucket uniqueness. If another bucket, both can persist different captures, summarizer chooses current compatible reporting row. Distinguish script atomic and authoritative facts.

### 14. Exact source revision replay
Fake Orders snapshot includes corrected returned cents for a cohort D from revision 1 to 2. Unit expected net decreased. Change timestamps so old source arrives late, revision preference not mere arrival order. Use source select ordering and evidence coverage before predicting arithmetic. If contract unaligned campaign/timezone, reason remains explicit unavailable. Map diagnostic reads only to scope allowed campaign.

### 15. Reservation safety with uncertain outcome
Analysis reserves up to X then commits. On interrupt after provider work starts, library may not return usage. Conceptually 'uncertain' != zero. Repo shields persistence preparation when possible with conservative reservation for this use case. If SQL fails too, cannot claim settlement persisted. Draw two errors and expected DB states. Separate provider invoice evidence from model advice output.

### 16. Stream fragmentation experiment
Predict fields if event lines data lines arrive in several chunks, blank line split CRLF. Keep decoder state and frame buffer separate. Wrong op ID with well-shaped payload must be invalid as workspace verifies. Mark what survives client transport loss with known header A vs before header. Same-key replay state can recover accepted record without starting another task; but old epoch invalidates display.

### 17. Canonical review missing on reload
Pretend generation response rich includes headline and targeting. Page refresh reads base only. Same budget/creative values don't recover headline. Thus materialMatches distinguishes base mismatch but partial matching doesn't prove complete persisted payload read. UI shows honest unavailable and gate. Exercise build read-only fixture view for base shape, no invented default objective/stock.

### 18. Wrong response handler at proxy
Backend path accidentally adapted by SPA fallback to HTML HTTP 200. JS safeJson detects invalid decoded shape. SSE Content-Type mismatched rejects even earlier. Find exact route on browser network timeline and response media type. Fix future proxy via explicit location, regression static built smoke. Avoid parsing error by silently showing empty list.

### 19. Audit vs tracing timeline
Before dispatch allowed audit row records evaluated decision, telemetry outcome might be committed independently or lost. A phase failure log plus same request ID makes causal lookup, no guarantee audited provider effect. Safe exporter assigns operation keys for approved names and clears unrelated attrs. Compare private AWS/identity-like inputs never in snippets as literal. Use fake redacted 'request label' to demonstrate grouping.

### 20. Recovery controller sandbox
Backup practice read-only simulation: snapshot at T5. Record row count from same snapshot before data changes at T6. Later restore asserts manifest count and schema head from original version. Never point drill at real environment. A Meta fake mutation T7 remains after SQL restore. Decide write barrier and observed ledger comparison before declaring safe service. Repo has verification actions, full provider PITR acceptance unverified.

<a id="defects"></a>

## Win kayn lmochkil daba w kifach t3ref l-cause

### D02 — admission katsllem snapshot, ma katsllemch reservation

F `GenerateAiProposal.execute`, l-writer kay3yet l `ai_usage_for_day`, kaycheck cap, kaytsenna provider, w kaykteb draft ila output valid. Contraint unique protects key identity, ma katprotectich seller-day usage bin two distinct keys. Rsem sequence w 7ett breakpoint before await model, ghadi tl9a juj requests kay9raw same aggregate. (800 + 150) under (1000) f kol request, total (1100). Hada conceptual numbers. Proof current = source plus dated audit fixture.

### D03 — result validity and billing are independent

Provider y9der ykml work w yrje3 invalid JSON. Transport usage w metric may be recorded, successful proposal row absent after graph rejects. Ledger dyal `ai_usage_for_day` kaycounti persisted accepted runs depending on query, so previously incurred cost not retained across failed drafts. Compare after two repairs using model fake that tracks token count. Dated test reproduced under simulation. Proposed fix: common durable reservation then attempts, idempotent settlement, ambiguous cost reserved until observed. No implementation of that common ledger established.

### D01, D04, D05, D06 — mechanics and inspected fixes

- D01. Value object copy consumed status but init=False actor/time lost in old path. Current explicit preservation and reconstructable row checked in focused unit tests. Recovery end-to-end staged proof separate.
- D04. Positive stock alone formerly met dispatch policy. Named minimum applied by fresh policy. Below min fixture must produce FAILED + zero gateway calls. At/effective above passes when other fields valid. Resume action acceptance still incomplete.
- D05. Known OperationalError and PoolTimeoutError map canonical unavailable. October 2026 local outage reported readiness 503/API 503/live 200. No new DB outage run here.
- D06. Old failure skipped counter when exception unwound before observation. Current route starts outcome=failure, increments in finally. Corrected metric not proof provider operation canceled or durable write succeeded.
- Extra narrow readiness nuance. Redis-only check failure status is degraded response body with background unavailable, not necessarily 503. Authenticated Redis admission still fails closed.
- Last SQL commit. Even with D01 fix a connection loss after successful Meta response can make result persistence ambiguous. Diagnose remote and local separately.

### Gaps as code behavior

Canonical approval snapshot GET absent: F02 workspace `reviews` map has generated result, base GET omits full material, reload loses evidence. Browser readiness gate protects current use paths. Full OAuth callback/code exchange absent from route registration. P13 reconciliation callable not scheduled in Beat. P14 resume lacks action-equivalent durable approval/fresh budget and stock acceptance. P16 populated real Orders/Meta verification, P21 hosted export and alert rules, P22 exact production receipt/validator gates, P23 full provider PITR/cutover are pending or unverified, not source cases quietly marked success. Full readiness context [previous guide](README_MASTERCLASS_DARIJA.md#chap-22).

### Current verification and evidence boundaries

- Source snapshot 6 Dec 2026, base HEAD `caef04cf1e5594144823e13b5da6b9c429a76cce`. Existing dirty tree. Scanned 599 first-party text files structurally, 316 Python ASTs and 135 docs. Read old guide for overlap, detailed manual review focused on reproduced function excerpts and callers. Scanner excludes binary, dependencies, cached/generated evidence, private environment, archived raw outputs. No exhaustive semantic proof from structural scan.
- Executed `timeout 12s env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider tests/unit/campaigns tests/unit/analytics tests/unit/meta/test_token_vault.py tests/security/test_approval_tampering.py`. Exit 0, **55 passed** in 0.27s. Controlled unit/security cases. Includes publication focused checks, arithmetic and token state fixtures.
- Broader attempt adding `tests/security/test_rate_limits.py` had exit 124 after bounded time. Both 15s and 35s invocations exceeded local limits during this broader selection. No aggregate PASS or root cause claimed. Real Redis tests are marked separately, read marker/config before comparing coverage.
- Second selection complete, **46 passed, 16 deselected** f 1.21s. Checked `tests/contract/internal/test_{catalog,inventory,orders,orders_analytics,content_hub}_contract.py` (5 paths) and selected `tests/security/test_rate_limits.py` tests via `-k` excluding dependency_classifies_real_ai_route, sensitive_routes, default_lifespan, limit_and_unavailable, duplicate_authorization, real_redis, real_authenticated and invalid_late_counter. Same isolated pytest cache-less interpreter.
- Previous masterclass 22 unit cases, earlier dated SQL/DR worker and browser counts have their own proof scope and are not current runs. No paid LLM, live Meta write, live commerce, deployment or restore.
- Evidence for exact review of snippets recorded at shown file/line location. Some test links point to learning/QA reports rather than a dedicated test, absence of focused test flagged in prose where relevant. Executed evidence from local commands above only.

**Final training.** Khtar wa7d function mn each source walk. Bla Notes, kteb input/object/temp output and durable effect. Tweri fin t9der ytsenna I/O, fin DB lock is released, fin explicit authorization applied, ach kahdel failure and proof by fixture. Ila l-answer “depends”, smmi exactly dependency or out-of-scope evidence.
