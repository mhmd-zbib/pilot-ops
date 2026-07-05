"""Shared test fixtures for the API."""

import os
from collections.abc import AsyncIterator, Callable, Iterator

import pytest
from api.app import app
from api.core.db import Base
from api.modules import (
    chapters,  # noqa: F401  register models on Base.metadata
    courses,  # noqa: F401  register models on Base.metadata
    topics,  # noqa: F401  register models on Base.metadata
    workspaces,  # noqa: F401  register models on Base.metadata
)
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session
from starlette.requests import Request

# A real Postgres instance (not SQLite) so tests exercise the same FK/cascade
# enforcement as production. Defaults to a dedicated test database alongside
# the dev "lumen" one; override for CI or a different local setup.
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5432/lumen_test"
)


@pytest.fixture(scope="session")
def _engine() -> Iterator[Engine]:
    engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db(_engine: Engine) -> Iterator[Session]:
    """A session bound to a single connection/transaction, rolled back after
    the test. Repository code calls ``session.commit()`` directly, so the
    session joins the outer transaction via a savepoint (``create_savepoint``)
    — application commits release the savepoint rather than ending the
    transaction, and the final rollback undoes everything the test did.
    """
    connection = _engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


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
