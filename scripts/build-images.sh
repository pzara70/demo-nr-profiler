#!/usr/bin/env bash
# Build container images and push to the local kind registry.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

load_dotenv

export IMAGE_TAG="${IMAGE_TAG:-local}"

build_and_push_image foo-app "$ROOT_DIR/application-code-example/foo-app"
build_and_push_image bar-app "$ROOT_DIR/application-code-example/bar-app"
build_and_push_image locust "$ROOT_DIR/locust"

log "Done. Images in local registry $(image_registry):"
printf '  %s\n' "$(image_ref foo-app)" "$(image_ref bar-app)" "$(image_ref locust)"
