"""Course persistence — raw SQLAlchemy access, no business rules."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.modules.courses.entity import Course


def create(db: Session, owner_id: uuid.UUID, name: str) -> Course:
    course = Course(owner_id=owner_id, name=name)
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


def list_by_owner(db: Session, owner_id: uuid.UUID) -> list[Course]:
    stmt = (
        select(Course)
        .where(Course.owner_id == owner_id)
        .order_by(Course.created_at.desc())
    )
    return list(db.scalars(stmt))


def get_by_id(db: Session, course_id: uuid.UUID) -> Course | None:
    return db.get(Course, course_id)


def delete(db: Session, course: Course) -> None:
    db.delete(course)
    db.commit()
