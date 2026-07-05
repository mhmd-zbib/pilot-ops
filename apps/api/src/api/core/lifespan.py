"""Application lifespan: startup and shutdown.

Initialize shared resources (DB pools, cache/vector-store clients, model
clients) on startup and release them on shutdown. Stash long-lived handles on
``app.state`` so dependencies can reach them.
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.core.config import settings
from api.core.db import Base, engine
from api.modules import (
    chapters,  # noqa: F401  register models on Base.metadata
    courses,  # noqa: F401  register models on Base.metadata
    topics,  # noqa: F401  register models on Base.metadata
    workspaces,  # noqa: F401  register models on Base.metadata
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info("Lumen API starting up")
    # ponytail: dev convenience — auto-create tables locally. Replace with Alembic
    # migrations before staging/prod (drop this block once migrations exist).
    if settings.environment == "local":
        Base.metadata.create_all(bind=engine)
    yield
    # TODO: release resources here
    logger.info("Lumen API shutting down")
