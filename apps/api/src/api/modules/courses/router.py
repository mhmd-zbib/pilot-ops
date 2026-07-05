"""Course HTTP routes."""

import uuid

from fastapi import APIRouter, status

from api.core.db import DbDep
from api.core.dependencies import CurrentUserDep
from api.modules.courses import service
from api.modules.courses.dto import CourseCreate, CourseRead
from api.modules.courses.entity import Course

router = APIRouter()


@router.post(
    "",
    response_model=CourseRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a course",
)
async def create_course(data: CourseCreate, db: DbDep, user_id: CurrentUserDep) -> Course:
    return service.create_course(db, user_id, data)


@router.get("", response_model=list[CourseRead], summary="List your courses")
async def list_courses(db: DbDep, user_id: CurrentUserDep) -> list[Course]:
    return service.list_courses(db, user_id)


@router.get("/{course_id}", response_model=CourseRead, summary="Get a course")
async def get_course(course_id: uuid.UUID, db: DbDep, user_id: CurrentUserDep) -> Course:
    return service.get_course(db, user_id, course_id)


@router.delete(
    "/{course_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a course",
)
async def delete_course(
    course_id: uuid.UUID, db: DbDep, user_id: CurrentUserDep
) -> None:
    service.delete_course(db, user_id, course_id)