# New Relic Profiler Demo

Local demo running **foo-app** and **bar-app** on **[kind](https://kind.sigs.k8s.io/)**. Container images are stored in a **local Docker registry** at `localhost:5001`; the cluster pulls from there. The **New Relic Python agent** exports **logs, metrics, traces, and profiler** data. **Locust** runs as a Kubernetes Job to generate load.

## Operational workflow

End-to-end flow (first time):

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────────┐
│ kind-registry   │◄────│ build-images.sh  │     │ kind-create-cluster │
│ localhost:5001  │     │ docker push      │     │ + mirror config     │
└────────┬────────┘     └──────────────────┘     └──────────┬──────────┘
         │ pull                                            │
         ▼                                                   ▼
┌────────────────────────────────────────────────────────────────────┐
│ kind cluster: nr-profiler-demo / namespace: nr-profiler-demo       │
│  redis · postgres · foo-app · bar-app  (+ locust Job for load)     │
└────────────────────────────────────────────────────────────────────┘
         │
         ▼ HTTPS
    New Relic
```

| Step | Command | What happens |
|------|---------|----------------|
| **1** | Configure Docker + `.env` | Insecure registry + `NEW_RELIC_LICENSE_KEY` |
| **2** | `./scripts/deploy-kind.sh` | Registry → kind cluster → build/push images → deploy apps |
| **3** | Verify pods + HTTP | `kubectl get pods`, `curl localhost:8000/health/live` |
| **4** | `./scripts/seed-redis.sh` | Optional cache keys for integration routes |
| **5** | `./scripts/run-load-test.sh` | Locust Job in the cluster (profiler traffic) |
| **6** | New Relic UI | APM apps `foo-app-demo-local`, `bar-app-demo-local` |

After code changes: `./scripts/build-images.sh` then `kubectl rollout restart deployment/foo-app deployment/bar-app -n nr-profiler-demo` (or repeat step 2).

Teardown: `./scripts/teardown-kind.sh`

---

### Step 1 — Prerequisites and Docker registry

**Tools:** Docker, [kind](https://kind.sigs.k8s.io/docs/user/quick-start/#installation), `kubectl`, New Relic license key.

**Insecure registry** (local registry uses HTTP). Docker Desktop → Settings → Docker Engine:

```json
{
  "insecure-registries": ["localhost:5001", "127.0.0.1:5001"]
}
```

Apply and restart Docker.

**Environment file:**

```bash
cp .env.example .env
# Edit .env — set NEW_RELIC_LICENSE_KEY
chmod +x scripts/*.sh scripts/lib/common.sh
```

| Variable | Default | Purpose |
|----------|---------|---------|
| `NEW_RELIC_LICENSE_KEY` | — | **Required** for agent ingest |
| `LOCAL_REGISTRY` / `IMAGE_REGISTRY` | `localhost:5001` | Image prefix for build, push, and Kubernetes |
| `IMAGE_TAG` | `local` | Tag for all demo images |
| `KIND_CLUSTER_NAME` | `nr-profiler-demo` | kind cluster name |
| `DEPLOY_ENV` | `local` | Suffix in New Relic app names |
| `RUN_LOAD_TEST` | `false` | Set `true` to run Locust at end of deploy |

---

### Step 2 — Deploy

```bash
./scripts/deploy-kind.sh
```

`./scripts/setup-local.sh` runs the same commands.

This script, in order:

1. Starts **`kind-registry`** (`registry:2` on `127.0.0.1:5001`) if not already running
2. Creates kind cluster **`nr-profiler-demo`** (or reuses it) using `kind/kind-config.yaml`
3. Configures each node to pull `localhost:5001/*` via the registry mirror ([kind docs](https://kind.sigs.k8s.io/docs/user/local-registry/))
4. Builds and **pushes** images:
   - `localhost:5001/foo-app:local`
   - `localhost:5001/bar-app:local`
   - `localhost:5001/locust:local`
5. Applies Kubernetes manifests (Redis, Postgres, foo-app, bar-app, New Relic secret)

Deploy only (cluster and images already exist):

```bash
source .env
./scripts/deploy-k8s.sh
```

---

### Step 3 — Verify

```bash
kubectl config use-context kind-nr-profiler-demo
kubectl get pods -n nr-profiler-demo
```

All pods should be `Running`.

```bash
curl http://127.0.0.1:8000/health/live
```

| Service | Access |
|---------|--------|
| foo-app | http://127.0.0.1:8000 (NodePort via kind port mapping) |
| bar-app | `kubectl port-forward svc/bar-app 8001:8000 -n nr-profiler-demo` |

Confirm images in the local registry:

```bash
curl -s http://localhost:5001/v2/_catalog
curl -s http://localhost:5001/v2/foo-app/tags/list
```

---

### Step 4 — Seed Redis (optional)

```bash
./scripts/seed-redis.sh
```

Creates `demo-key-1` … `demo-key-20` for cache-hit paths on `/v1/bar/cache/...`.

---

### Step 5 — Load test

```bash
./scripts/run-load-test.sh
```

This **builds and pushes** `localhost:5001/locust:local`, verifies it in the registry, refreshes the kind registry mirror, then runs the Locust **Job** with `imagePullPolicy: Always`. Duration and concurrency come from `.env` (`LOCUST_RUN_TIME`, `LOCUST_USERS`, etc.).

Deploy and load test together:

```bash
RUN_LOAD_TEST=true ./scripts/deploy-kind.sh
```

---

### Step 6 — Verify New Relic

| Signal | Where to look |
|--------|----------------|
| APM / traces | `foo-app-demo-local`, `bar-app-demo-local` |
| Distributed tracing | foo → bar on `/v1/bar/cache/...` |
| Logs | Logs UI (forwarded from stdout) |
| Profiler | After 5–10+ min of Locust; `burn_cpu`, `hold_memory` in `src/demo/workload.py` |

```bash
kubectl logs deploy/foo-app -n nr-profiler-demo -c foo-app | head -40
```

---

## Rebuild after code changes

```bash
./scripts/build-images.sh
kubectl rollout restart deployment/foo-app deployment/bar-app -n nr-profiler-demo
```

Locust image changed too:

```bash
./scripts/build-images.sh
./scripts/run-load-test.sh
```

Full reset and redeploy:

```bash
./scripts/deploy-kind.sh
```

---

## Profiler endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /v1/demo/cpu?iterations=3&matrix_size=72` | CPU burn |
| `GET /v1/demo/memory?megabytes=48&hold_seconds=0.75` | Memory hold |

```bash
curl "http://127.0.0.1:8000/v1/demo/cpu?iterations=4&matrix_size=96"
curl "http://127.0.0.1:8000/v1/pokemon/pikachu"
curl "http://127.0.0.1:8000/v1/bar/cache/demo-key-1"
```

---

## Scripts

| Script | When to use |
|--------|-------------|
| `scripts/deploy-kind.sh` | **Main entry** — registry + cluster + build/push + deploy |
| `scripts/setup-local.sh` | Same as `deploy-kind.sh` |
| `scripts/kind-create-cluster.sh` | Registry + kind cluster only (no build/deploy) |
| `scripts/build-images.sh` | Build and push to `localhost:5001` |
| `scripts/deploy-k8s.sh` | Apply manifests (images must already be in registry) |
| `scripts/run-load-test.sh` | Build/push Locust to registry, then Locust Job |
| `scripts/seed-redis.sh` | Seed Redis keys |
| `scripts/teardown-kind.sh` | Delete kind cluster |
| `scripts/create-gcp-credentials-secret.sh` | Mount GCP SA key for Cloud Profiler (foo-app) |
| `scripts/check-gcp-profiler.sh` | Verify API, image, pod env, and network |

---

## Google Cloud Profiler (foo-app)

foo-app exports CPU/wall profiles to **[Cloud Profiler](https://console.cloud.google.com/profiler)** in your GCP project (in addition to New Relic).

```bash
# .env
GCP_PROFILER_ENABLED=true
GCP_PROJECT_ID=your-gcp-project-id

./scripts/create-gcp-credentials-secret.sh /path/to/profiler-sa.json
./scripts/build-images.sh
./scripts/deploy-k8s.sh
./scripts/run-load-test.sh
```

See [docs/gcp-cloud-profiler.md](docs/gcp-cloud-profiler.md). The API is enabled on the **GCP project**, not in kind:

```bash
./scripts/check-gcp-profiler.sh
gcloud services enable cloudprofiler.googleapis.com --project=YOUR_PROJECT_ID
```

---

## New Relic agent

Apps start via the agent wrapper:

```dockerfile
CMD ["newrelic-admin", "run-program", "uvicorn", "src.app:app", "--host", "0.0.0.0", "--port", "8000"]
```

Config: `application-code-example/*/newrelic.ini` plus env from `k8s/configmap.yaml` and Deployments (`NEW_RELIC_LICENSE_KEY` from secret `newrelic-license`).

| Signal | Setting |
|--------|---------|
| Traces | `distributed_tracing.enabled` |
| Metrics | APM + `code_level_metrics.enabled` |
| Logs | `application_logging.forwarding.enabled` |
| Profiler | `thread_profiler.enabled` |

Pods need outbound HTTPS to New Relic.

---

## Cleanup

```bash
./scripts/teardown-kind.sh
```

Also remove the registry container:

```bash
DELETE_REGISTRY=true ./scripts/teardown-kind.sh
```

Keep cluster and registry, delete workloads only:

```bash
DELETE_CLUSTER=false ./scripts/teardown-kind.sh
```

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `docker push` fails (HTTPS / denied) | Add `localhost:5001` to Docker **insecure-registries** (step 1) |
| `ImagePullBackOff` | Run `./scripts/build-images.sh`; verify `curl http://localhost:5001/v2/_catalog` |
| Pull 404 / `ErrImagePull` | `./scripts/kind-create-cluster.sh` to refresh node mirror config |
| No New Relic data | Check `NEW_RELIC_LICENSE_KEY`, pod egress, agent logs |
| `localhost:8000` refused | `kubectl get pods,svc -n nr-profiler-demo`; see `kind/kind-config.yaml` port map |
| Locust `Connection refused` | In-cluster use `http://foo-app:8000` (Service port 8000); re-apply `k8s/foo-app.yaml` if it was port 80 |
| Egress check HTTP **404** | **Expected** for `https://cloudprofiler.googleapis.com/` — not a failure; need HTTP `000` to indicate no route |
| Wrong kubectl context | `kubectl config use-context kind-nr-profiler-demo` |
| Empty profiler | Run `./scripts/run-load-test.sh` for at least 5–10 minutes |

---

## Project layout

```
demo-nr-profiler/
├── application-code-example/
│   ├── foo-app/
│   └── bar-app/
├── kind/kind-config.yaml    # kind cluster + registry mirror
├── k8s/                     # templates (rendered to .k8s-rendered/)
├── locust/
├── scripts/
└── .env.example
```
