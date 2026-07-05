"""Topic service tests — CRUD and per-owner isolation."""

import uuid

import pytest
from api.core.exceptions import NotFoundError
from api.modules.chapters import service as chapter_service
from api.modules.chapters.dto import ChapterCreate
from api.modules.courses import service as course_service
from api.modules.courses.dto import CourseCreate
from api.modules.topics import service
from api.modules.topics.dto import TopicCreate
from api.modules.workspaces import service as workspace_service
from api.modules.workspaces.dto import WorkspaceCreate
from sqlalchemy.orm import Session


def _make_chapter(db: Session, owner: uuid.UUID) -> uuid.UUID:
    workspace = workspace_service.create_workspace(db, owner, WorkspaceCreate(name="W"))
    course = course_service.create_course(db, owner, workspace.id, CourseCreate(name="C"))
    chapter = chapter_service.create_chapter(db, owner, course.id, ChapterCreate(name="Ch"))
    return chapter.id


def test_create_then_get_roundtrips(db: Session) -> None:
    owner = uuid.uuid4()
    chapter_id = _make_chapter(db, owner)
    created = service.create_topic(db, owner, chapter_id, TopicCreate(name="Entropy"))

    fetched = service.get_topic(db, owner, created.id)
    assert fetched.id == created.id
    assert fetched.chapter_id == chapter_id
    assert fetched.name == "Entropy"
    assert service.list_topics(db, owner, chapter_id) == [fetched]


def test_isolation_hides_other_owners_topics(db: Session) -> None:
    owner_a, owner_b = uuid.uuid4(), uuid.uuid4()
    chapter_id = _make_chapter(db, owner_a)
    topic = service.create_topic(db, owner_a, chapter_id, TopicCreate(name="Entropy"))

    with pytest.raises(NotFoundError):
        service.list_topics(db, owner_b, chapter_id)
    with pytest.raises(NotFoundError):
        service.get_topic(db, owner_b, topic.id)
