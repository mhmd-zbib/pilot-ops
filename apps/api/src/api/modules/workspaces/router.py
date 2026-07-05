"""Workspace HTTP routes."""

import uuid

from fastapi import APIRouter, status

from api.core.db import DbDep
from api.core.dependencies import CurrentUserDep
from api.modules.workspaces import service
from api.modules.workspaces.dto import WorkspaceCreate, WorkspaceRead
from api.modules.workspaces.entity import Workspace

router = APIRouter()


@router.post(
    "/workspaces",
    response_model=WorkspaceRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a workspace",
)
async def create_workspace(
    data: WorkspaceCreate, db: DbDep, user_id: CurrentUserDep
) -> Workspace:
    return service.create_workspace(db, user_id, data)


@router.get("/workspaces", response_model=list[WorkspaceRead], summary="List your workspaces")
async def list_workspaces(db: DbDep, user_id: CurrentUserDep) -> list[Workspace]:
    return service.list_workspaces(db, user_id)


@router.get("/workspaces/{workspace_id}", response_model=WorkspaceRead, summary="Get a workspace")
async def get_workspace(workspace_id: uuid.UUID, db: DbDep, user_id: CurrentUserDep) -> Workspace:
    return service.get_workspace(db, user_id, workspace_id)


@router.delete(
    "/workspaces/{workspace_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a workspace",
)
async def delete_workspace(
    workspace_id: uuid.UUID, db: DbDep, user_id: CurrentUserDep
) -> None:
    service.delete_workspace(db, user_id, workspace_id)
