#!/usr/bin/env bash
set -euo pipefail
root_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root_dir"
if [[ ! -f .docker-local/compose.env ]]; then
  echo 'Local configuration is missing. Run ./scripts/dev-up.sh first.' >&2
  exit 1
fi
args=(--env-file .env --env-file .docker-local/compose.env -f docker-compose.local.yml)
if [[ -f docker-compose.integrations.local.yml ]]; then
  args+=(-f docker-compose.integrations.local.yml)
fi
exec env -u COMPOSE_FILE -u COMPOSE_PROJECT_NAME docker compose "${args[@]}" "$@"
