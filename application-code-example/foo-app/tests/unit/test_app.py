import pytest
from fastapi import FastAPI

from src.app import app, health


def test_app_is_fastapi():
    assert isinstance(app, FastAPI)


@pytest.mark.asyncio
async def test_health_handler_returns_ok():
    result = await health()
    assert result == {"status": "ok"}
