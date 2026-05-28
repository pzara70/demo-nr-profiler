#!/usr/bin/env bash
# Create Kubernetes secret for Google Cloud Profiler credentials (foo-app).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

load_dotenv

KEY_FILE="${1:-}"
NAMESPACE="${NAMESPACE:-nr-profiler-demo}"

if [[ -z "$KEY_FILE" || ! -f "$KEY_FILE" ]]; then
  die "Usage: $0 /path/to/gcp-service-account.json"
fi

require_cmd kubectl
ensure_kind_context

log "Creating secret gcp-credentials in namespace $NAMESPACE"
kubectl create secret generic gcp-credentials \
  -n "$NAMESPACE" \
  --from-file=credentials.json="$KEY_FILE" \
  --dry-run=client -o yaml | kubectl apply -f -

log "Done. Set in .env: GCP_PROFILER_ENABLED=true and GCP_PROJECT_ID=<your-project>"
log "Redeploy foo-app: ./scripts/build-images.sh && kubectl rollout restart deployment/foo-app -n $NAMESPACE"
