"""Application-level exceptions and their HTTP handlers.

Modules raise these framework-agnostic errors (or their own subclasses); the
registered handlers turn them into consistent JSON responses so routers never
have to translate domain failures into HTTP status codes by hand.
"""

import logging

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from api.core.log_context import build_log_context
from api.core.middleware.request_id import REQUEST_ID_HEADER

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Base class for expected, handled application errors."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    detail: str = "Internal server error"

    def __init__(self, detail: str | None = None, *, tag: str) -> None:
        if detail is not None:
            self.detail = detail
        self.tag = tag
        super().__init__(self.detail)


class BadRequestError(AppError):
    status_code = status.HTTP_400_BAD_REQUEST
    detail = "Bad request"


class NotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    detail = "Resource not found"


class ConflictError(AppError):
    status_code = status.HTTP_409_CONFLICT
    detail = "Resource conflict"


class UnauthorizedError(AppError):
    status_code = status.HTTP_401_UNAUTHORIZED
    detail = "Not authenticated"


class ForbiddenError(AppError):
    status_code = status.HTTP_403_FORBIDDEN
    detail = "Not allowed"


def _error_body(request: Request, detail: object) -> dict[str, object]:
    return {
        "detail": detail,
        "request_id": getattr(request.state, "request_id", None),
    }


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
