"""Chapter persistence — raw SQLAlchemy access, no business rules."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.modules.chapters.entity import Chapter


def create(db: Session, course_id: uuid.UUID, owner_id: uuid.UUID, name: str) -> Chapter:
    chapter = Chapter(course_id=course_id, owner_id=owner_id, name=name)
    db.add(chapter)
    db.commit()
    db.refresh(chapter)
    return chapter


def list_by_course(db: Session, course_id: uuid.UUID) -> list[Chapter]:
    stmt = (
        select(Chapter)
        .where(Chapter.course_id == course_id)
        .order_by(Chapter.created_at.asc())
    )
    return list(db.scalars(stmt))


def get_by_id(db: Session, chapter_id: uuid.UUID) -> Chapter | None:
    return db.get(Chapter, chapter_id)


def delete(db: Session, chapter: Chapter) -> None:
    db.delete(chapter)
    db.commit()
