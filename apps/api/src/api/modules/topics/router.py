"""Topic HTTP routes: nested under a chapter for create/list, flat for get/delete."""

import uuid

from fastapi import APIRouter, status

from api.core.db import DbDep
from api.core.dependencies import CurrentUserDep
from api.modules.topics import service
from api.modules.topics.dto import TopicCreate, TopicRead
from api.modules.topics.entity import Topic

router = APIRouter()


@router.post(
    "/chapters/{chapter_id}/topics",
    response_model=TopicRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a topic in a chapter",
)
async def create_topic(
    chapter_id: uuid.UUID, data: TopicCreate, db: DbDep, user_id: CurrentUserDep
) -> Topic:
    return service.create_topic(db, user_id, chapter_id, data)


@router.get(
    "/chapters/{chapter_id}/topics",
    response_model=list[TopicRead],
    summary="List topics in a chapter",
)
async def list_topics(
    chapter_id: uuid.UUID, db: DbDep, user_id: CurrentUserDep
) -> list[Topic]:
    return service.list_topics(db, user_id, chapter_id)


@router.get("/topics/{topic_id}", response_model=TopicRead, summary="Get a topic")
async def get_topic(topic_id: uuid.UUID, db: DbDep, user_id: CurrentUserDep) -> Topic:
    return service.get_topic(db, user_id, topic_id)


@router.delete(
    "/topics/{topic_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a topic",
)
async def delete_topic(topic_id: uuid.UUID, db: DbDep, user_id: CurrentUserDep) -> None:
    service.delete_topic(db, user_id, topic_id)
