"""Tests for AppError tagging and level-by-status-code error logging."""

import logging
from collections.abc import Callable

import pytest
from api.core.exceptions import AppError, NotFoundError, register_exception_handlers
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.requests import Request


@pytest.fixture
def app_with_handlers() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)
    return app


def test_apperror_requires_tag() -> None:
    with pytest.raises(TypeError):
        NotFoundError("Course not found")  # type: ignore[call-arg]


async def test_not_found_error_logs_warning_with_context(
    app_with_handlers: FastAPI,
    make_request: Callable[..., Request],
    caplog: pytest.LogCaptureFixture,
) -> None:
    handler = app_with_handlers.exception_handlers[AppError]
    request = make_request(
        headers={"authorization": "Bearer secret-token"},
        path_params={"course_id": "42"},
        path="/api/v1/courses/42",
    )
    exc = NotFoundError("Course not found", tag="courses.get")

    with caplog.at_level(logging.WARNING):
        response = await handler(request, exc)  # type: ignore[misc]

    assert response.status_code == 404
    record = caplog.records[0]
    assert record.levelname == "WARNING"
    assert getattr(record, "tag") == "courses.get"
    assert getattr(record, "error_type") == "NotFoundError"
    assert getattr(record, "path") == "/api/v1/courses/42"
    assert getattr(record, "path_params") == {"course_id": "42"}
    assert "secret-token" not in caplog.text


async def test_unhandled_exception_logs_error(
    app_with_handlers: FastAPI,
    make_request: Callable[..., Request],
    caplog: pytest.LogCaptureFixture,
) -> None:
    handler = app_with_handlers.exception_handlers[Exception]
    request = make_request()
    exc = RuntimeError("boom")

    with caplog.at_level(logging.ERROR):
        response = await handler(request, exc)  # type: ignore[misc]

    assert response.status_code == 500
    record = caplog.records[0]
    assert record.levelname == "ERROR"
    assert getattr(record, "tag") == "http.unhandled_exception"
    assert getattr(record, "error_type") == "RuntimeError"


async def test_validation_error_logs_warning(
    app_with_handlers: FastAPI,
    make_request: Callable[..., Request],
    caplog: pytest.LogCaptureFixture,
) -> None:
    handler = app_with_handlers.exception_handlers[RequestValidationError]
    request = make_request()
    exc = RequestValidationError(errors=[])

    with caplog.at_level(logging.WARNING):
        response = await handler(request, exc)  # type: ignore[misc]

    assert response.status_code == 422
    record = caplog.records[0]
    assert record.levelname == "WARNING"
    assert getattr(record, "tag") == "http.validation_error"
