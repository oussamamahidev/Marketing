#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
unset COMPOSE_FILE COMPOSE_PROJECT_NAME
umask 077
if [[ ! -e .env.demo ]]; then
  (set -C
   for key in POSTGRES_PASSWORD IDENTITY_JWT_HS256_SECRET META_OAUTH_STATE_SIGNING_SECRET; do
     printf "%s=%s\n" "$key" "$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')"
   done > .env.demo)
fi
[[ -f .env.demo && ! -L .env.demo ]] || exit 1
unset POSTGRES_PASSWORD IDENTITY_JWT_HS256_SECRET META_OAUTH_STATE_SIGNING_SECRET
compose=(docker compose --env-file .env.demo -p atlas_simulated -f docker-compose.demo.yml)
case "${1:-up}" in
  up)
    "${compose[@]}" build api web
    "${compose[@]}" up -d --wait --wait-timeout 180
    echo "SIMULATED workspace: http://127.0.0.1:5174/ (no live ads or AI)"
    ;;
  ps|stop|down) "${compose[@]}" "$1" ;;
  logs) "${compose[@]}" logs --tail=50 api providers web ;;
  *) echo "Usage: ./scripts/demo.sh [up|ps|logs|stop|down]" >&2; exit 2 ;;
esac
