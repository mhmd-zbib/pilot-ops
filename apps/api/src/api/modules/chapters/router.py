"""Chapter HTTP routes: nested under a course for create/list, flat for get/delete."""

import uuid

from fastapi import APIRouter, status

from api.core.db import DbDep
from api.core.dependencies import CurrentUserDep
from api.modules.chapters import service
from api.modules.chapters.dto import ChapterCreate, ChapterRead
from api.modules.chapters.entity import Chapter

router = APIRouter()


@router.post(
    "/courses/{course_id}/chapters",
    response_model=ChapterRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a chapter in a course",
)
async def create_chapter(
    course_id: uuid.UUID, data: ChapterCreate, db: DbDep, user_id: CurrentUserDep
) -> Chapter:
    return service.create_chapter(db, user_id, course_id, data)


@router.get(
    "/courses/{course_id}/chapters",
    response_model=list[ChapterRead],
    summary="List chapters in a course",
)
async def list_chapters(
    course_id: uuid.UUID, db: DbDep, user_id: CurrentUserDep
) -> list[Chapter]:
    return service.list_chapters(db, user_id, course_id)


@router.get("/chapters/{chapter_id}", response_model=ChapterRead, summary="Get a chapter")
async def get_chapter(chapter_id: uuid.UUID, db: DbDep, user_id: CurrentUserDep) -> Chapter:
    return service.get_chapter(db, user_id, chapter_id)


@router.delete(
    "/chapters/{chapter_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a chapter",
)
async def delete_chapter(
    chapter_id: uuid.UUID, db: DbDep, user_id: CurrentUserDep
) -> None:
    service.delete_chapter(db, user_id, chapter_id)
