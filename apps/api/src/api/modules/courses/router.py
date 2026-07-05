"""Course HTTP routes: nested under a workspace for create/list, flat for get/delete."""

import uuid

from fastapi import APIRouter, status

from api.core.db import DbDep
from api.core.dependencies import CurrentUserDep
from api.modules.courses import service
from api.modules.courses.dto import CourseCreate, CourseRead
from api.modules.courses.entity import Course

router = APIRouter()


@router.post(
    "/workspaces/{workspace_id}/courses",
    response_model=CourseRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a course in a workspace",
)
async def create_course(
    workspace_id: uuid.UUID, data: CourseCreate, db: DbDep, user_id: CurrentUserDep
) -> Course:
    return service.create_course(db, user_id, workspace_id, data)


@router.get(
    "/workspaces/{workspace_id}/courses",
    response_model=list[CourseRead],
    summary="List courses in a workspace",
)
async def list_courses(
    workspace_id: uuid.UUID, db: DbDep, user_id: CurrentUserDep
) -> list[Course]:
    return service.list_courses(db, user_id, workspace_id)


@router.get("/courses/{course_id}", response_model=CourseRead, summary="Get a course")
async def get_course(course_id: uuid.UUID, db: DbDep, user_id: CurrentUserDep) -> Course:
    return service.get_course(db, user_id, course_id)


@router.delete(
    "/courses/{course_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a course",
)
async def delete_course(
    course_id: uuid.UUID, db: DbDep, user_id: CurrentUserDep
) -> None:
    service.delete_course(db, user_id, course_id)
