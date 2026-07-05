"""Course service tests — CRUD and per-owner isolation, on in-memory SQLite."""

import uuid

import pytest
from api.core.db import Base
from api.core.exceptions import NotFoundError
from api.modules.courses import entity  # noqa: F401  register model on Base.metadata
from api.modules.courses import service
from api.modules.courses.schemas import CourseCreate
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def test_create_then_get_roundtrips(db):
    owner = uuid.uuid4()
    created = service.create_course(db, owner, CourseCreate(name="Organic Chemistry"))

    fetched = service.get_course(db, owner, created.id)
    assert fetched.id == created.id
    assert fetched.name == "Organic Chemistry"
    assert service.list_courses(db, owner) == [fetched]


def test_isolation_hides_other_owners_courses(db):
    owner_a, owner_b = uuid.uuid4(), uuid.uuid4()
    course = service.create_course(db, owner_a, CourseCreate(name="A's course"))

    # owner_b must neither list nor reach owner_a's course
    assert service.list_courses(db, owner_b) == []
    with pytest.raises(NotFoundError):
        service.get_course(db, owner_b, course.id)