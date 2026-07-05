"""Course persistence — raw SQLAlchemy access, no business rules."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.modules.courses.entity import Course


def create(db: Session, workspace_id: uuid.UUID, owner_id: uuid.UUID, name: str) -> Course:
    course = Course(workspace_id=workspace_id, owner_id=owner_id, name=name)
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


def list_by_workspace(db: Session, workspace_id: uuid.UUID) -> list[Course]:
    stmt = (
        select(Course)
        .where(Course.workspace_id == workspace_id)
        .order_by(Course.created_at.asc())
    )
    return list(db.scalars(stmt))


def get_by_id(db: Session, course_id: uuid.UUID) -> Course | None:
    return db.get(Course, course_id)


def delete(db: Session, course: Course) -> None:
    db.delete(course) 
    db.commit()
