"""Topic business logic — CRUD scoped to a chapter the caller owns."""

import uuid

from sqlalchemy.orm import Session

from api.core.exceptions import NotFoundError
from api.modules.chapters import service as chapter_service
from api.modules.topics import repository
from api.modules.topics.dto import TopicCreate
from api.modules.topics.entity import Topic


def create_topic(
    db: Session, owner_id: uuid.UUID, chapter_id: uuid.UUID, data: TopicCreate
) -> Topic:
    chapter = chapter_service.get_chapter(db, owner_id, chapter_id)
    return repository.create(db, chapter.id, chapter.owner_id, data.name)


def list_topics(db: Session, owner_id: uuid.UUID, chapter_id: uuid.UUID) -> list[Topic]:
    chapter = chapter_service.get_chapter(db, owner_id, chapter_id)
    return repository.list_by_chapter(db, chapter.id)


def get_topic(db: Session, owner_id: uuid.UUID, topic_id: uuid.UUID) -> Topic:
    topic = repository.get_by_id(db, topic_id)
    # Treat another owner's topic as nonexistent — don't leak that it exists.
    if topic is None or topic.owner_id != owner_id:
        raise NotFoundError("Topic not found", tag="topics.get")
    return topic


def delete_topic(db: Session, owner_id: uuid.UUID, topic_id: uuid.UUID) -> None:
    topic = get_topic(db, owner_id, topic_id)
    repository.delete(db, topic)
