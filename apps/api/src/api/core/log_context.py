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
