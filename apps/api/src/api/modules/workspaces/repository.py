"""Workspace persistence — raw SQLAlchemy access, no business rules."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.modules.workspaces.entity import Workspace


def create(db: Session, owner_id: uuid.UUID, name: str) -> Workspace:
    workspace = Workspace(owner_id=owner_id, name=name)
    db.add(workspace)
    db.commit()
    db.refresh(workspace)
    return workspace


def list_by_owner(db: Session, owner_id: uuid.UUID) -> list[Workspace]:
    stmt = (
        select(Workspace)
        .where(Workspace.owner_id == owner_id)
        .order_by(Workspace.created_at.desc())
    )
    return list(db.scalars(stmt))


def get_by_id(db: Session, workspace_id: uuid.UUID) -> Workspace | None:
    return db.get(Workspace, workspace_id)


def delete(db: Session, workspace: Workspace) -> None:
    db.delete(workspace)
    db.commit()
