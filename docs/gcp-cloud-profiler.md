# Google Cloud Profiler (foo-app)

foo-app exports CPU and wall-time profiles to **Google Cloud Profiler** in addition to New Relic. Only **foo-app** is instrumented; bar-app is unchanged.

## Important: API is not enabled “in kind”

**Cloud Profiler API** (`cloudprofiler.googleapis.com`) is enabled on your **GCP project** in Google Cloud Console or via `gcloud` — not inside the kind cluster. kind pods only need:

- Outbound HTTPS to `cloudprofiler.googleapis.com`
- Valid service account credentials mounted in foo-app
- The `google-cloud-profiler` Python package in the **foo-app image** (rebuild after code changes)

Run diagnostics:

```bash
./scripts/check-gcp-profiler.sh
```

## GCP setup

1. **Enable API** on your GCP project (not on kind):

```bash
gcloud services enable cloudprofiler.googleapis.com --project=YOUR_PROJECT_ID
```

Or: [Cloud Profiler API](https://console.cloud.google.com/apis/library/cloudprofiler.googleapis.com)

2. **Service account** with role:
   - `roles/cloudprofiler.agent` (Cloud Profiler Agent)

3. **Download JSON key** for the service account.

4. **Python**: Official agent supports Python 3.7–3.11 per Google docs; this demo uses 3.12 — validate in your project before production.

## Local / kind configuration

Add to `.env`:

```bash
GCP_PROFILER_ENABLED=true
GCP_PROJECT_ID=your-real-gcp-project-id   # must match service account JSON project_id
GCP_PROFILER_VERBOSE=1   # optional: agent debug logs
```

If `GCP_PROJECT_ID` is wrong, foo-app can still read `project_id` from the mounted credentials JSON.

Create the credentials secret (pods reach GCP over the internet from kind):

```bash
./scripts/create-gcp-credentials-secret.sh ~/keys/foo-profiler-sa.json
```

Rebuild and redeploy foo-app:

```bash
./scripts/build-images.sh
./scripts/deploy-k8s.sh
# or: kubectl rollout restart deployment/foo-app -n nr-profiler-demo
```

Generate load so profiles appear:

```bash
./scripts/run-load-test.sh
```

## Verify in GCP Console

1. Open [Cloud Profiler](https://console.cloud.google.com/profiler)
2. Select project `GCP_PROJECT_ID`
3. Service: **foo-app**
4. Version: image tag (e.g. `local`)

Profiles update after a few minutes of sustained CPU work (`/v1/demo/cpu` helps).

## Application behavior

- Module: `application-code-example/foo-app/src/gcp_profiler.py`
- Started at import time in `src/app.py` (before request handling)
- Disabled when `GOOGLE_CLOUD_PROFILER_ENABLED` is not `true`
- Uses `GOOGLE_APPLICATION_CREDENTIALS=/var/secrets/gcp/credentials.json` from the `gcp-credentials` secret

## Environment variables (foo-app Deployment)

| Variable | Description |
|----------|-------------|
| `GOOGLE_CLOUD_PROFILER_ENABLED` | `true` to start the agent |
| `GOOGLE_CLOUD_PROJECT` | GCP project ID |
| `GOOGLE_CLOUD_PROFILER_SERVICE` | Profiler service name (`foo-app`) |
| `GOOGLE_CLOUD_PROFILER_SERVICE_VERSION` | Version label (image tag) |
| `GOOGLE_APPLICATION_CREDENTIALS` | Path to mounted SA JSON |

## Troubleshooting

| Issue | Action |
|-------|--------|
| Profiler disabled in logs | Set `GCP_PROFILER_ENABLED=true` and redeploy |
| `No module named googlecloudprofiler` | Rebuild image: `./scripts/build-images.sh` then restart foo-app |
| `GOOGLE_CLOUD_PROJECT=your-gcp-project-id` | Fix `.env` `GCP_PROJECT_ID` and `./scripts/deploy-k8s.sh` |
| `credentials file not found` | Run `create-gcp-credentials-secret.sh` |
| No profiles in console | Run `./scripts/check-gcp-profiler.sh`; enable API on GCP project; load 5+ min |
| Auth errors from kind | Ensure egress to `cloudprofiler.googleapis.com`; SA has `roles/cloudprofiler.agent` |
| `check-gcp-profiler` shows HTTP 404 on egress | **Normal** — API root has no page; look for `OK: cluster can reach cloudprofiler.googleapis.com` |
| Egress shows HTTP `000` | Real network failure — fix DNS/firewall on the machine running kind |
