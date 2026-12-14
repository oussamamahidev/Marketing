#!/usr/bin/env bash
set -euo pipefail
root_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root_dir"
services=(postgres redis app worker beat)
if [[ $# == 1 && $1 == --frontend ]]; then
  services+=(frontend)
elif [[ $# != 0 ]]; then
  echo 'Usage: ./scripts/dev-up.sh [--frontend]' >&2
  exit 2
fi
env -u COMPOSE_FILE -u COMPOSE_PROJECT_NAME docker compose --env-file /dev/null -f docker-compose.bootstrap.yml build bootstrap
docker run --rm --network none --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges:true --user "$(id -u):$(id -g)" --mount "type=bind,src=$root_dir,dst=/workspace" marketing-ai-docker-local:bootstrap
startup_timeout="$(sed -n 's/^DOCKER_LOCAL_STARTUP_TIMEOUT_SECONDS=//p' .docker-local/compose.env)"
[[ "$startup_timeout" =~ ^[1-9][0-9]*$ ]] || { echo 'Invalid local startup timeout' >&2; exit 1; }
./scripts/dev-compose.sh up -d --build --wait --wait-timeout "$startup_timeout" "${services[@]}"
./scripts/dev-compose.sh exec -T app alembic current
./scripts/dev-compose.sh ps --all
