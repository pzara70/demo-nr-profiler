import pytest
from fastapi import status
from httpx import ASGITransport, AsyncClient

from src.app import app


@pytest.mark.asyncio
async def test_healthcheck_alive() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/health/live")
    assert res.status_code == status.HTTP_200_OK
    assert res.json()["status"] == "ok"
