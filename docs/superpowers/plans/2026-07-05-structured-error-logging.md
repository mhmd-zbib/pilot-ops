# Structured Error Logging Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every error response from `apps/api` logs at the right level (5xx→ERROR, 4xx→WARNING) with full request/user/exception context and a free-form dotted `tag`, without ever putting the raw bearer token in logs.

**Architecture:** A single pure function (`build_log_context`) extracts a dict of context fields from the in-flight `Request`. `AppError` gains a required `tag`. The three exception handlers in `exceptions.py` funnel through one `_log_error` helper that picks the level from the status code and calls `logger.log(..., extra={...})`. `JSONFormatter` is changed to generically flatten any `extra` fields into the JSON log line, so this (and any future) structured logging call gets shipped correctly.

**Tech Stack:** Python 3.13, FastAPI/Starlette, stdlib `logging`, `pytest` + `pytest-asyncio` (already configured, `asyncio_mode = "auto"`).

## Global Constraints

- Run tests with `uv run pytest apps/api` from the repo root (per `apps/api/README.md`).
- No new dependencies — stdlib `logging`/`hashlib` only.
- Never log the raw `Authorization` header value — only a truncated sha256 fingerprint.
- `tag` is a required, free-form string (not an enum) on every `AppError`.
- The JSON body returned to API clients (`_error_body`) does not change — tag/user_id/token fingerprint are log-only.

---

### Task 1: Request log-context extraction

**Files:**
- Create: `apps/api/src/api/core/log_context.py`
- Modify: `apps/api/tests/conftest.py` (add a `make_request` fixture)
- Test: `apps/api/tests/test_log_context.py`

**Interfaces:**
- Produces: `build_log_context(request: Request) -> dict[str, object]` in `api.core.log_context`, returning keys `request_id`, `method`, `path`, `route`, `path_params`, `query_params`, `client_ip`, `user_agent`, `user_id`, `token_fingerprint`.
- Produces: `make_request` pytest fixture in `conftest.py` — a factory `(headers: dict[str, str] | None = None, path_params: dict[str, str] | None = None, path: str = "/widgets/42", query_string: str = "") -> Request`, usable by any test in the suite that needs a manually-constructed Starlette `Request` without a live ASGI call.

- [ ] **Step 1: Add the `make_request` fixture to conftest.py**

Read the current file first, then add this fixture (keep the existing `client` fixture untouched):

```python
"""Shared test fixtures for the API."""

from collections.abc import AsyncIterator, Callable

import pytest
from api.app import app
from httpx import ASGITransport, AsyncClient
from starlette.requests import Request


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """An HTTP client wired directly to the ASGI app (no network)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def make_request() -> Callable[..., Request]:
    """Build a Starlette Request from a scope, without a live ASGI call."""

    def _make(
        headers: dict[str, str] | None = None,
        path_params: dict[str, str] | None = None,
        path: str = "/widgets/42",
        query_string: str = "",
    ) -> Request:
        scope = {
            "type": "http",
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "server": ("testserver", 80),
            "root_path": "",
            "path": path,
            "raw_path": path.encode(),
            "query_string": query_string.encode(),
            "headers": [
                (key.lower().encode(), value.encode())
                for key, value in (headers or {}).items()
            ],
            "client": ("127.0.0.1", 12345),
            "path_params": path_params or {},
        }
        return Request(scope)

    return _make
```

- [ ] **Step 2: Write the failing tests**

Create `apps/api/tests/test_log_context.py`:

```python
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
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `uv run pytest apps/api/tests/test_log_context.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'api.core.log_context'`

- [ ] **Step 4: Implement `build_log_context`**

Create `apps/api/src/api/core/log_context.py`:

```python
"""Build a structured logging context from an in-flight request.

Every field here is safe to ship to a log aggregator: no raw secrets, no
request bodies. The Authorization header is reduced to a fingerprint so a
request can still be correlated to "the same token" without the live
bearer value ever landing in a log file.
"""

import hashlib

from starlette.requests import Request

from api.core.middleware.request_id import get_request_id


def build_log_context(request: Request) -> dict[str, object]:
    route = request.scope.get("route")

    return {
        "request_id": get_request_id(),
        "method": request.method,
        "path": request.url.path,
        "route": getattr(route, "path_format", None),
        "path_params": dict(request.path_params),
        "query_params": dict(request.query_params),
        "client_ip": request.client.host if request.client else None,
        "user_agent": request.headers.get("user-agent"),
        "user_id": getattr(request.state, "user_id", None),
        "token_fingerprint": _fingerprint(request.headers.get("authorization")),
    }


def _fingerprint(token: str | None) -> str | None:
    if not token:
        return None
    return hashlib.sha256(token.encode()).hexdigest()[:12]
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest apps/api/tests/test_log_context.py -v`
Expected: PASS (2 passed)

- [ ] **Step 6: Commit**

```bash
git add apps/api/src/api/core/log_context.py apps/api/tests/conftest.py apps/api/tests/test_log_context.py
git commit -m "feat(api): add build_log_context for structured error logging"
```

---

### Task 2: JSONFormatter passes through arbitrary extra fields

**Files:**
- Modify: `apps/api/src/api/core/logging.py`
- Test: `apps/api/tests/test_logging.py`

**Interfaces:**
- Consumes: nothing new.
- Produces: `JSONFormatter` (unchanged public name/behavior for existing fields) now also copies every non-standard `LogRecord` attribute (i.e. anything passed via `extra={...}`) straight into the emitted JSON object. This is what Task 3's `extra={"tag": ..., **build_log_context(request)}` calls rely on to actually show up in the log line.

- [ ] **Step 1: Write the failing tests**

Create `apps/api/tests/test_logging.py`:

```python
"""Tests for the JSON log formatter."""

import json
import logging

from api.core.logging import JSONFormatter
from api.core.middleware.request_id import _request_id_ctx


def _make_record(level: int = logging.WARNING, msg: str = "something failed") -> logging.LogRecord:
    return logging.LogRecord(
        name="test",
        level=level,
        pathname=__file__,
        lineno=1,
        msg=msg,
        args=(),
        exc_info=None,
    )


def test_json_formatter_includes_extra_fields() -> None:
    formatter = JSONFormatter()
    record = _make_record()
    record.tag = "courses.get"
    record.user_id = "abc-123"

    output = json.loads(formatter.format(record))

    assert output["level"] == "WARNING"
    assert output["message"] == "something failed"
    assert output["tag"] == "courses.get"
    assert output["user_id"] == "abc-123"


def test_json_formatter_falls_back_to_contextvar_request_id() -> None:
    token = _request_id_ctx.set("req-42")
    try:
        formatter = JSONFormatter()
        output = json.loads(formatter.format(_make_record(level=logging.INFO, msg="hello")))
    finally:
        _request_id_ctx.reset(token)

    assert output["request_id"] == "req-42"


def test_json_formatter_prefers_explicit_request_id_over_contextvar() -> None:
    token = _request_id_ctx.set("from-context")
    try:
        formatter = JSONFormatter()
        record = _make_record()
        record.request_id = "from-extra"
        output = json.loads(formatter.format(record))
    finally:
        _request_id_ctx.reset(token)

    assert output["request_id"] == "from-extra"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest apps/api/tests/test_logging.py -v`
Expected: FAIL — `test_json_formatter_includes_extra_fields` fails with a `KeyError: 'tag'` (current formatter doesn't emit unknown fields).

- [ ] **Step 3: Implement the generic extra-field passthrough**

Modify `apps/api/src/api/core/logging.py` — replace the `JSONFormatter` class body:

```python
_STANDARD_LOG_RECORD_ATTRS = frozenset(vars(logging.LogRecord("", 0, "", 0, "", (), None))) | {
    "message",
    "asctime",
}


class JSONFormatter(logging.Formatter):
    """Render each log record as a single JSON line."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "service": settings.project_name,
            "environment": settings.environment,
        }

        for key, value in record.__dict__.items():
            if key not in _STANDARD_LOG_RECORD_ATTRS:
                payload[key] = value

        if "request_id" not in payload:
            request_id = get_request_id()
            if request_id is not None:
                payload["request_id"] = request_id

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, default=str)
```

(`_STANDARD_LOG_RECORD_ATTRS` goes above the class, right after the existing module-level constants `_LOG_DIR`/`_LOG_FILE`/etc.)

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest apps/api/tests/test_logging.py -v`
Expected: PASS (3 passed)

- [ ] **Step 5: Run the full suite to check nothing broke**

Run: `uv run pytest apps/api -v`
Expected: PASS (all tests, including pre-existing `test_health.py`/`test_courses.py`)

- [ ] **Step 6: Commit**

```bash
git add apps/api/src/api/core/logging.py apps/api/tests/test_logging.py
git commit -m "feat(api): flatten arbitrary extra fields into JSON log lines"
```

---

### Task 3: Required `tag` on `AppError` + level-by-status-code logging

**Files:**
- Modify: `apps/api/src/api/core/exceptions.py`
- Modify: `apps/api/src/api/core/dependencies.py`
- Modify: `apps/api/src/api/modules/courses/service.py:25`
- Test: `apps/api/tests/test_exceptions.py`

**Interfaces:**
- Consumes: `build_log_context(request)` from Task 1 (`api.core.log_context`).
- Produces: `AppError(detail: str | None = None, *, tag: str)` — `tag` is now a required keyword-only argument on `AppError` and every subclass (`BadRequestError`, `NotFoundError`, `ConflictError`, `UnauthorizedError`, `ForbiddenError`). Every `AppError` instance exposes `.tag: str`.
- Produces: `get_current_user_id(request: Request) -> uuid.UUID` (was `get_current_user_id() -> uuid.UUID`) — same return value, now also sets `request.state.user_id`.

- [ ] **Step 1: Write the failing tests**

Create `apps/api/tests/test_exceptions.py`:

```python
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
        response = await handler(request, exc)

    assert response.status_code == 404
    record = caplog.records[0]
    assert record.levelname == "WARNING"
    assert record.tag == "courses.get"
    assert record.error_type == "NotFoundError"
    assert record.path == "/api/v1/courses/42"
    assert record.path_params == {"course_id": "42"}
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
        response = await handler(request, exc)

    assert response.status_code == 500
    record = caplog.records[0]
    assert record.levelname == "ERROR"
    assert record.tag == "http.unhandled_exception"
    assert record.error_type == "RuntimeError"


async def test_validation_error_logs_warning(
    app_with_handlers: FastAPI,
    make_request: Callable[..., Request],
    caplog: pytest.LogCaptureFixture,
) -> None:
    handler = app_with_handlers.exception_handlers[RequestValidationError]
    request = make_request()
    exc = RequestValidationError(errors=[])

    with caplog.at_level(logging.WARNING):
        response = await handler(request, exc)

    assert response.status_code == 422
    record = caplog.records[0]
    assert record.levelname == "WARNING"
    assert record.tag == "http.validation_error"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest apps/api/tests/test_exceptions.py -v`
Expected: FAIL — `test_apperror_requires_tag` fails because `tag` isn't required yet; the others fail with `AttributeError: 'LogRecord' object has no attribute 'tag'`.

- [ ] **Step 3: Add the required `tag` to `AppError`**

Modify `apps/api/src/api/core/exceptions.py` — change the `AppError.__init__`:

```python
class AppError(Exception):
    """Base class for expected, handled application errors."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    detail: str = "Internal server error"

    def __init__(self, detail: str | None = None, *, tag: str) -> None:
        if detail is not None:
            self.detail = detail
        self.tag = tag
        super().__init__(self.detail)
```

(The five subclasses below it — `BadRequestError`, `NotFoundError`, `ConflictError`, `UnauthorizedError`, `ForbiddenError` — are unchanged; they inherit the new signature.)

- [ ] **Step 4: Rewire the exception handlers through a shared `_log_error` helper**

Modify `apps/api/src/api/core/exceptions.py` — add the import and helper, and replace the three handlers:

```python
from api.core.log_context import build_log_context
from api.core.middleware.request_id import REQUEST_ID_HEADER
```

```python
def _log_error(
    request: Request,
    *,
    status_code: int,
    tag: str,
    exc: BaseException,
) -> None:
    level = (
        logging.ERROR
        if status_code >= status.HTTP_500_INTERNAL_SERVER_ERROR
        else logging.WARNING
    )
    logger.log(
        level,
        "%s: %s",
        tag,
        exc,
        exc_info=exc,
        extra={
            "tag": tag,
            "error_type": type(exc).__name__,
            "error_message": str(exc),
            **build_log_context(request),
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        _log_error(request, status_code=exc.status_code, tag=exc.tag, exc=exc)
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_body(request, exc.detail),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        _log_error(
            request,
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            tag="http.validation_error",
            exc=exc,
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=_error_body(request, jsonable_encoder(exc.errors())),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        _log_error(
            request,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            tag="http.unhandled_exception",
            exc=exc,
        )
        request_id = getattr(request.state, "request_id", None)
        headers = {REQUEST_ID_HEADER: request_id} if request_id else None
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_error_body(request, "Internal server error"),
            headers=headers,
        )
```

`_error_body` stays exactly as-is (response body is unchanged).

- [ ] **Step 5: Stash `user_id` on `request.state`**

Modify `apps/api/src/api/core/dependencies.py`:

```python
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
```

- [ ] **Step 6: Update the one existing `raise` call site to pass a tag**

Modify `apps/api/src/api/modules/courses/service.py:25`:

```python
    if course is None or course.owner_id != owner_id:
        raise NotFoundError("Course not found", tag="courses.get")
```

- [ ] **Step 7: Run tests to verify they pass**

Run: `uv run pytest apps/api/tests/test_exceptions.py -v`
Expected: PASS (4 passed)

- [ ] **Step 8: Run the full suite**

Run: `uv run pytest apps/api -v`
Expected: PASS — all tests, including `test_courses.py` (its `pytest.raises(NotFoundError)` still works; it doesn't construct the exception directly) and `test_health.py`.

- [ ] **Step 9: Type-check**

Run: `uv run mypy apps/api`
Expected: no new errors (the `Request` param on `get_current_user_id` and keyword-only `tag` are both fully typed).

- [ ] **Step 10: Commit**

```bash
git add apps/api/src/api/core/exceptions.py apps/api/src/api/core/dependencies.py \
        apps/api/src/api/modules/courses/service.py apps/api/tests/test_exceptions.py
git commit -m "feat(api): require a tag on AppError and log 5xx/4xx at error/warning with request context"
```

---

## Done Criteria

- [ ] `uv run pytest apps/api` passes in full.
- [ ] `uv run mypy apps/api` passes with no new errors.
- [ ] A 404 from `/api/v1/courses/{id}` logs a WARNING JSON line with `tag`, `user_id`, `path`, `method`, `error_type`, and no raw token.
- [ ] An uncaught exception logs an ERROR JSON line with `tag: "http.unhandled_exception"`.
- [ ] Spec requirements in `docs/superpowers/specs/2026-07-05-structured-error-logging-design.md` are all covered (tag required, level by status code, rich context, token never raw, response body unchanged).
