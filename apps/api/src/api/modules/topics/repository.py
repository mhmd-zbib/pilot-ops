"""Topic persistence — raw SQLAlchemy access, no business rules."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.modules.topics.entity import Topic


def create(db: Session, chapter_id: uuid.UUID, owner_id: uuid.UUID, name: str) -> Topic:
    topic = Topic(chapter_id=chapter_id, owner_id=owner_id, name=name)
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return topic


def list_by_chapter(db: Session, chapter_id: uuid.UUID) -> list[Topic]:
    stmt = (
        select(Topic)
        .where(Topic.chapter_id == chapter_id)
        .order_by(Topic.created_at.asc())
    )
    return list(db.scalars(stmt))


def get_by_id(db: Session, topic_id: uuid.UUID) -> Topic | None:
    return db.get(Topic, topic_id)


def delete(db: Session, topic: Topic) -> None:
    db.delete(topic)
    db.commit()
