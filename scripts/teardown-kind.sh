#!/usr/bin/env bash
# Delete the kind cluster (and all demo workloads).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

require_cmd kind

CLUSTER="$(kind_cluster_name)"
DELETE_CLUSTER="${DELETE_CLUSTER:-true}"

if [[ "${DELETE_REGISTRY:-false}" == "true" ]]; then
  reg_name="$(local_registry_name)"
  if docker inspect "$reg_name" >/dev/null 2>&1; then
    log "Removing local registry container $reg_name"
    docker rm -f "$reg_name"
  fi
fi

if [[ "$DELETE_CLUSTER" == "true" ]]; then
  if kind get clusters 2>/dev/null | grep -qx "$CLUSTER"; then
    log "Deleting kind cluster $CLUSTER"
    kind delete cluster --name "$CLUSTER"
  else
    log "kind cluster $CLUSTER not found"
  fi
else
  require_cmd kubectl
  ensure_kind_context
  log "Deleting namespace nr-profiler-demo only (cluster kept)"
  kubectl delete namespace nr-profiler-demo --ignore-not-found --wait=true
fi
