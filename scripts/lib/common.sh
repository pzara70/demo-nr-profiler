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

render_k8s_manifests() {
  local registry="${IMAGE_REGISTRY:?Set IMAGE_REGISTRY (e.g. us-docker.pkg.dev/PROJECT/repo)}"
  local tag="${IMAGE_TAG:-latest}"
  local out_dir="${1:-$ROOT_DIR/.k8s-rendered}"

  mkdir -p "$out_dir"
  for manifest in "$ROOT_DIR"/k8s/*.yaml; do
    [[ -f "$manifest" ]] || continue
    sed \
      -e "s|IMAGE_REGISTRY|${registry}|g" \
      -e "s|IMAGE_TAG|${tag}|g" \
      "$manifest" >"$out_dir/$(basename "$manifest")"
  done
  log "Rendered manifests to $out_dir (registry=$registry tag=$tag)"
}

wait_for_rollout() {
  local namespace="${1:-nr-profiler-demo}"
  shift
  for deployment in "$@"; do
    log "Waiting for deployment/$deployment"
    kubectl rollout status "deployment/$deployment" -n "$namespace" --timeout=300s
  done
}
