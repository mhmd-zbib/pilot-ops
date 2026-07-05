"""Topic response schema."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TopicRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    chapter_id: uuid.UUID
    owner_id: uuid.UUID
    name: str
    created_at: datetime
