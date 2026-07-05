"""Tests for request log-context extraction."""

from collections.abc import Callable

from api.core.log_context import build_log_context
from starlette.requests import Request


def test_build_log_context_includes_request_fields(
    make_request: Callable[..., Request],
) -> None:
    request = make_request(
        headers={"authorization": "Bearer secret-token", "user-agent": "pytest-agent"},
        path_params={"course_id": "42"},
        path="/api/v1/courses/42",
        query_string="expand=owner",
    )
    request.state.user_id = "user-123"

    context = build_log_context(request)

    assert context["method"] == "GET"
    assert context["path"] == "/api/v1/courses/42"
    assert context["path_params"] == {"course_id": "42"}
    assert context["query_params"] == {"expand": "owner"}
    assert context["client_ip"] == "127.0.0.1"
    assert context["user_agent"] == "pytest-agent"
    assert context["user_id"] == "user-123"
    assert context["token_fingerprint"] is not None
    assert "secret-token" not in str(context["token_fingerprint"])


def test_build_log_context_handles_missing_auth_and_user(
    make_request: Callable[..., Request],
) -> None:
    request = make_request()

    context = build_log_context(request)

    assert context["token_fingerprint"] is None
    assert context["user_id"] is None
    assert context["route"] is None
