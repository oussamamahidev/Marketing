#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
  exec ./scripts/dev-compose.sh exec -T app python -m marketing_ai.operations.meta_read --help
fi
exec ./scripts/dev-compose.sh exec app python -m marketing_ai.operations.meta_read "$@"
