import pytest
from fastapi import status
from httpx import AsyncClient


class TestGetResource:
    @pytest.mark.asyncio
    @staticmethod
    async def test_get_resource_success(async_client: AsyncClient) -> None:
        response = await async_client.get("/v1/example_resource")
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"message": "Hello, World!"}
