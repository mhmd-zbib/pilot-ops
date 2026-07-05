"""Chapter business logic — CRUD scoped to a course the caller owns."""

import uuid

from sqlalchemy.orm import Session

from api.core.exceptions import NotFoundError
from api.modules.chapters import repository
from api.modules.chapters.dto import ChapterCreate
from api.modules.chapters.entity import Chapter
from api.modules.courses import service as course_service


def create_chapter(
    db: Session, owner_id: uuid.UUID, course_id: uuid.UUID, data: ChapterCreate
) -> Chapter:
    course = course_service.get_course(db, owner_id, course_id)
    return repository.create(db, course.id, course.owner_id, data.name)


def list_chapters(db: Session, owner_id: uuid.UUID, course_id: uuid.UUID) -> list[Chapter]:
    course = course_service.get_course(db, owner_id, course_id)
    return repository.list_by_course(db, course.id)


def get_chapter(db: Session, owner_id: uuid.UUID, chapter_id: uuid.UUID) -> Chapter:
    chapter = repository.get_by_id(db, chapter_id)
    # Treat another owner's chapter as nonexistent — don't leak that it exists.
    if chapter is None or chapter.owner_id != owner_id:
        raise NotFoundError("Chapter not found", tag="chapters.get")
    return chapter


def delete_chapter(db: Session, owner_id: uuid.UUID, chapter_id: uuid.UUID) -> None:
    chapter = get_chapter(db, owner_id, chapter_id)
    repository.delete(db, chapter)
