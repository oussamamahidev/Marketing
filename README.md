# Maroc Affiliate AI Marketing Assistant

A FastAPI modular monolith for seller-owned Meta advertising, exact human approval,
commerce-based profitability and bounded AI suggestions. PostgreSQL owns durable
state; Redis supports Celery and ephemeral admission/coordination. Atlas Studio is
the separate frontend in [frontend/README.md](frontend/README.md).

**Current gate: BLOCKED for production.** Local API/database/Redis and independent
features can run, but real commerce/Meta/AI require owner-supplied integrations and
financial acceptance. See the [readiness ledger](docs/architecture/production-readiness.md)
for the outstanding release gates.

## Try the isolated demo

Run `./scripts/demo.sh` and open [the simulated seller workspace](http://127.0.0.1:5174/connections).
It starts with a demo seller, products and sample campaign history. No manual keys are
required. The banner identifies the simulated Meta, commerce and AI providers.
Use `./scripts/demo.sh stop` to stop this stack without losing the demo data.

See [demo walkthrough and real Meta reads](docs/DEMO_AND_META_READS.md) for the separate
`./scripts/meta-read.sh` command and the optional authenticated Graph read adapter.

## Start the whole application locally

From the folder containing this README, with Docker running and Compose 2.30+
installed, run the following command. No host Python, Node, PostgreSQL, Redis,
manual passwords or paid provider keys are needed for local startup.

```bash
./scripts/dev-up.sh --frontend
```

Open [Atlas Studio](http://127.0.0.1:5173/dashboard) and [Swagger](http://127.0.0.1:8000/docs).
The launcher creates or completes the private root `.env`, generates local service
credentials if absent, applies migrations, and starts PostgreSQL, Redis, FastAPI,
Celery worker, Beat and Vite. Omit `--frontend` for backend services only.
The first build requires network access. The launcher lives in this checkout.
Make sure any copy of the project includes the scripts, local Compose files and frontend.

**“Bring your platform session with you.”** means the browser needs the trusted
[platform bridge](frontend/docs/host-integration.md). The local server cannot
create a platform session. See the [manual setup checklist](docs/MANUAL_SETUP_CHECKLIST.md)
for identity, product data, Meta and OpenAI. Leave paid operations disabled.

## Read the project

Read [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) and
[BUSINESS_CONSTANTS.md](BUSINESS_CONSTANTS.md) first: they own architecture/safety
and numeric policy. MVP values are initial assumptions, including delivery cost;
revisit them using operational data before launch. Required deployment settings
have no invented defaults. Changes go through typed [Settings](src/marketing_ai/core/config.py).

| Learn / do | Guide |
|---|---|
| Context, containers, source boundaries, MVP/V1/V2 | [Architecture overview](docs/architecture/overview.md) |
| Exact publication commits, state, analytics and SSE | [Request lifecycles](docs/architecture/request-lifecycles.md) |
| All current routes, errors, dates, replay and streaming | [API conventions](docs/api/conventions.md) |
| Tables, tenant keys, indexes, audit and migrations | [Database schema](docs/database/schema.md) |
| Prompt/schema/version review | [Prompt management](docs/ai/prompt-management.md) |
| Deterministic tests versus hosted model evaluation | [AI evaluation](docs/ai/evaluation.md) |
| Model/assistant authority and mutation gaps | [Tool permissions](docs/ai/tool-permissions.md) |
| DB/Redis/Meta/AI/deployment/revocation/reconciliation incidents | [Incident index](docs/runbooks/incident-index.md) |
| Evidence, blockers and intern/mentor sign-off | [Production readiness](docs/architecture/production-readiness.md) |
| Detailed P00–P23/F01–F05 explanations | [Learning index](docs/learning/README.md) and [project guide](docs/learning/PROJECT_GUIDE.md) |

Older guides include historical commands. Use the launcher above for the local
stack. The following host installation and separate Compose overlay are optional.

## Clone, dependencies and configuration

For host Python development only, use the actual Git repository. Skip this
section when using the Docker launcher. A manually copied template defaults
to `CORS_ALLOW_ORIGINS=[]`, which blocks browser access until you set the
two exact local origins in the checklist. The launcher preserves a supplied list.

```bash
git clone https://github.com/oussamamahidev/Marketing.git marketing_ai
cd marketing_ai
uv sync --locked
uv run --locked python -c 'import marketing_ai'
test -e .env || cp .env.example .env
chmod 600 .env
```

Python is `>=3.14,<3.15`; uv is `>=0.11.26,<0.12` as configured in
[pyproject.toml](pyproject.toml). The lock includes runtime/dev dependencies;
`uv run --locked` uses the project environment and avoids system pytest/mypy missing
FastAPI/Pydantic. Imports alone do not load settings or contact dependencies.
A plain copied template is intentionally incomplete for runtime: fill required
local operational inputs before startup. Preserve any existing `.env` and volumes.
Never print private env files, bake secrets into images, or send keys in chat.

Choose one Compose stack. The protected `.docker-local` stack uses generated private
files from the launcher. The separate development overlay uses passwordless
PostgreSQL and synthetic local identity; it is only for isolated loopback development.
They use different volumes/configuration. Do not switch files/projects casually or
use `down -v` against an existing database to fix startup.

## Check and manage the local Docker stack

Run these commands from the repository root after startup. If you edited the root
`.env`, run `./scripts/dev-up.sh --frontend` again to regenerate private files and
apply changes. Keep `.docker-local/` private and leave its derived files alone.
The frontend container receives only the public API origin via `VITE_API_BASE_URL`.
Use the configured port if you changed `DOCKER_LOCAL_API_PORT`.

```bash
./scripts/dev-compose.sh --profile frontend ps --all
./scripts/dev-compose.sh exec -T app alembic current
./scripts/dev-compose.sh exec -T app python -m marketing_ai.operations.integration_status
curl -fsS http://127.0.0.1:8000/health/live
curl -fsS http://127.0.0.1:8000/health/ready
curl -fsS http://127.0.0.1:8000/openapi.json | python3 -m json.tool
curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/api/v1/campaigns
```

Expect six healthy services, `migrate` exited with code 0, Alembic at head,
`alive`, `ready` with background available, an OpenAPI document, and 401 on
the last request because it has no bearer. Integration status reports configuration
only. The Beat check detects a running process. The worker check also probes Redis.
Neither proves a successful sync with an external account.

Use these commands individually as needed. Stop keeps containers and volumes.
Down removes containers and the project network while preserving named volumes.
Leave out `-v` to keep your database. Review logs privately before sharing them.

```bash
# Recent output
./scripts/dev-compose.sh --profile frontend logs --tail=60 app worker beat frontend
# Stop all local services
./scripts/dev-compose.sh --profile frontend stop
# Start again, including migrations and configuration checks
./scripts/dev-up.sh --frontend
# Optional teardown after use
./scripts/dev-compose.sh --profile frontend down
```

## Manual isolated local services, migration, API and worker

The actual files are [docker-compose.yml](docker-compose.yml) and
[docker-compose.dev.yml](docker-compose.dev.yml); there is no `compose.yaml`.
The overlay explicitly supplies local DB/identity/worker demonstration settings,
but `MAX_REQUEST_BODY_BYTES` must be supplied in your private `.env` or exported
local environment. Choose that required local transport ceiling explicitly; its
production value is still an owner decision. Set browser origins only when needed
through `CORS_ALLOW_ORIGINS` as an exact-origin JSON array. Real keys/URLs remain
absent until supplied by their owners. No numeric production policy is selected here.

```bash
dev_compose() {
  env -u COMPOSE_FILE -u COMPOSE_PROJECT_NAME docker compose -f docker-compose.yml -f docker-compose.dev.yml "$@"
}
dev_compose up -d --wait postgres redis
dev_compose --profile app run --build --rm app alembic upgrade head
dev_compose --profile app up -d --build --wait app
dev_compose exec -T app alembic current
```

Only run this against the intended local overlay/project. In a separate terminal,
run the worker with an explicit pidfile used by its existing health probe; another
terminal runs Beat. These are foreground commands so process failures stay visible:

```bash
dev_compose --profile background run --build --rm worker celery -A marketing_ai.workers.celery_app:app worker --loglevel=INFO --without-gossip --without-mingle --without-heartbeat --pidfile=/tmp/celeryworker.pid
dev_compose --profile background run --build --rm beat celery -A marketing_ai.workers.celery_app:app beat --loglevel=INFO --schedule=/tmp/celerybeat-schedule --pidfile=/tmp/celerybeat.pid
```

Run only one Beat for a schedule. Current registered periodic work is performance
sync and assistant retention; reconciliation is a helper without registered schedule.
Workers being alive does not prove populated sync or publication. Read the
[P15 worker chapter](docs/learning/P15-background-performance-sync.md) and current
[lifecycle limitations](docs/architecture/request-lifecycles.md).

For host-only Python serving, configure the host-reachable database/Redis URLs,
identity and every required typed setting in the private `.env` first:

```bash
uv run --locked alembic upgrade head
uv run --locked uvicorn marketing_ai.main:create_app --factory --host 127.0.0.1 --port 8000 --reload
```

Do not run a second API on the Docker-bound port. Inside Compose the database host
is `postgres`; host tools need the appropriate published loopback address. Required
missing/empty/invalid configuration fails before serving and uses safe setting names.
Do not remove configuration checks or copy synthetic test policy as production capacity.

## Fixtures and actual read verification

There is no supported checked-in seed CLI. A new seller's lists are empty until
normal authorized workflows create records. Existing
[PostgreSQL fixtures](tests/support/postgres.py) create disposable test-owned databases,
not business data in your persistent local volume. Real product/creative/account IDs
must come from the platform/Meta; a random UUID or assistant thread ID is not a campaign.

For the already configured protected local stack, capture a demonstration bearer
privately and pass it to curl through stdin. This uses the real local CLI module,
not the missing dev-token shell wrapper. The lifetime below is only a requested
short-lived local token, not a business limit or production identity contract.

```bash
TOKEN="$(./scripts/dev-compose.sh exec -T app python -m marketing_ai.operations.local_identity --seller-id 22222222-2222-4222-8222-222222222222 --user-id 11111111-1111-4111-8111-111111111111 --role ads_viewer --expires-in 600)"
api() {
  printf 'header = "Authorization: Bearer %s"\n' "$TOKEN" | curl --silent --show-error --config - "$@"
}
api -i http://127.0.0.1:8000/api/v1/campaigns
api -i http://127.0.0.1:8000/meta/connections
unset TOKEN
```

The CLI only permits the isolated Docker issuer/audience and ENVIRONMENT local.
Production consumes platform-issued identity. Never echo TOKEN, use shell tracing,
or paste the bearer into a shared curl transcript. 401 without a token, scoped 404,
503 with absent adapters and empty 200 arrays have distinct meanings in
[API conventions](docs/api/conventions.md). The historical
[curl guide](docs/manual-backend-curl.md) explains full business sequences, but its
missing script dependencies and external inputs remain blockers.

## Quality and phase gates

```bash
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest -q
uv run --locked pytest -q tests/test_p24_documentation.py
uv run --locked pytest -q tests/api tests/contract tests/ai_evals tests/unit/ai tests/security/ai
uv run --locked pytest -q -m database tests/integration tests/dr
uv run --locked pytest -q -m container
```

Default pytest explicitly deselects `database` and `container`. Real PostgreSQL/Redis/
image tests require Docker and allocate only disposable test resources. Security/AI
have directory selections, not separate registered markers. Previous runs recorded delivery-script and documentation failures.
Recheck them against your checkout and do not delete or ignore assertions to certify a phase. See
[executed evidence and applicability](docs/architecture/production-readiness.md).
Apply Python formatting only deliberately with `uv run --locked ruff format .`.
Dependency changes require intentional lock regeneration and complete relevant checks.

## Integration, deployment, recovery and handoff

Use [manual integration setup](docs/manual-integrations.md) for private inputs;
configuration does not create the missing vault/OAuth/commerce service contracts.
OpenAI requires an approved model/key/MAD tariff and corrected daily-cost acceptance.
Meta live writes remain disabled until financial/reconciliation acceptance passes.
The current UI/health/readiness cannot certify those capabilities.

Approved target: Docker host with GitHub protected environments, reviewer approval,
manual promotion of the exact staging-tested image digest. The
[deployment](docs/deployment/deployment.md), [migration](docs/deployment/migrations.md)
and [rollback](docs/deployment/rollback.md) design remains; backend workflow entrypoints
are currently absent and protected acceptance is unproven. No deployment is performed
by these instructions. Frontend release pairing also needs accepted backend evidence.

For incidents start with the [incident index](docs/runbooks/incident-index.md).
For backups/restore preserve encrypted key custody, SQL authority and mutation fencing;
missing root CLIs and managed PITR/full-service recovery block current acceptance.
Finish with the [intern and mentor checklist](docs/architecture/production-readiness.md).
