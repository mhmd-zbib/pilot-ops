"""Chapter service tests — CRUD and per-owner isolation."""

import uuid

import pytest
from api.core.exceptions import NotFoundError
from api.modules.chapters import service
from api.modules.chapters.dto import ChapterCreate
from api.modules.courses import service as course_service
from api.modules.courses.dto import CourseCreate
from api.modules.workspaces import service as workspace_service
from api.modules.workspaces.dto import WorkspaceCreate
from sqlalchemy.orm import Session


def _make_course(db: Session, owner: uuid.UUID) -> uuid.UUID:
    workspace = workspace_service.create_workspace(db, owner, WorkspaceCreate(name="W"))
    course = course_service.create_course(db, owner, workspace.id, CourseCreate(name="C"))
    return course.id


def test_create_then_get_roundtrips(db: Session) -> None:
    owner = uuid.uuid4()
    course_id = _make_course(db, owner)
    created = service.create_chapter(db, owner, course_id, ChapterCreate(name="Chapter 1"))

    fetched = service.get_chapter(db, owner, created.id)
    assert fetched.id == created.id
    assert fetched.course_id == course_id
    assert fetched.name == "Chapter 1"
    assert service.list_chapters(db, owner, course_id) == [fetched]


def test_isolation_hides_other_owners_chapters(db: Session) -> None:
    owner_a, owner_b = uuid.uuid4(), uuid.uuid4()
    course_id = _make_course(db, owner_a)
    chapter = service.create_chapter(db, owner_a, course_id, ChapterCreate(name="Chapter 1"))

    # owner_b owns nothing in the chain — confirms there's no way to reach a
    # leaf without owning every ancestor.
    with pytest.raises(NotFoundError):
        service.list_chapters(db, owner_b, course_id)
    with pytest.raises(NotFoundError):
        service.get_chapter(db, owner_b, chapter.id)
