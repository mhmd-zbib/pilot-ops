"""Cascade-delete tests — verify DB-level ON DELETE CASCADE across all 4 levels."""

import uuid

from api.modules.chapters import repository as chapter_repository
from api.modules.chapters import service as chapter_service
from api.modules.chapters.dto import ChapterCreate
from api.modules.chapters.entity import Chapter
from api.modules.courses import repository as course_repository
from api.modules.courses import service as course_service
from api.modules.courses.dto import CourseCreate
from api.modules.courses.entity import Course
from api.modules.topics import repository as topic_repository
from api.modules.topics import service as topic_service
from api.modules.topics.dto import TopicCreate
from api.modules.topics.entity import Topic
from api.modules.workspaces import service as workspace_service
from api.modules.workspaces.dto import WorkspaceCreate
from api.modules.workspaces.entity import Workspace
from sqlalchemy.orm import Session


def _build_full_chain(
    db: Session, owner: uuid.UUID
) -> tuple[Workspace, Course, Chapter, Topic]:
    workspace = workspace_service.create_workspace(db, owner, WorkspaceCreate(name="W"))
    course = course_service.create_course(db, owner, workspace.id, CourseCreate(name="C"))
    chapter = chapter_service.create_chapter(db, owner, course.id, ChapterCreate(name="Ch"))
    topic = topic_service.create_topic(db, owner, chapter.id, TopicCreate(name="T"))
    return workspace, course, chapter, topic


def test_delete_workspace_cascades_to_all_descendants(db: Session) -> None:
    owner = uuid.uuid4()
    workspace, course, chapter, topic = _build_full_chain(db, owner)
    workspace_id, course_id, chapter_id, topic_id = (
        workspace.id,
        course.id,
        chapter.id,
        topic.id,
    )

    workspace_service.delete_workspace(db, owner, workspace_id)
    # Commit expires the session's already-loaded objects; expunge so the
    # lookups below hit the database fresh instead of refreshing stale state.
    db.expunge_all()

    assert course_repository.get_by_id(db, course_id) is None
    assert chapter_repository.get_by_id(db, chapter_id) is None
    assert topic_repository.get_by_id(db, topic_id) is None


def test_delete_course_cascades_to_chapters_and_topics(db: Session) -> None:
    owner = uuid.uuid4()
    workspace, course, chapter, topic = _build_full_chain(db, owner)
    workspace_id, course_id, chapter_id, topic_id = (
        workspace.id,
        course.id,
        chapter.id,
        topic.id,
    )

    course_service.delete_course(db, owner, course_id)
    db.expunge_all()

    assert chapter_repository.get_by_id(db, chapter_id) is None
    assert topic_repository.get_by_id(db, topic_id) is None
    # ancestor untouched
    assert workspace_service.get_workspace(db, owner, workspace_id) is not None
