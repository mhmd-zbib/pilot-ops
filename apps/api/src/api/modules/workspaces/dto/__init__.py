"""Workspace request/response DTOs (the API contract)."""

from api.modules.workspaces.dto.workspace_create import WorkspaceCreate
from api.modules.workspaces.dto.workspace_read import WorkspaceRead

__all__ = ["WorkspaceCreate", "WorkspaceRead"]
