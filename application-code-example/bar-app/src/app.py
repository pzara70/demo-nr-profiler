# pyright: reportMissingTypeStubs=false, reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false

import logging
import sys
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from src.json_logging import configure_stdout_json_logging

configure_stdout_json_logging()

# Patch redis / asyncpg before their first import so OpenTelemetry client spans attach to
# the active trace (http.server from FastAPI). Autoinstrumentation can run too late if
# libraries are imported first.
def _otel_instrument_datastores() -> None:
    try:
        from opentelemetry.instrumentation.asyncpg import AsyncPGInstrumentor
        from opentelemetry.instrumentation.redis import RedisInstrumentor

        RedisInstrumentor().instrument()
        AsyncPGInstrumentor().instrument()
    except Exception:
        logging.getLogger(__name__).debug(
            "OpenTelemetry Redis/asyncpg instrumentation skipped", exc_info=True
        )


_otel_instrument_datastores()

import asyncpg
from fastapi import FastAPI, status
from fastapi.responses import JSONResponse
from redis.asyncio import Redis

from src.config import get_settings
from src.routes.v1.datastores import router as datastores_router
from src.routes.v1.demo_profiler import router as demo_profiler_router
from src.routes.v1.resource import router as resource_router

# logging.basicConfig(stream=sys.stdout, level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = get_settings()
    app.state.redis = None
    app.state.pg_pool = None

    try:
        app.state.redis = Redis.from_url(settings.redis_url, decode_responses=True)
        await app.state.redis.ping()
        logger.info("Connected to Redis")
    except Exception as exc:
        logger.warning("Redis unavailable: %s", exc)

    try:
        app.state.pg_pool = await asyncpg.create_pool(
            dsn=settings.postgres_url,
            min_size=1,
            max_size=5,
        )
        async with app.state.pg_pool.acquire() as conn:
            await conn.execute("SELECT 1")
        logger.info("Connected to Postgres")
    except Exception as exc:
        logger.warning("Postgres unavailable: %s", exc)

    yield

    if app.state.redis is not None:
        await app.state.redis.aclose()
    if app.state.pg_pool is not None:
        await app.state.pg_pool.close()


app = FastAPI(title="bar-app", lifespan=lifespan)
app.include_router(resource_router)
app.include_router(datastores_router)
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
