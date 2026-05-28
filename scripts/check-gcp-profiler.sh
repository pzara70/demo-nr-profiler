#!/usr/bin/env bash
# Diagnose Google Cloud Profiler setup (API is on the GCP project, not inside kind).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

load_dotenv

PROJECT="${GCP_PROJECT_ID:-}"
NAMESPACE="${NAMESPACE:-nr-profiler-demo}"

log "=== Cloud Profiler diagnostics ==="
log ""
log "Note: cloudprofiler.googleapis.com is enabled on your GCP PROJECT,"
log "      not on the kind cluster. kind pods only need outbound HTTPS to Google."

if [[ -z "$PROJECT" || "$PROJECT" == "your-gcp-project-id" ]]; then
  PROJECT=""
  if [[ -f "${GOOGLE_APPLICATION_CREDENTIALS:-}" ]]; then
    PROJECT="$(python3 -c "import json; print(json.load(open('$GOOGLE_APPLICATION_CREDENTIALS'))['project_id'])" 2>/dev/null || true)"
  fi
  if [[ -z "$PROJECT" ]] && kubectl get secret gcp-credentials -n "$NAMESPACE" >/dev/null 2>&1; then
    PROJECT="$(kubectl get secret gcp-credentials -n "$NAMESPACE" -o jsonpath='{.data.credentials\.json}' 2>/dev/null | base64 -d | python3 -c "import json,sys; print(json.load(sys.stdin)['project_id'])" 2>/dev/null || true)"
  fi
fi

if [[ -n "$PROJECT" ]]; then
  log "GCP project: $PROJECT"
  if command -v gcloud >/dev/null 2>&1; then
    log ""
    log "--- Cloud Profiler API (GCP project) ---"
    if gcloud services list --enabled --project="$PROJECT" \
      --filter='name:cloudprofiler.googleapis.com' --format='value(name)' 2>/dev/null | grep -q cloudprofiler; then
      log "ENABLED: cloudprofiler.googleapis.com"
    else
      log "NOT ENABLED. Run:"
      log "  gcloud services enable cloudprofiler.googleapis.com --project=$PROJECT"
    fi
  else
    log "gcloud not installed — enable API manually in Cloud Console"
  fi
else
  log "WARN: Set GCP_PROJECT_ID in .env to your real GCP project id"
fi

if command -v kubectl >/dev/null 2>&1; then
  ensure_kind_context 2>/dev/null || true
  log ""
  log "--- foo-app pod (kind) ---"
  if kubectl get deploy/foo-app -n "$NAMESPACE" >/dev/null 2>&1; then
    kubectl exec -n "$NAMESPACE" deploy/foo-app -c foo-app -- env 2>/dev/null | grep -E '^GOOGLE_|^GCP_' | sort || true
    log ""
    log "--- Profiler Python module ---"
    kubectl exec -n "$NAMESPACE" deploy/foo-app -c foo-app -- python3 -c \
      "import googlecloudprofiler; print('googlecloudprofiler OK')" 2>&1 || \
      log "MISSING: rebuild with ./scripts/build-images.sh && redeploy foo-app"
    log ""
    check_cluster_egress_to_profiler_api "$NAMESPACE"
    log ""
    log "--- Recent profiler log lines ---"
    kubectl logs -n "$NAMESPACE" deploy/foo-app -c foo-app --tail=500 2>/dev/null | \
      grep -iE 'profiler|googlecloud|GCP' | tail -10 || log "(no profiler messages — check startup logs)"
  else
    log "foo-app deployment not found in $NAMESPACE"
  fi
fi

log ""
log "=== Done ==="
