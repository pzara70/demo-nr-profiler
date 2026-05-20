from contextlib import asynccontextmanager
from unittest.mock import AsyncMock

import asyncpg
import pytest
from fastapi import status
from httpx import ASGITransport, AsyncClient

from src.app import app
from src.routes.v1 import datastores


class _FakePool:
    def __init__(self, conn: AsyncMock) -> None:
        self._conn = conn

    def acquire(self):
        @asynccontextmanager
        async def _cm():
            yield self._conn

        return _cm()


@pytest.fixture
def async_client() -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


class TestCacheRoute:
    @pytest.mark.asyncio
    @staticmethod
    async def test_get_cache_miss_returns_404(async_client: AsyncClient) -> None:
        mock_redis = AsyncMock()
        mock_redis.get = AsyncMock(return_value=None)
        app.dependency_overrides[datastores.get_redis] = lambda: mock_redis
        try:
            response = await async_client.get("/v1/cache/missing")
        finally:
            app.dependency_overrides.clear()
        assert response.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    @staticmethod
    async def test_get_cache_hit(async_client: AsyncClient) -> None:
        mock_redis = AsyncMock()
        mock_redis.get = AsyncMock(return_value="stored")
        app.dependency_overrides[datastores.get_redis] = lambda: mock_redis
        try:
            response = await async_client.get("/v1/cache/my-key")
        finally:
            app.dependency_overrides.clear()
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"key": "my-key", "value": "stored"}


class TestPostgresRoute:
    @pytest.mark.asyncio
    @staticmethod
    async def test_postgres_unavailable_returns_503(async_client: AsyncClient) -> None:
        app.dependency_overrides[datastores.get_pg_pool] = lambda: None
        try:
            response = await async_client.post("/v1/postgres/query", json={"query": "SELECT 1"})
        finally:
            app.dependency_overrides.clear()
        assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE

    @pytest.mark.asyncio
    @staticmethod
    async def test_postgres_select_returns_rows(async_client: AsyncClient) -> None:
        conn = AsyncMock()
        conn.fetch = AsyncMock(return_value=[{"n": 42}])
        app.dependency_overrides[datastores.get_pg_pool] = lambda: _FakePool(conn)
        try:
            response = await async_client.post(
                "/v1/postgres/query",
                json={"query": "SELECT n FROM t"},
            )
        finally:
            app.dependency_overrides.clear()
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"rows": [{"n": 42}], "rowcount": 1}

    @pytest.mark.asyncio
    @staticmethod
    async def test_postgres_bad_query_returns_400(async_client: AsyncClient) -> None:
        conn = AsyncMock()
        conn.fetch = AsyncMock(side_effect=asyncpg.PostgresError("syntax error"))
        app.dependency_overrides[datastores.get_pg_pool] = lambda: _FakePool(conn)
        try:
            response = await async_client.post(
                "/v1/postgres/query",
                json={"query": "SELECT !!!"},
            )
        finally:
            app.dependency_overrides.clear()
        assert response.status_code == status.HTTP_400_BAD_REQUEST
