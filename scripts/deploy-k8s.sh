#!/usr/bin/env bash
# Deploy the demo stack to the local kind cluster (images from local registry).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

load_dotenv

export GCP_PROFILER_ENABLED="${GCP_PROFILER_ENABLED:-false}"
export GCP_PROJECT_ID="${GCP_PROJECT_ID:-}"
export GCP_PROFILER_VERBOSE="${GCP_PROFILER_VERBOSE:-0}"

require_cmd kubectl

export DEPLOY_ENV="${DEPLOY_ENV:-local}"
export IMAGE_REGISTRY="$(image_registry)"
export IMAGE_TAG="${IMAGE_TAG:-local}"
export IMAGE_PULL_POLICY="${IMAGE_PULL_POLICY:-IfNotPresent}"
export APP_REPLICAS="${APP_REPLICAS:-1}"

NAMESPACE="${NAMESPACE:-nr-profiler-demo}"
RUN_LOAD_TEST="${RUN_LOAD_TEST:-false}"

if [[ -z "${NEW_RELIC_LICENSE_KEY:-}" ]]; then
  die "Set NEW_RELIC_LICENSE_KEY (export or add to .env) — required for logs, metrics, traces, and profiler"
fi

ensure_kind_context

render_k8s_manifests "$ROOT_DIR/.k8s-rendered"
RENDER_DIR="$ROOT_DIR/.k8s-rendered"

log "Deploying to kind (namespace=$NAMESPACE registry=$(image_registry))"
kubectl apply -f "$RENDER_DIR/namespace.yaml"

log "Creating/updating New Relic license secret"
kubectl create secret generic newrelic-license \
  -n "$NAMESPACE" \
  --from-literal=license_key="$NEW_RELIC_LICENSE_KEY" \
  --dry-run=client -o yaml | kubectl apply -f -

log "Applying ConfigMaps and datastores"
kubectl apply -f "$RENDER_DIR/configmap.yaml"
kubectl apply -f "$RENDER_DIR/redis.yaml"
kubectl apply -f "$RENDER_DIR/postgres.yaml"

log "Waiting for postgres and redis"
kubectl wait --for=condition=available deployment/redis -n "$NAMESPACE" --timeout=180s
kubectl wait --for=condition=available deployment/postgres -n "$NAMESPACE" --timeout=180s

log "Applying application deployments"
kubectl apply -f "$RENDER_DIR/bar-app.yaml"
kubectl apply -f "$RENDER_DIR/foo-app.yaml"

wait_for_rollout "$NAMESPACE" bar-app foo-app

log "foo-app: http://127.0.0.1:8000"
log "bar-app: kubectl port-forward svc/bar-app 8001:8000 -n $NAMESPACE"
log "New Relic APM: foo-app-demo-${DEPLOY_ENV}, bar-app-demo-${DEPLOY_ENV}"

if [[ "$RUN_LOAD_TEST" == "true" ]]; then
  "$SCRIPT_DIR/run-load-test.sh"
fi
