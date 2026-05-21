#!/usr/bin/env bash
# Create kind cluster and local Docker registry (https://kind.sigs.k8s.io/docs/user/local-registry/).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

require_cmd kind
require_cmd kubectl
require_cmd docker

CLUSTER="$(kind_cluster_name)"
CONFIG="$ROOT_DIR/kind/kind-config.yaml"

ensure_local_registry

if kind get clusters 2>/dev/null | grep -qx "$CLUSTER"; then
  log "kind cluster '$CLUSTER' already exists"
else
  log "Creating kind cluster '$CLUSTER'"
  kind create cluster --name "$CLUSTER" --config "$CONFIG"
fi

ensure_kind_context
setup_kind_local_registry

kubectl cluster-info --context "$(kind_kube_context)"
log "kubectl context: $(kind_kube_context)"
log "Local registry: $(local_registry_hostport) (push images here; cluster pulls via mirror)"
