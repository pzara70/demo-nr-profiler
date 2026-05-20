#!/usr/bin/env bash
# Build (and optionally push) container images for foo-app, bar-app, and Locust.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

require_cmd docker

IMAGE_REGISTRY="${IMAGE_REGISTRY:-demo-nr-profiler}"
IMAGE_TAG="${IMAGE_TAG:-local}"
PUSH="${PUSH:-false}"

FOO_IMAGE="${IMAGE_REGISTRY}/foo-app:${IMAGE_TAG}"
BAR_IMAGE="${IMAGE_REGISTRY}/bar-app:${IMAGE_TAG}"
LOCUST_IMAGE="${IMAGE_REGISTRY}/locust:${IMAGE_TAG}"

log "Building foo-app -> $FOO_IMAGE"
docker build -t "$FOO_IMAGE" "$ROOT_DIR/application-code-example/foo-app"

log "Building bar-app -> $BAR_IMAGE"
docker build -t "$BAR_IMAGE" "$ROOT_DIR/application-code-example/bar-app"

log "Building locust -> $LOCUST_IMAGE"
docker build -t "$LOCUST_IMAGE" "$ROOT_DIR/locust"

if [[ "$PUSH" == "true" ]]; then
  require_cmd docker
  log "Pushing images"
  docker push "$FOO_IMAGE"
  docker push "$BAR_IMAGE"
  docker push "$LOCUST_IMAGE"
fi

log "Done. Images:"
printf '  %s\n' "$FOO_IMAGE" "$BAR_IMAGE" "$LOCUST_IMAGE"
