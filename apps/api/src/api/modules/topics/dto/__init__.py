"""Topic request/response DTOs (the API contract)."""

from api.modules.topics.dto.topic_create import TopicCreate
from api.modules.topics.dto.topic_read import TopicRead

__all__ = ["TopicCreate", "TopicRead"]
