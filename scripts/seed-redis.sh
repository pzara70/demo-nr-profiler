#!/usr/bin/env bash
# Seed demo cache keys in Redis (kind or any kubectl context).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

require_cmd kubectl

NAMESPACE="${NAMESPACE:-nr-profiler-demo}"

ensure_kind_context

POD="$(kubectl get pods -n "$NAMESPACE" -l app=redis -o jsonpath='{.items[0].metadata.name}')"
[[ -n "$POD" ]] || die "No redis pod in namespace $NAMESPACE"

for i in $(seq 1 20); do
  kubectl exec -n "$NAMESPACE" "$POD" -- redis-cli SET "demo-key-$i" "hello-from-demo-$i" >/dev/null
done

log "Seeded demo-key-1 .. demo-key-20 in Redis"
