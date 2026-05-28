# pyright: reportMissingTypeStubs=false, reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false

import logging
import sys
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, status
from fastapi.responses import JSONResponse

from src.gcp_profiler import start_gcp_profiler
from src.json_logging import configure_stdout_json_logging
from src.routes.v1.demo_profiler import router as demo_profiler_router
from src.routes.v1.integrations import router as integrations_router
from src.routes.v1.resource import router as resource_router

# logging.basicConfig(stream=sys.stdout, level=logging.INFO)
configure_stdout_json_logging()
start_gcp_profiler()

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    async with httpx.AsyncClient(timeout=30.0) as http_client:
        app.state.http_client = http_client
        yield


app = FastAPI(title="foo-app", lifespan=lifespan)
app.include_router(resource_router)
app.include_router(integrations_router)
app.include_router(demo_profiler_router)


# TODO: Health checks should implement robust checks for the service and its dependencies.
# They should follow the guidelines from:
# https://www.notion.so/felix-tech/GKE-Deployment-Requirements-for-Developer-Teams-Python-only-d685456c561e4719a1427f13a0fbde58#4f07e9b7a8ed40ffa9b2b5fa17f597bb
@app.get("/health/live")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready", response_model=None)
async def ready() -> dict[str, str] | JSONResponse:
    failed_checks: dict[str, str] = {}

    if failed_checks:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "not ready", "checks": failed_checks},
        )
    return {"status": "ready"}
