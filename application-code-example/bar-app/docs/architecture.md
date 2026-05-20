# Architecture Overview

## Context
This service is a lightweight FastAPI app packaged as a container and shipped to GCP Artifact Registry. Deploy targets (e.g., Cloud Run/GKE) are environment-specific.


## Components
- **FastAPI** for HTTP API
- **Uvicorn** as ASGI server


## Observability (suggested)
- Structured logs via OpenTelemetry Logs API (`opentelemetry-api`; see `src/otel_logging.py`)
- Health/ready endpoints: `/health/live`, `/health/ready`
