# Structured error/log tagging — design

## Problem

`apps/api`'s error handling logs almost nothing useful today: 5xx errors log
via `logger.exception` but 4xx errors are silent, there's no request/user
context on any log line, and there's no way to group log lines by the
operation that produced them.

## Requirements

1. 5xx responses log at `ERROR`, 4xx responses log at `WARNING`.
2. Every error log line carries rich context: user id, route/method called,
   a fingerprint of the bearer token (never the raw token), query/path
   params, client ip, user agent, the exception's type/message, and a stack
   trace.
3. Every error carries a dotted-string **tag** (e.g. `courses.get`,
   `user.auth.login`) identifying the operation. Free-form string, not an
   enum — new tags never require a code change elsewhere.

## Design

### 1. `AppError` gets a required `tag`

`apps/api/src/api/core/exceptions.py`: `AppError.__init__` takes a
required keyword-only `tag: str`. All subclasses (`BadRequestError`,
`NotFoundError`, `ConflictError`, `UnauthorizedError`, `ForbiddenError`)
inherit it unchanged. The one existing call site
(`apps/api/src/api/modules/courses/service.py:25`) becomes:

```python
raise NotFoundError("Course not found", tag="courses.get")
```

The two framework-originated handlers (request validation, unexpected
exceptions) aren't raised by our own code, so they get fixed tags:
`"http.validation_error"` and `"http.unhandled_exception"`.

### 2. Request context capture

New `apps/api/src/api/core/log_context.py`:

```python
def build_log_context(request: Request) -> dict[str, object]: ...
```

Returns:
- `request_id` (existing contextvar, via `get_request_id()`)
- `method`, `path` (`request.url.path`), `route` (path template from
  `request.scope["route"].path_format` when available)
- `path_params`, `query_params`
- `client_ip` (`request.client.host` if present)
- `user_agent` (`request.headers.get("user-agent")`)
- `user_id` (`getattr(request.state, "user_id", None)`)
- `token_fingerprint`: sha256 of the raw `Authorization` header value,
  truncated to 12 hex chars, or `None` if the header is absent. The raw
  token is never logged.

No raw headers dict is captured — only the specific fields above. This
avoids re-leaking `Cookie`/`Authorization` while still keeping the useful
signal (user agent, method, path, etc.).

`apps/api/src/api/core/dependencies.py`: `get_current_user_id` starts
accepting `Request` and stashes `request.state.user_id = DEV_USER_ID`
before returning it, so `user_id` is readable from the exception handlers
even though they only receive `Request`, not resolved dependencies.

### 3. Level assignment + logging call

`apps/api/src/api/core/exceptions.py`, all three handlers:

```python
level = logging.ERROR if status_code >= 500 else logging.WARNING
logger.log(
    level,
    "%s: %s",
    tag,
    message,
    exc_info=exc,
    extra={
        "tag": tag,
        "error_type": type(exc).__name__,
        "error_message": str(exc),
        **build_log_context(request),
    },
)
```

Stack trace (`exc_info`) is included even for warnings — cheap, and useful
when a 4xx turns out to matter.

### 4. `JSONFormatter` merges arbitrary `extra` fields

`apps/api/src/api/core/logging.py`: today `JSONFormatter.format` only
special-cases `request_id`. Change it to merge any non-standard attribute
on the `LogRecord` into the JSON payload generically (diff against the
standard `logging.LogRecord` attribute set). This means `tag` and every
field from `build_log_context` show up automatically — and any future
`logger.info(..., extra={"tag": "...", ...})` anywhere in the app gets the
same treatment for free, not just the three error handlers.

### 5. Response body unchanged

Tag, user id, and token fingerprint stay server-side in logs only. The
JSON body returned to API clients (`_error_body`) is untouched.

## Out of scope

- No real auth/token verification — `DEV_USER_ID` stub stays as-is, only
  gets stashed on `request.state`.
- No enum/registry of valid tags — enforcement is "the constructor
  requires the argument," not a fixed vocabulary.
- No change to log shipping/rotation (Loki/Promtail, file rotation) —
  already in place.

## Testing

`test_courses.py` only does `pytest.raises(NotFoundError)`, doesn't
construct it directly — no test changes needed beyond the one call site
already covered above. Add a small unit test for `build_log_context` and
for the JSON formatter's extra-field passthrough.
