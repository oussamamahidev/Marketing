# Backend validation results

The recorded source repairs preserve approval actor/time on consumption, revalidate the named minimum stock before publication and finalize publication counters through all phases. No migration or business constant changed in these repairs.

| Selection | Recorded result | Evidence |
|---|---|---|
| Before financial fixes | 8 failed, 2 passed | [Before log](evidence/backend/01-before-financial-regressions.log) |
| Financial focused selection | 47 passed | [Focused log](evidence/current/financial-regressions.log) |
| PostgreSQL + recovery | 120 passed, 179 deselected | [Database log](evidence/current/postgres.log) |
| Redis/container | 13 passed, 410 deselected | [Container log](evidence/current/container-redis.log) |
| Publication SQL restart/replay | 3 passed | [Durability log](evidence/current/durable-publication.log) |
| Default suite, continuation baseline | 1043 passed, 1 failed, 134 deselected | [Baseline log](evidence/current/continuation-default.log); missing report link, now supplied |
| Default suite after repairs | 1045 passed, 134 deselected; Ruff/format/mypy pass | [Final code checks](evidence/current/continuation-quality.log) |
| Fresh PostgreSQL/DR continuation | 121 passed, 180 deselected | [Current database log](evidence/current/continuation-postgres.log) |
| Fresh Redis/container continuation | 13 passed, 412 deselected | [Current container log](evidence/current/continuation-container.log) |
| Local probe registration | 1 failing before fix; 83 selection tests passing after | [Before](evidence/current/continuation-probe-regression-before.log), [after](evidence/current/continuation-probe-regression-after.log) |
| Real Docker startup/outages/restart | PASS, 68.45 seconds total script | [Full stack](evidence/current/continuation-stack-after.log), [HTTP request IDs and checks](evidence/current/isolated-stack.json) |

The SQL publication test commits prepare, claim and dispatch in separate sessions, reconstructs a consumed approval and replays with the same key. Its gateway is a typed simulator; SQL is real disposable PostgreSQL. This proves durable local semantics, not actual Meta behavior.

The restore tests exercise real encrypted/signed backup and disposable PostgreSQL restoration. They do not certify managed PITR, production key custody, full-service recovery, or the actual production RPO.

## Repeatable commands

Run from repository root. Database/container selections require local Docker permissions and create disposable resources. They must not target existing user databases.

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest -q
uv run --locked pytest -q -m database tests/integration tests/dr
uv run --locked pytest -q -m container tests/integration tests/security tests/resilience
uv run --locked pytest -q -m database tests/integration/campaigns/test_publish_idempotency.py
uv run --locked python scripts/verification/local_stack.py
```

The default marker selection excludes the real database/container checks; it cannot replace the explicit commands above. Worker process health cannot replace broker-to-consumer evidence. Record failure stage and safe error codes without printing broker URLs.

Full historic P00–P21 curl orchestration currently references missing `scripts/backend_validation/` tools. Existing artifacts are historical evidence only. Rebuild an isolated public-contract harness before claiming that whole historical acceptance gate has passed.

The worker probe imported the module's lazy `app` attribute, creating a second Celery application and missing registration on an already finalized worker. `shared_task` registers it on the actual worker. The added regression reproduces failure before the change; the real queue receipt then passes. The probe remains local-only, with a short-lived nonce receipt and no business/provider mutations. The successful full-stack run separately verifies database readiness/API 503 on PostgreSQL outage, API 503 on Redis outage, restored thread durability and fresh worker consumption after restart. The transient earlier cold-start failure was not reproducible in the subsequent successful fresh run; it is preserved in the command ledger and not assigned an invented root cause.
