"""Chapter response schema."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ChapterRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    course_id: uuid.UUID
    owner_id: uuid.UUID
    name: str
    created_at: datetime
