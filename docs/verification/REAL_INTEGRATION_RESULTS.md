# Real integration versus test evidence

| Layer/journey | Actual evidence | Classification |
|---|---|---|
| API, PostgreSQL, Redis, migration | Disposable Docker stack starts; migration head reached | REAL local infrastructure |
| SQL publication | Separate committed sessions, consumed approval and same-key replay | REAL SQL, SIMULATED gateway |
| Broker/worker tests | Explicit container selection passed | REAL disposable Redis/worker tests |
| Full stack diagnostic task | Repaired registration; receipt consumed before and after restart | PASS real disposable Redis/prefork worker |
| Auth/tenant API curl | Fresh synthetic signing key only in disposable audit stack | SIMULATED authority, REAL HTTP/SQL/admission |
| Thread + SSE | Create/read; missing campaign emits error/done FAILED; operation persisted and replayed | REAL local behavior, expected missing-resource failure |
| Browser workflows | Built Chrome tests, test host and routed API fixtures | SIMULATED backend/identity |
| Platform host login | No genuine host session integration supplied | BLOCKED |
| Meta/commerce/OpenAI | Required services/credentials/owner tariff missing | BLOCKED |
| Analytics with real orders and ads | No accepted populated provider dataset | BLOCKED |
| Production/staging | No release performed | NOT RUN |

The latest disposable curl evidence is [isolated-stack.json](evidence/current/isolated-stack.json). Inspect its individual rows: a successful startup or HTTP 200 stream does not mean every business operation succeeded. SSE business completion is carried by events and the durable receipt.

No tests in this audit modify the existing user's global Meta control. Test identities are never normal seller login. No credentials are embedded in evidence. The real integration inventory reports missing setting names only; providing those settings still requires reachable providers and trusted adapter composition.

The final 2026-10-20 [Docker run](evidence/current/continuation-stack-after.log) passed cold startup, idempotent bootstrap, actual curl 401/403/foreign-thread 404, empty seller collections, unavailable Meta 503, persisted thread/SSE failure receipt/replay, worker consumption, PostgreSQL and Redis outage 503, restart and durable readback. Its temporary Compose resources/volumes were removed after verification; these were new audit-only resources, not the user's stack. Existing stack/data were preserved.

## Required external handoffs

Platform owner: real host identity session/token/subscribe bridge and seller-authorized product/media selectors. Commerce owners: documented service origins, identity, timeouts, order/cohort semantics and approved media storage hosts. Meta owner: approved app/scopes, trusted session-bound code exchange, protected vault/resolver and account linking. AI owner: key supplied privately, approved model, exact MAD tariffs and tariff version. These values belong in protected centralized configuration, never `VITE_*` or source examples.
