"""Course business logic — CRUD scoped to the owning user."""

import uuid

from sqlalchemy.orm import Session

from api.core.exceptions import NotFoundError
from api.modules.courses import repository
from api.modules.courses.dto import CourseCreate
from api.modules.courses.entity import Course


def create_course(db: Session, owner_id: uuid.UUID, data: CourseCreate) -> Course:
    return repository.create(db, owner_id, data.name)


def list_courses(db: Session, owner_id: uuid.UUID) -> list[Course]:
    return repository.list_by_owner(db, owner_id)


def get_course(db: Session, owner_id: uuid.UUID, course_id: uuid.UUID) -> Course:
    course = repository.get_by_id(db, course_id)
    # Treat another owner's course as nonexistent — don't leak that it exists.
    if course is None or course.owner_id != owner_id:
        raise NotFoundError("Course not found", tag="courses.get")
    return course


def delete_course(db: Session, owner_id: uuid.UUID, course_id: uuid.UUID) -> None:
    course = get_course(db, owner_id, course_id)
    repository.delete(db, course)
