import pytest
from httpx import ASGITransport, AsyncClient

from src.app import app


@pytest.fixture
def async_client() -> AsyncClient:
    """
    Async HTTP client fixture for testing FastAPI endpoints.

    The client is automatically managed - use it directly in tests without
    wrapping in `async with`. The fixture handles cleanup automatically.
    """
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
