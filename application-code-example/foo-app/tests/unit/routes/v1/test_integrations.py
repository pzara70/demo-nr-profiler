from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from fastapi import status
from httpx import ASGITransport, AsyncClient

from src.app import app
from src.config import Settings
from src.routes.v1 import integrations


@pytest.fixture
def async_client() -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


class TestPokemonRoute:
    @pytest.mark.asyncio
    @staticmethod
    async def test_get_pokemon_success(async_client: AsyncClient) -> None:
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = status.HTTP_200_OK
        mock_response.is_error = False
        mock_response.json.return_value = {"name": "pikachu", "id": 25}

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.get = AsyncMock(return_value=mock_response)

        app.dependency_overrides[integrations.get_http_client] = lambda: mock_http
        app.dependency_overrides[integrations.get_settings_dep] = lambda: Settings(
            pokeapi_base_url="https://pokeapi.co/api/v2",
            bar_app_base_url="http://bar",
        )
        try:
            response = await async_client.get("/v1/pokemon/pikachu")
        finally:
            app.dependency_overrides.clear()

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["name"] == "pikachu"
        mock_http.get.assert_awaited_once()
        call_url = mock_http.get.await_args[0][0]
        assert call_url.endswith("/pokemon/pikachu")

    @pytest.mark.asyncio
    @staticmethod
    async def test_get_pokemon_not_found(async_client: AsyncClient) -> None:
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = status.HTTP_404_NOT_FOUND

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.get = AsyncMock(return_value=mock_response)

        app.dependency_overrides[integrations.get_http_client] = lambda: mock_http
        app.dependency_overrides[integrations.get_settings_dep] = lambda: Settings(
            pokeapi_base_url="https://pokeapi.co/api/v2",
            bar_app_base_url="http://bar",
        )
        try:
            response = await async_client.get("/v1/pokemon/missingmon")
        finally:
            app.dependency_overrides.clear()

        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestBarCacheProxyRoute:
    @pytest.mark.asyncio
    @staticmethod
    async def test_proxy_forwards_bar_response(async_client: AsyncClient) -> None:
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = status.HTTP_200_OK
        mock_response.content = b'{"key":"x","value":"y"}'
        mock_response.headers = {"content-type": "application/json"}

        mock_http = AsyncMock(spec=httpx.AsyncClient)
        mock_http.get = AsyncMock(return_value=mock_response)

        app.dependency_overrides[integrations.get_http_client] = lambda: mock_http
        app.dependency_overrides[integrations.get_settings_dep] = lambda: Settings(
            pokeapi_base_url="https://pokeapi.co/api/v2",
            bar_app_base_url="http://bar-app:8000",
        )
        try:
            response = await async_client.get("/v1/bar/cache/my-key")
        finally:
            app.dependency_overrides.clear()

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"key": "x", "value": "y"}
        mock_http.get.assert_awaited_once_with("http://bar-app:8000/v1/cache/my-key")
