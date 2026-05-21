#!/usr/bin/env bash
# Build/push Locust to the local registry, then run the load-test Job on kind.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

load_dotenv

export DEPLOY_ENV="${DEPLOY_ENV:-local}"
export IMAGE_REGISTRY="$(image_registry)"
export IMAGE_TAG="${IMAGE_TAG:-local}"
# Always pull so the Job uses the image just pushed to localhost:5001
export IMAGE_PULL_POLICY="${IMAGE_PULL_POLICY:-Always}"

NAMESPACE="${NAMESPACE:-nr-profiler-demo}"
LOCUST_USERS="${LOCUST_USERS:-30}"
LOCUST_SPAWN_RATE="${LOCUST_SPAWN_RATE:-5}"
LOCUST_RUN_TIME="${LOCUST_RUN_TIME:-10m}"

export LOCUST_USERS LOCUST_SPAWN_RATE LOCUST_RUN_TIME

require_cmd kubectl
require_cmd curl

log "Using local registry image: $(image_ref locust)"

build_and_push_image locust "$ROOT_DIR/locust"
verify_image_in_registry locust

ensure_kind_context
setup_kind_local_registry

render_k8s_manifests "$ROOT_DIR/.k8s-rendered"
RENDER_DIR="$ROOT_DIR/.k8s-rendered"

log "Rendered Locust Job image:"
grep 'image:' "$RENDER_DIR/locust-job.yaml"

kubectl delete job locust-load-test -n "$NAMESPACE" --ignore-not-found=true
kubectl apply -f "$RENDER_DIR/locust-job.yaml"

wait_for_locust_job_pod "$NAMESPACE"

log "Following Locust logs"
kubectl logs -f "job/locust-load-test" -n "$NAMESPACE" -c locust &
logs_pid=$!

if kubectl wait --for=condition=complete job/locust-load-test -n "$NAMESPACE" --timeout=900s; then
  kill "$logs_pid" 2>/dev/null || true
  log "Locust job finished successfully"
else
  kill "$logs_pid" 2>/dev/null || true
  log "Locust job did not complete in time"
  kubectl describe job locust-load-test -n "$NAMESPACE" | tail -20
  exit 1
fi
