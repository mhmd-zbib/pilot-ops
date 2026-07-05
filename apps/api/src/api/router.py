"""Versioned API assembly.

Aggregates every feature module's router into a single ``api_router`` that
``api.app.create_app`` mounts under ``settings.api_v1_prefix``. Register a new
module here as it is built::

    from api.modules.<feature> import router as <feature>_router

    api_router.include_router(<feature>_router, prefix="/<feature>", tags=["<feature>"])

It is now served under ``/api/v1/<feature>``.

The workspace/course/chapter/topic hierarchy is an exception: each of those
routers defines its own fully absolute paths internally (e.g. courses' router
owns both ``/workspaces/{id}/courses`` and ``/courses/{id}``), so they must be
mounted with **no** ``prefix=`` — only ``tags=`` for OpenAPI grouping — or
paths would get double-prefixed.

The health module is intentionally absent: its probes are mounted at the app
root, not under the version prefix.
"""

from fastapi import APIRouter

from api.modules.chapters import router as chapters_router
from api.modules.courses import router as courses_router
from api.modules.topics import router as topics_router
from api.modules.workspaces import router as workspaces_router

api_router = APIRouter()

api_router.include_router(workspaces_router, tags=["workspaces"])
api_router.include_router(courses_router, tags=["courses"])
api_router.include_router(chapters_router, tags=["chapters"])
api_router.include_router(topics_router, tags=["topics"])
