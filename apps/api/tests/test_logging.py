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
