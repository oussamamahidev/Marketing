# Start the backend with one command

Run from the checkout:

```bash
cd ~/Documents/marketing_ai
./scripts/dev-up.sh
```

You need Docker running and accessible to your user, Docker Compose **2.30+**, Bash and ordinary system utilities. Python, uv, PostgreSQL, Redis, Uvicorn and Celery run inside containers. The first build needs internet access to download pinned images and locked dependencies. Buildx improves caching but its absence on this machine is a warning; the startup was also verified without the plugin.

Open `http://127.0.0.1:8000/docs`. Core services have no optional profile: `postgres`, `redis`, `migrate`, `app`, `worker`, `beat`. Migration exit code 0 is expected; it is a completed job, not a failed server. The other five services must be healthy. The launcher exits nonzero if configuration, migration or startup checks fail.

## What the command actually does

1. Builds a small configuration helper from the locked Python dependencies in `Dockerfile.dev`, using `docker-compose.bootstrap.yml`. This build needs no existing `.env` or generated configuration. Compose uses the development-specific `Dockerfile.dev.dockerignore`; the production `.dockerignore` continues excluding tests and secret files.
2. Runs that helper in Docker without network access, as your UID, with no capabilities. It creates `.env` from `.env.example` if absent and fills missing/empty local settings. Existing nonempty values, secrets and business limits are preserved. Invalid owner inputs are rejected, not replaced.
3. Generates persistent PostgreSQL, Redis, local identity and OAuth state signing secrets with the cryptographic random generator. No secret value is printed. `.env` is mode 600 and `.docker-local/` is mode 700; its files are mode 600. Symlinked configuration, duplicate keys and multiline dotenv values are refused.
4. Validates configuration through the existing typed `core/config.py` model. Approved business values come from `.env.example`, which remains synchronized with `BUSINESS_CONSTANTS.md`. New local operating values live only in `scripts/docker/local-defaults.env`.
5. Writes protected derived files under ignored `.docker-local/`. The Compose CLI uses a nonsensitive `compose.env`; service env files use literal/raw parsing, so `$`, `#` and quotes in credentials are not interpreted as substitutions.
6. Builds the normal **runtime** image once. Starts PostgreSQL and Redis, waits for health, runs `alembic upgrade head`, then starts API, worker and Beat after successful migration and Redis/PostgreSQL readiness.
7. Waits for all long-running services to be healthy and prints migration head and container status.

Local issuer `https://identity.docker.local` and audience `marketing-ai-docker-local` are isolated development identity settings, not Maroc Affiliate production credentials. The generated signing key remains private and the real verifier remains enabled. Existing real identity settings are never replaced.

Empty optional telemetry and integration settings remain disabled. External URLs, Meta credentials, access tokens, real accounts, an LLM provider and production alert thresholds are never fabricated. See [manual-integrations.md](manual-integrations.md) for what you supply and the remaining composition code.

## Networking and data

API and worker reach `postgres:5432` and `redis:6379` using URL-encoded credentials. `127.0.0.1` inside either container refers to that container. PostgreSQL and Redis have **no host port publication** and run on an internal data network. The API and worker also have an outbound network for explicitly configured integrations. Only the API publishes a loopback port.

The default project is `marketing_ai_docker`. PostgreSQL data is in `marketing_ai_docker_postgres_data`. Beat scheduler state is in `marketing_ai_docker_beat_state`; run one Beat instance per stack. API/worker/Beat use non-root processes, read-only filesystems, temporary `/tmp`, dropped capabilities and no privilege escalation. PostgreSQL and Redis run as non-root too. Local PostgreSQL uses a bootstrap admin role; production must use separate migration/runtime roles as documented by P22/P23.

Existing `marketing_ai_postgres_data`, `marketing_ai_postgres_dev_data`, and `internship_postgres_data` volumes are untouched. **This new stack starts with its own database; it does not automatically import the old database.** Use a reviewed backup/restore operation if you need old data. The legacy `docker-compose.yml`/`docker-compose.dev.yml` workflow and the production deployment remain available; do not mix their project names or assume their data volumes are interchangeable.

Redis is ephemeral: queued jobs, leases and request counters are not durable backups. PostgreSQL remains authoritative. A full Redis container recreation can lose queued jobs; no Redis result backend is enabled. PostgreSQL business state and reconciliation procedures govern recovery. Persisting Redis jobs or altering recovery policy is a separate operational decision.

Do not discard `.env` after database initialization: a new password will not match an existing PostgreSQL volume. Restore the protected configuration from your own secure backup. The launcher never resets database credentials or deletes volumes to bypass an authentication error. Changing `POSTGRES_PASSWORD` requires a deliberate database role credential rotation, not just editing `.env`.

## Everyday commands

```bash
# Start, or apply changes to .env / backend source
./scripts/dev-up.sh

# Show all services, including completed migrations
./scripts/dev-compose.sh ps --all

# Follow logs (Ctrl+C exits the viewer)
./scripts/dev-compose.sh logs -f app worker beat

# Actual HTTP, signed identity, PostgreSQL-backed reads and queued worker checks
./scripts/dev-check.sh

# Run migrations separately when needed
./scripts/dev-compose.sh run --rm migrate
./scripts/dev-compose.sh exec app alembic current
./scripts/dev-compose.sh exec app alembic check

# SQL inside Docker, using the default local database/user
./scripts/dev-compose.sh exec postgres psql -U marketing_ai -d marketing_ai

# Stop without deleting PostgreSQL or Beat state
./scripts/dev-compose.sh down
```

The diagnostic registers an additional task only in the **local worker**, using a read-only mounted module. It writes a short-lived, nonce-keyed Redis receipt and the checker removes it. It never calls Meta/LLM, changes application rows, enables remote control or activates a result backend. The production image does not contain this mounted diagnostic. Health alone proves process/dependency liveness; this actual queued receipt proves that the prefork worker consumed a message.

`dev-check.sh` mints a token only for the exact isolated local issuer/audience. If you configure real identity, supply `SMOKE_AUTH_TOKEN` from that provider and restart using `dev-up.sh`; the checker will not manufacture a production identity token. It does not print bearer tokens. Signed smoke reads require an authorized advertising role.

## Automated checks in a separate container

```bash
# Ruff, formatting, strict mypy, default pytest suite
./scripts/dev-test.sh

# Real PostgreSQL integration checks in isolated services (host Docker-controller restore checks are separate)
./scripts/dev-test.sh --database

# A specific command in the locked tools image
./scripts/dev-test.sh python -m pytest -q tests/unit/test_docker_bootstrap.py -o cache_dir=/tmp/pytest
./scripts/dev-test.sh python -m pytest -q tests/security -m 'not container' -o cache_dir=/tmp/pytest
```

`Dockerfile.dev` installs dev/security tools, Git, the Docker CLI, PostgreSQL clients and GnuPG separately. They never enter the production runtime. Tests receive only isolated test-service URLs, not `.env` or application credentials. `test-postgres` has a tmpfs database directory and no published port. Each database fixture creates a randomly named database owned by a non-superuser role and drops only that fixture database afterward. `test-redis` is also private and ephemeral; its fixture accepts only the exact test service URL and may flush only that isolated database. The helper stops both test services after database checks; application data is unaffected.

The existing `container` marker and the `database` cases under `tests/dr` control disposable Docker containers. Those cases cannot control sibling containers from the tools image without a Docker socket. The supplied master prompt explicitly forbids socket mounts and privileged containers, so none is added. `dev-test.sh --database` explicitly excludes `tests/dr` and announces this selection. The existing host/CI runner can execute those suites:

```bash
# Advanced host/CI checks; these require that runner's locked Python tools and Docker.
uv run --locked pytest -q -m container
uv run --locked pytest -q -m database tests/dr
```

These checks were executed on the current host; they are not claimed as tools-container runs. The database checks inside Docker, host-controller checks, failures corrected and remaining security/live-integration limits are recorded in [qa/DOCKER_LOCAL_VALIDATION.md](qa/DOCKER_LOCAL_VALIDATION.md).

## Optional frontend

The existing frontend can also run in Docker:

```bash
./scripts/dev-compose.sh --profile frontend up -d --build --wait frontend
```

Open `http://127.0.0.1:5173`. Browser calls use `http://127.0.0.1:8000`, not the Docker hostname `app`. Only the public `VITE_API_BASE_URL` is passed. Vite is a local development server; the production frontend build/hosting remains a separate deployment concern.

Set `CORS_ALLOW_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173"]` in `.env` if browser access is wanted, then rerun the backend launcher. A fresh configuration receives those local origins. An existing nonempty `[]` is preserved and intentionally denies Origin-bearing browser calls. Configuring CORS does not supply login: the F01 frontend still needs its documented host-session bridge to obtain a real signed bearer token.

Monitoring templates remain optional and disabled. No new alert thresholds are selected. Configure the existing P21 renderer/exporter settings and destinations with owner-approved values before using them; never run unresolved Prometheus placeholders as an operational monitoring stack.

## Troubleshooting

| Symptom | Action |
|---|---|
| Docker unavailable/permission denied | Start Docker and arrange user access through your system administrator; the scripts never invoke sudo. |
| Compose older than 2.30 | Upgrade Docker Compose; raw env-file parsing is required for literal secrets. |
| API port already in use | Stop the process or choose an unused `DOCKER_LOCAL_API_PORT` in `.env`, then rerun the launcher. |
| `Invalid configuration: NAME` | Correct that owner-supplied setting in `.env`; invalid nonempty values are deliberately preserved. |
| Migration failed | Inspect `./scripts/dev-compose.sh logs migrate`; API/worker/Beat do not start on a failed migration. |
| Database auth failed after lost/edited `.env` | Restore the matching credentials; do not delete a volume as a workaround. |
| Protected configuration permission error | Check checkout and `.env` ownership; generated files belong to the launching user. |
| A service is unhealthy | Read `ps --all` and its logs, then run `dev-check.sh` after fixing the cause. |
| Signed read is 401 | Obtain a token for the configured issuer/audience/signing contract. Old fixed demo keys no longer match the generated local key. |
| Signed read is 503 | Check Redis/readiness first; feature-specific 503 may indicate missing LLM/vault/gateway/context composition. |
| CORS/browser fails but CLI succeeds | Add the exact browser origin; tokens and session integration are still required. |
| Meta account uses USD | Approved publication policy requires MAD. The launcher does not change currency or perform FX conversion. |

The launcher is local-only and refuses `ENVIRONMENT=staging` or `production`. Production still uses `docker-compose.production.yml`, protected runtime configuration, immutable image digests, staged verification and approved promotion. Local defaults are not approved production capacity, availability or security policy.
