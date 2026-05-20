#!/usr/bin/env bash
# Run Locust load test locally (docker compose) or on GKE (Job).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

MODE="${1:-local}"
IMAGE_REGISTRY="${IMAGE_REGISTRY:-demo-nr-profiler}"
IMAGE_TAG="${IMAGE_TAG:-local}"
NAMESPACE="${NAMESPACE:-nr-profiler-demo}"

LOCUST_USERS="${LOCUST_USERS:-20}"
LOCUST_SPAWN_RATE="${LOCUST_SPAWN_RATE:-5}"
LOCUST_RUN_TIME="${LOCUST_RUN_TIME:-5m}"
FOO_APP_HOST="${FOO_APP_HOST:-http://127.0.0.1:8000}"
BAR_APP_HOST="${BAR_APP_HOST:-http://127.0.0.1:8001}"

run_local() {
  require_cmd docker
  log "Running Locust via docker compose (profile: loadtest)"
  (
    cd "$ROOT_DIR"
    FOO_APP_HOST="${FOO_APP_HOST:-http://foo-app:8000}" \
    BAR_APP_HOST="${BAR_APP_HOST:-http://bar-app:8000}" \
    LOCUST_USERS="$LOCUST_USERS" \
    LOCUST_SPAWN_RATE="$LOCUST_SPAWN_RATE" \
    LOCUST_RUN_TIME="$LOCUST_RUN_TIME" \
    docker compose --profile loadtest run --rm locust \
      locust -f /locust/locustfile.py \
      --headless \
      -u "$LOCUST_USERS" \
      -r "$LOCUST_SPAWN_RATE" \
      --run-time "$LOCUST_RUN_TIME" \
      --host "${FOO_APP_HOST:-http://foo-app:8000}"
  )
}

run_gke() {
  require_cmd kubectl
  render_k8s_manifests "$ROOT_DIR/.k8s-rendered"
  RENDER_DIR="$ROOT_DIR/.k8s-rendered"

  kubectl delete job locust-load-test -n "$NAMESPACE" --ignore-not-found
  kubectl apply -f "$RENDER_DIR/locust-job.yaml"

  log "Following Locust job logs (Ctrl+C stops follow, job continues)"
  kubectl wait --for=condition=complete job/locust-load-test -n "$NAMESPACE" --timeout=900s &
  wait_pid=$!
  kubectl logs -f "job/locust-load-test" -n "$NAMESPACE" --all-containers=true || true
  wait "$wait_pid"
  log "Locust job finished"
}

case "$MODE" in
  local) run_local ;;
  gke) run_gke ;;
  *)
    die "Usage: $0 [local|gke]"
    ;;
esac
