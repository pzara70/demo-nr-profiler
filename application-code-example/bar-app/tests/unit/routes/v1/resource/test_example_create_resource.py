import pytest
from fastapi import status
from httpx import AsyncClient


class TestCreateResource:
    @pytest.mark.asyncio
    @staticmethod
    async def test_create_resource_success(async_client: AsyncClient) -> None:
        response = await async_client.post("/v1/example_resource", json={"resource_id": "123", "foo": 42})
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"message": "Would have created 123 with foo=42."}

    @pytest.mark.asyncio
    @staticmethod
    async def test_create_resource_missing_all_fields(async_client: AsyncClient) -> None:
        response = await async_client.post("/v1/example_resource", json={})
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    @pytest.mark.asyncio
    @staticmethod
    async def test_create_resource_empty_name(async_client: AsyncClient) -> None:
        response = await async_client.post("/v1/example_resource", json={"resource_id": "", "foo": 42})
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"message": "Would have created  with foo=42."}
