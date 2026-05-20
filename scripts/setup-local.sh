#!/usr/bin/env bash
# Build images and start the local docker-compose stack.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

if [[ -f "$ROOT_DIR/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT_DIR/.env"
  set +a
fi

export IMAGE_REGISTRY="${IMAGE_REGISTRY:-demo-nr-profiler}"
export IMAGE_TAG="${IMAGE_TAG:-local}"

"$SCRIPT_DIR/build-images.sh"

log "Starting docker compose"
docker compose -f "$ROOT_DIR/docker-compose.yml" up -d

log "Stack is up. foo-app http://127.0.0.1:8000 bar-app http://127.0.0.1:8001"
log "Run load test: ./scripts/run-load-test.sh local"
