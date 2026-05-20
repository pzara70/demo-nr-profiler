#!/usr/bin/env bash
# Deploy the demo stack to GKE (namespace, datastores, apps, optional load-test Job).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

require_cmd kubectl

IMAGE_REGISTRY="${IMAGE_REGISTRY:?Set IMAGE_REGISTRY (Artifact Registry or GCR prefix)}"
IMAGE_TAG="${IMAGE_TAG:-latest}"
NAMESPACE="${NAMESPACE:-nr-profiler-demo}"
RUN_LOAD_TEST="${RUN_LOAD_TEST:-false}"

if [[ -z "${NEW_RELIC_LICENSE_KEY:-}" ]]; then
  die "Set NEW_RELIC_LICENSE_KEY before deploying (export from your shell or .env)"
fi

render_k8s_manifests "$ROOT_DIR/.k8s-rendered"
RENDER_DIR="$ROOT_DIR/.k8s-rendered"

log "Ensuring namespace $NAMESPACE"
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

log "Waiting for postgres and redis pods"
kubectl wait --for=condition=available deployment/redis -n "$NAMESPACE" --timeout=180s
kubectl wait --for=condition=available deployment/postgres -n "$NAMESPACE" --timeout=180s

log "Applying application deployments"
kubectl apply -f "$RENDER_DIR/bar-app.yaml"
kubectl apply -f "$RENDER_DIR/foo-app.yaml"

wait_for_rollout "$NAMESPACE" bar-app foo-app

FOO_IP="$(kubectl get svc foo-app -n "$NAMESPACE" -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null || true)"
FOO_HOSTNAME="$(kubectl get svc foo-app -n "$NAMESPACE" -o jsonpath='{.status.loadBalancer.ingress[0].hostname}' 2>/dev/null || true)"

log "Deployments ready."
if [[ -n "$FOO_IP" ]]; then
  log "foo-app LoadBalancer IP: $FOO_IP"
elif [[ -n "$FOO_HOSTNAME" ]]; then
  log "foo-app LoadBalancer hostname: $FOO_HOSTNAME"
else
  log "foo-app external IP pending — run: kubectl get svc foo-app -n $NAMESPACE -w"
fi

if [[ "$RUN_LOAD_TEST" == "true" ]]; then
  log "Starting Locust load-test Job"
  "$SCRIPT_DIR/run-load-test.sh" gke
fi
