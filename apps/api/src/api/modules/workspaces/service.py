"""Workspace business logic — CRUD scoped to the owning user."""

import uuid

from sqlalchemy.orm import Session

from api.core.exceptions import NotFoundError
from api.modules.workspaces import repository
from api.modules.workspaces.dto import WorkspaceCreate
from api.modules.workspaces.entity import Workspace


def create_workspace(db: Session, owner_id: uuid.UUID, data: WorkspaceCreate) -> Workspace:
    return repository.create(db, owner_id, data.name)


def list_workspaces(db: Session, owner_id: uuid.UUID) -> list[Workspace]:
    return repository.list_by_owner(db, owner_id)


def get_workspace(db: Session, owner_id: uuid.UUID, workspace_id: uuid.UUID) -> Workspace:
    workspace = repository.get_by_id(db, workspace_id)
    # Treat another owner's workspace as nonexistent — don't leak that it exists.
    if workspace is None or workspace.owner_id != owner_id:
        raise NotFoundError("Workspace not found", tag="workspaces.get")
    return workspace


def delete_workspace(db: Session, owner_id: uuid.UUID, workspace_id: uuid.UUID) -> None:
    workspace = get_workspace(db, owner_id, workspace_id)
    repository.delete(db, workspace)
