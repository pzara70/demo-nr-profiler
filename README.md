# New Relic Profiler Demo (GKE)

Demo project that runs **foo-app** and **bar-app** on GKE (or locally via Docker Compose), instruments them with the **New Relic Python agent** (profiler, logs, metrics, distributed tracing), and drives load with **Locust** so you can validate CPU/memory profiles in New Relic.

## Architecture

```mermaid
flowchart LR
  subgraph clients
    Locust[Locust load test]
  end
  subgraph gke[nr-profiler-demo namespace]
    Foo[foo-app]
    Bar[bar-app]
    Redis[(Redis)]
    PG[(Postgres)]
  end
  NR[New Relic]
  Locust --> Foo
  Locust --> Bar
  Foo -->|HTTP /v1/bar/cache| Bar
  Foo -->|PokéAPI| PokeAPI[pokeapi.co]
  Bar --> Redis
  Bar --> PG
  Foo --> NR
  Bar --> NR
```

| Component | Role |
|-----------|------|
| **foo-app** | Public API; proxies cache to bar-app; demo CPU/memory endpoints |
| **bar-app** | Redis + Postgres; demo CPU/memory endpoints |
| **Locust** | Headless load against profiler and integration routes |
| **New Relic agent** | APM, logs, metrics, distributed tracing, **thread profiler** + **code-level metrics** |

### Profiler endpoints

Both apps expose:

- `GET /v1/demo/cpu?iterations=3&matrix_size=72` — matrix math CPU burn
- `GET /v1/demo/memory?megabytes=48&hold_seconds=0.75` — heap allocation hold

These are intentionally heavy so flame graphs and memory views populate under load.

## Prerequisites

- Docker
- `kubectl` + a GKE cluster (for cloud deploy)
- `gcloud` (to push images to Artifact Registry)
- New Relic **license key** and APM enabled on your account

## Quick start (local)

```bash
cp .env.example .env
# Edit .env and set NEW_RELIC_LICENSE_KEY

chmod +x scripts/*.sh scripts/lib/common.sh

# Build and start stack
./scripts/build-images.sh
docker compose up -d

# Optional: seed Redis for cache hits
docker compose exec redis redis-cli SET demo-key-1 "hello-from-demo"

# Run load test (~5 minutes by default)
./scripts/run-load-test.sh local
```

- foo-app: http://127.0.0.1:8000  
- bar-app: http://127.0.0.1:8001  

Verify profiler routes manually:

```bash
curl "http://127.0.0.1:8000/v1/demo/cpu?iterations=4&matrix_size=96"
curl "http://127.0.0.1:8001/v1/demo/memory?megabytes=64&hold_seconds=1"
```

In New Relic, open **APM → Applications** and look for `foo-app-demo-local` and `bar-app-demo-local`. Under each app, use **Profiler** / **Code-level metrics** after load has run for several minutes.

## GKE deploy

### 1. Build and push images

```bash
export IMAGE_REGISTRY=us-docker.pkg.dev/YOUR_PROJECT/demo-nr-profiler
export IMAGE_TAG=$(git rev-parse --short HEAD)

gcloud auth configure-docker us-docker.pkg.dev

./scripts/build-images.sh
PUSH=true IMAGE_REGISTRY=$IMAGE_REGISTRY IMAGE_TAG=$IMAGE_TAG ./scripts/build-images.sh
```

Or use `./scripts/push-images-gcr.sh` after setting `IMAGE_REGISTRY`.

### 2. Configure cluster access

```bash
gcloud container clusters get-credentials YOUR_CLUSTER --region YOUR_REGION
```

### 3. Deploy

```bash
export NEW_RELIC_LICENSE_KEY=your_key
export IMAGE_REGISTRY=us-docker.pkg.dev/YOUR_PROJECT/demo-nr-profiler
export IMAGE_TAG=your_tag

./scripts/deploy-gke.sh
```

This applies namespace, Redis, Postgres, foo-app (LoadBalancer), and bar-app. The New Relic license is stored in a Kubernetes secret `newrelic-license`.

### 4. Run load test on the cluster

```bash
export IMAGE_REGISTRY=...
export IMAGE_TAG=...
./scripts/run-load-test.sh gke
```

Or deploy with the job in one step:

```bash
RUN_LOAD_TEST=true ./scripts/deploy-gke.sh
```

GKE app names in New Relic: `foo-app-demo-gke`, `bar-app-demo-gke`.

## Scripts

| Script | Purpose |
|--------|---------|
| `scripts/build-images.sh` | Build foo-app, bar-app, Locust images |
| `scripts/push-images-gcr.sh` | Build and push to `IMAGE_REGISTRY` |
| `scripts/deploy-gke.sh` | Render manifests, apply to GKE, wait for rollouts |
| `scripts/run-load-test.sh` | Locust locally (`local`) or as K8s Job (`gke`) |

Environment variables are documented in `.env.example`.

## New Relic agent configuration

- Config file per app: `application-code-example/*/newrelic.ini`
- Process wrapper: `newrelic-admin run-program uvicorn ...` (see Dockerfiles)
- Profiler flags: `thread_profiler.enabled`, `code_level_metrics.enabled` (also overridable via `NEW_RELIC_THREAD_PROFILER_ENABLED`, `NEW_RELIC_CODE_LEVEL_METRICS_ENABLED`)
- Logs forwarded with `application_logging.forwarding.enabled`

## Application source

- `application-code-example/foo-app` — FastAPI + httpx integrations  
- `application-code-example/bar-app` — FastAPI + Redis + Postgres  

Demo-specific code:

- `src/demo/workload.py` — CPU/memory workloads  
- `src/routes/v1/demo_profiler.py` — HTTP routes  

## Cleanup (GKE)

```bash
kubectl delete namespace nr-profiler-demo
```

## Troubleshooting

| Symptom | Check |
|---------|--------|
| No data in NR | `NEW_RELIC_LICENSE_KEY` set; agent logs in pod: `kubectl logs deploy/foo-app -n nr-profiler-demo` |
| Profiler empty | Run load test 5–10+ minutes; profiler samples need sustained traffic |
| bar-app 503 on cache | Seed Redis or expect 404/miss paths (Locust treats as success) |
| Image pull errors | `IMAGE_REGISTRY` / `IMAGE_TAG` match pushed tags in rendered manifests |
