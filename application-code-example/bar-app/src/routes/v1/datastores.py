# pyright: reportMissingTypeStubs=false, reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false

import logging
import re
from typing import Annotated, Any

import asyncpg
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from redis.asyncio import Redis

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1", tags=["v1"])


def get_redis(request: Request) -> Redis | None:
    return getattr(request.app.state, "redis", None)


def get_pg_pool(request: Request) -> asyncpg.Pool | None:
    return getattr(request.app.state, "pg_pool", None)


class PostgresQueryBody(BaseModel):
    query: str = Field(..., min_length=1, description="SQL to run against Postgres.")


@router.get("/cache/{key:path}")
async def get_cache_key(
    key: str,
    redis_client: Annotated[Redis | None, Depends(get_redis)],
) -> dict[str, str | None]:
    """Return the value stored in Redis for the given key, if present."""
    if redis_client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Redis is not available.",
        )
    value = await redis_client.get(key)
    if value is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cache key not found: {key!r}",
        )
    return {"key": key, "value": value}


_ROW_RETURNING_PREFIX = re.compile(
    r"^\s*(SELECT|WITH|SHOW|EXPLAIN|VALUES)\b",
    re.IGNORECASE | re.DOTALL,
)


@router.post("/postgres/query")
async def run_postgres_query(
    body: PostgresQueryBody,
    pool: Annotated[asyncpg.Pool | None, Depends(get_pg_pool)],
) -> dict[str, Any]:
    """Execute a SQL string against Postgres (read-heavy queries use fetch; others use execute)."""
    if pool is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Postgres is not available.",
        )
    sql = body.query.strip()
    try:
        async with pool.acquire() as conn:
            if _ROW_RETURNING_PREFIX.match(sql):
                rows = await conn.fetch(sql)
                return {
                    "rows": [dict(r) for r in rows],
                    "rowcount": len(rows),
                }
            exec_result = await conn.execute(sql)
            return {"executed": exec_result}
    except asyncpg.PostgresError as exc:
        logger.warning("Postgres query failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
