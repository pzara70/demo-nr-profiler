#!/usr/bin/env bash
# Tag and push images built by build-images.sh to Google Artifact Registry / GCR.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

require_cmd docker
require_cmd gcloud

IMAGE_REGISTRY="${IMAGE_REGISTRY:?Set IMAGE_REGISTRY (e.g. us-docker.pkg.dev/my-project/demo)}"
IMAGE_TAG="${IMAGE_TAG:-$(git -C "$ROOT_DIR" rev-parse --short HEAD 2>/dev/null || echo latest)}"

export IMAGE_REGISTRY IMAGE_TAG
PUSH=true "$SCRIPT_DIR/build-images.sh"

log "Configure docker for registry if needed:"
log "  gcloud auth configure-docker \$(echo \"$IMAGE_REGISTRY\" | cut -d/ -f1)-docker.pkg.dev"
