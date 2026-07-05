"""FastAPI dependencies shared across modules (settings, auth, db sessions, ...).

Module-specific dependencies live in that module's own ``dependencies.py``.
Expose shared ones as ``Annotated`` aliases so routes read cleanly, e.g.
``def handler(settings: SettingsDep) -> ...``.
"""

import uuid
from typing import Annotated

from fastapi import Depends, Request

from api.core.config import Settings, get_settings

SettingsDep = Annotated[Settings, Depends(get_settings)]

# ponytail: stub identity until auth lands — every request is the same dev user.
# Swap get_current_user_id for token/session auth later; keep the CurrentUserDep
# alias so call sites don't change.
DEV_USER_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")


def get_current_user_id(request: Request) -> uuid.UUID:
    request.state.user_id = DEV_USER_ID
    return DEV_USER_ID


CurrentUserDep = Annotated[uuid.UUID, Depends(get_current_user_id)]

__all__ = ["SettingsDep", "CurrentUserDep", "get_current_user_id"]
