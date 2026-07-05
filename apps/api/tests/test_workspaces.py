"""Workspace service tests — CRUD and per-owner isolation."""

import uuid

import pytest
from api.core.exceptions import NotFoundError
from api.modules.workspaces import service
from api.modules.workspaces.dto import WorkspaceCreate
from sqlalchemy.orm import Session


def test_create_then_get_roundtrips(db: Session) -> None:
    owner = uuid.uuid4()
    created = service.create_workspace(db, owner, WorkspaceCreate(name="Fall 2026"))

    fetched = service.get_workspace(db, owner, created.id)
    assert fetched.id == created.id
    assert fetched.name == "Fall 2026"
    assert service.list_workspaces(db, owner) == [fetched]


def test_isolation_hides_other_owners_workspaces(db: Session) -> None:
    owner_a, owner_b = uuid.uuid4(), uuid.uuid4()
    workspace = service.create_workspace(db, owner_a, WorkspaceCreate(name="A's workspace"))

    assert service.list_workspaces(db, owner_b) == []
    with pytest.raises(NotFoundError):
        service.get_workspace(db, owner_b, workspace.id)
