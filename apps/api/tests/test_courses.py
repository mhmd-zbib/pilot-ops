"""Course service tests — CRUD and per-owner isolation."""

import uuid

import pytest
from api.core.exceptions import NotFoundError
from api.modules.courses import service
from api.modules.courses.dto import CourseCreate
from api.modules.workspaces import service as workspace_service
from api.modules.workspaces.dto import WorkspaceCreate
from sqlalchemy.orm import Session


def test_create_then_get_roundtrips(db: Session) -> None:
    owner = uuid.uuid4()
    workspace = workspace_service.create_workspace(db, owner, WorkspaceCreate(name="Fall 2026"))
    created = service.create_course(db, owner, workspace.id, CourseCreate(name="Organic Chemistry"))

    fetched = service.get_course(db, owner, created.id)
    assert fetched.id == created.id
    assert fetched.workspace_id == workspace.id
    assert fetched.name == "Organic Chemistry"
    assert service.list_courses(db, owner, workspace.id) == [fetched]


def test_isolation_hides_other_owners_courses(db: Session) -> None:
    owner_a, owner_b = uuid.uuid4(), uuid.uuid4()
    workspace = workspace_service.create_workspace(
        db, owner_a, WorkspaceCreate(name="A's workspace")
    )
    course = service.create_course(db, owner_a, workspace.id, CourseCreate(name="A's course"))

    # owner_b doesn't own the workspace either, so listing/reaching into it 404s
    with pytest.raises(NotFoundError):
        service.list_courses(db, owner_b, workspace.id)
    with pytest.raises(NotFoundError):
        service.get_course(db, owner_b, course.id)
