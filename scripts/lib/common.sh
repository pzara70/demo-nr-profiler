#!/usr/bin/env bash
# Shared helpers for demo-nr-profiler scripts.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

log() {
  printf '[%s] %s\n' "$(date -u +%H:%M:%S)" "$*"
}

die() {
  log "ERROR: $*"
  exit 1
}

require_cmd() {
  local cmd="$1"
  command -v "$cmd" >/dev/null 2>&1 || die "Required command not found: $cmd"
}

local_registry_name() {
  printf '%s' "${LOCAL_REGISTRY_NAME:-kind-registry}"
}

local_registry_port() {
  printf '%s' "${LOCAL_REGISTRY_PORT:-5001}"
}

# Host-visible registry (build/tag/push from your machine).
local_registry_hostport() {
  printf '%s' "${LOCAL_REGISTRY:-localhost:5001}"
}

image_registry() {
  printf '%s' "${IMAGE_REGISTRY:-$(local_registry_hostport)}"
}

kind_cluster_name() {
  printf '%s' "${KIND_CLUSTER_NAME:-nr-profiler-demo}"
}

kind_kube_context() {
  printf 'kind-%s' "$(kind_cluster_name)"
}

image_ref() {
  local name="$1"
  printf '%s/%s:%s' "$(image_registry)" "$name" "${IMAGE_TAG:-local}"
}

load_dotenv() {
  if [[ -f "$ROOT_DIR/.env" ]]; then
    set -a
    # shellcheck disable=SC1091
    source "$ROOT_DIR/.env"
    set +a
  fi
}

build_and_push_image() {
  local name="$1"
  local context_dir="$2"
  local image
  image="$(image_ref "$name")"

  require_cmd docker
  ensure_local_registry

  log "Building $name -> $image"
  docker build -t "$image" "$context_dir"

  log "Pushing $image to local registry"
  if ! docker push "$image"; then
    die "docker push failed for $image. Add insecure registry in Docker Desktop:
  \"insecure-registries\": [\"$(local_registry_hostport)\", \"127.0.0.1:$(local_registry_port)\"]"
  fi
}

verify_image_in_registry() {
  local name="$1"
  local tag="${IMAGE_TAG:-local}"
  local port
  port="$(local_registry_port)"

  if curl -sf "http://127.0.0.1:${port}/v2/${name}/tags/list" | grep -q "\"${tag}\""; then
    log "Registry contains ${name}:${tag}"
    return 0
  fi
  die "Image ${name}:${tag} not found in local registry (http://127.0.0.1:${port})"
}

render_k8s_manifests() {
  local registry
  registry="$(image_registry)"
  local tag="${IMAGE_TAG:-local}"
  local pull_policy="${IMAGE_PULL_POLICY:-IfNotPresent}"
  local replicas="${APP_REPLICAS:-1}"
  local deploy_env="${DEPLOY_ENV:-local}"
  local out_dir="${1:-$ROOT_DIR/.k8s-rendered}"
  local foo_node_port_line="      nodePort: ${FOO_NODE_PORT:-30080}"
  local locust_users="${LOCUST_USERS:-30}"
  local locust_spawn_rate="${LOCUST_SPAWN_RATE:-5}"
  local locust_run_time="${LOCUST_RUN_TIME:-10m}"
  local gcp_profiler_enabled="${GCP_PROFILER_ENABLED:-false}"
  local gcp_project_id="${GCP_PROJECT_ID:-}"
  local gcp_profiler_verbose="${GCP_PROFILER_VERBOSE:-0}"

  if [[ "$gcp_profiler_enabled" == "true" && (
    -z "$gcp_project_id" ||
    "$gcp_project_id" == "your-gcp-project-id" ||
    "$gcp_project_id" == "YOUR_GCP_PROJECT_ID"
  ) ]]; then
    die "GCP_PROFILER_ENABLED=true but GCP_PROJECT_ID is unset or still a placeholder. \
Set GCP_PROJECT_ID to your real GCP project (must match the service account JSON project_id)."
  fi

  mkdir -p "$out_dir"
  for manifest in "$ROOT_DIR"/k8s/*.yaml; do
    [[ -f "$manifest" ]] || continue
    sed \
      -e "s|IMAGE_REGISTRY|${registry}|g" \
      -e "s|IMAGE_TAG|${tag}|g" \
      -e "s|IMAGE_PULL_POLICY|${pull_policy}|g" \
      -e "s|APP_REPLICAS|${replicas}|g" \
      -e "s|DEPLOY_ENV|${deploy_env}|g" \
      -e "s|FOO_NODE_PORT_LINE|${foo_node_port_line}|g" \
      -e "s|LOCUST_USERS_VALUE|${locust_users}|g" \
      -e "s|LOCUST_SPAWN_RATE_VALUE|${locust_spawn_rate}|g" \
      -e "s|LOCUST_RUN_TIME_VALUE|${locust_run_time}|g" \
      -e "s|GCP_PROFILER_ENABLED|${gcp_profiler_enabled}|g" \
      -e "s|GCP_PROJECT_ID|${gcp_project_id}|g" \
      -e "s|GCP_PROFILER_VERBOSE|${gcp_profiler_verbose}|g" \
      "$manifest" >"$out_dir/$(basename "$manifest")"
  done
  log "Rendered manifests to $out_dir (registry=$registry tag=$tag)"
}

ensure_local_registry() {
  require_cmd docker
  local reg_name reg_port
  reg_name="$(local_registry_name)"
  reg_port="$(local_registry_port)"

  if docker inspect "$reg_name" >/dev/null 2>&1; then
    log "Local registry container '$reg_name' already running"
    return 0
  fi

  log "Starting local registry '$reg_name' on 127.0.0.1:${reg_port}"
  docker run -d \
    --restart=always \
    -p "127.0.0.1:${reg_port}:5000" \
    --name "$reg_name" \
    registry:2
}

connect_registry_to_kind_network() {
  local reg_name
  reg_name="$(local_registry_name)"
  if docker network connect kind "$reg_name" 2>/dev/null; then
    log "Connected $reg_name to docker network 'kind'"
  else
    log "Registry already on kind network (or connect skipped)"
  fi
}

apply_local_registry_configmap() {
  local hostport
  hostport="$(local_registry_hostport)"
  kubectl apply -f - <<EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: local-registry-hosting
  namespace: kube-public
data:
  localRegistryHosting.v1: |
    host: ${hostport}
    help: https://kind.sigs.k8s.io/docs/user/local-registry/
EOF
  log "Applied local-registry-hosting ConfigMap (host=${hostport})"
}

configure_kind_registry_on_nodes() {
  local reg_name hostport registry_dir node
  reg_name="$(local_registry_name)"
  hostport="$(local_registry_hostport)"
  registry_dir="/etc/containerd/certs.d/${hostport}"

  for node in $(kind get nodes --name "$(kind_cluster_name)"); do
    log "Configuring registry mirror on node $node"
    docker exec "$node" mkdir -p "${registry_dir}"
    docker exec -i "$node" tee "${registry_dir}/hosts.toml" >/dev/null <<EOF
server = "http://${reg_name}:5000"

[host."http://${reg_name}:5000"]
EOF
  done
}

setup_kind_local_registry() {
  ensure_kind_context
  connect_registry_to_kind_network
  apply_local_registry_configmap
  configure_kind_registry_on_nodes
}

ensure_kind_context() {
  local ctx
  ctx="$(kind_kube_context)"
  kubectl config use-context "$ctx" >/dev/null 2>&1 || die "kubectl context $ctx not found — run ./scripts/kind-create-cluster.sh"
}

wait_for_rollout() {
  local namespace="${1:-nr-profiler-demo}"
  shift
  for deployment in "$@"; do
    log "Waiting for deployment/$deployment"
    kubectl rollout status "deployment/$deployment" -n "$namespace" --timeout=300s
  done
}

check_cluster_egress_to_profiler_api() {
  local namespace="${1:-nr-profiler-demo}"
  local job_name="profiler-netcheck-$$"

  log "--- Egress to Google (from cluster) ---"

  if ! kubectl run "$job_name" --rm -i --restart=Never -n "$namespace" \
    --image=curlimages/curl --command -- \
    sh -c '
      set -e
      host="cloudprofiler.googleapis.com"
      code=$(curl -sS -o /dev/null -w "%{http_code}" --connect-timeout 15 "https://${host}/" || true)
      echo "HTTP status from https://${host}/ : ${code}"
      if [ "$code" = "000" ]; then
        echo "FAIL: cannot reach ${host} (DNS, firewall, or no egress)"
        exit 1
      fi
      echo "OK: cluster can reach ${host} over HTTPS (TLS + DNS work)"
      echo "NOTE: HTTP 404 on the API root URL is normal — not an error."
      echo "      The Profiler agent posts to API paths like /v2/projects/.../profiles"
      disc=$(curl -sS -o /dev/null -w "%{http_code}" --connect-timeout 15 \
        "https://${host}/\$discovery/rest?version=v2" || true)
      echo "Discovery document HTTP status: ${disc} (200 expected if API is reachable)"
    ' 2>&1; then
    log "WARN: egress check pod failed — verify kind nodes have internet access"
  fi
}

wait_for_locust_job_pod() {
  local namespace="${1:-nr-profiler-demo}"
  local timeout="${2:-300s}"

  log "Waiting for Locust pod to start (image: $(image_ref locust))"
  if ! kubectl wait --for=condition=ready pod -l job-name=locust-load-test \
    -n "$namespace" --timeout="$timeout"; then
    log "Locust pod did not become ready. Events:"
    kubectl describe pod -l job-name=locust-load-test -n "$namespace" | tail -30
    die "Locust pod failed — often ImagePullBackOff; ensure image exists: $(image_ref locust)"
  fi
}
