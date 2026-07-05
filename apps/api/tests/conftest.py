"""Shared test fixtures for the API."""

from collections.abc import AsyncIterator, Callable

import pytest
from api.app import app
from httpx import ASGITransport, AsyncClient
from starlette.requests import Request


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """An HTTP client wired directly to the ASGI app (no network)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def make_request() -> Callable[..., Request]:
    """Build a Starlette Request from a scope, without a live ASGI call."""

    def _make(
        headers: dict[str, str] | None = None,
        path_params: dict[str, str] | None = None,
        path: str = "/widgets/42",
        query_string: str = "",
    ) -> Request:
        scope = {
            "type": "http",
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "server": ("testserver", 80),
            "root_path": "",
            "path": path,
            "raw_path": path.encode(),
            "query_string": query_string.encode(),
            "headers": [
                (key.lower().encode(), value.encode())
                for key, value in (headers or {}).items()
            ],
            "client": ("127.0.0.1", 12345),
            "path_params": path_params or {},
        }
        return Request(scope)

    return _make
