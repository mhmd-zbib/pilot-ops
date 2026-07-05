"""Course business logic — CRUD scoped to the owning user."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.core.exceptions import NotFoundError
from api.modules.courses.entity import Course
from api.modules.courses.schemas import CourseCreate


def create_course(db: Session, owner_id: uuid.UUID, data: CourseCreate) -> Course:
    course = Course(owner_id=owner_id, name=data.name)
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


def list_courses(db: Session, owner_id: uuid.UUID) -> list[Course]:
    stmt = (
        select(Course)
        .where(Course.owner_id == owner_id)
        .order_by(Course.created_at.desc())
    )
    return list(db.scalars(stmt))


def get_course(db: Session, owner_id: uuid.UUID, course_id: uuid.UUID) -> Course:
    course = db.get(Course, course_id)
    # Treat another owner's course as nonexistent — don't leak that it exists.
    if course is None or course.owner_id != owner_id:
        raise NotFoundError("Course not found")
    return course


def delete_course(db: Session, owner_id: uuid.UUID, course_id: uuid.UUID) -> None:
    course = get_course(db, owner_id, course_id)
    db.delete(course)
    db.commit()