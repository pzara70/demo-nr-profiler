#!/usr/bin/env bash
# Create kind + local registry, build/push images, deploy stack.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

load_dotenv

export DEPLOY_ENV="${DEPLOY_ENV:-local}"
export IMAGE_REGISTRY="$(image_registry)"
export IMAGE_TAG="${IMAGE_TAG:-local}"

if [[ -z "${NEW_RELIC_LICENSE_KEY:-}" ]]; then
  die "Set NEW_RELIC_LICENSE_KEY in .env or your environment"
fi

"$SCRIPT_DIR/kind-create-cluster.sh"
"$SCRIPT_DIR/build-images.sh"
"$SCRIPT_DIR/deploy-k8s.sh"

log "Optional: ./scripts/seed-redis.sh"
