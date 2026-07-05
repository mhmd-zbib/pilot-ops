"""Course business logic — CRUD scoped to a workspace the caller owns."""

import uuid

from sqlalchemy.orm import Session

from api.core.exceptions import NotFoundError
from api.modules.courses import repository
from api.modules.courses.dto import CourseCreate
from api.modules.courses.entity import Course
from api.modules.workspaces import service as workspace_service


def create_course(
    db: Session, owner_id: uuid.UUID, workspace_id: uuid.UUID, data: CourseCreate
) -> Course:
    workspace = workspace_service.get_workspace(db, owner_id, workspace_id)
    return repository.create(db, workspace.id, workspace.owner_id, data.name)


def list_courses(db: Session, owner_id: uuid.UUID, workspace_id: uuid.UUID) -> list[Course]:
    workspace = workspace_service.get_workspace(db, owner_id, workspace_id)
    return repository.list_by_workspace(db, workspace.id)


def get_course(db: Session, owner_id: uuid.UUID, course_id: uuid.UUID) -> Course:
    course = repository.get_by_id(db, course_id)
    # Treat another owner's course as nonexistent — don't leak that it exists.
    if course is None or course.owner_id != owner_id:
        raise NotFoundError("Course not found", tag="courses.get")
    return course


def delete_course(db: Session, owner_id: uuid.UUID, course_id: uuid.UUID) -> None:
    course = get_course(db, owner_id, course_id)
    repository.delete(db, course)
