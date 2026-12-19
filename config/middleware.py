import logging
import time

from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger("interntrack.request")


class RequestLogMiddleware(MiddlewareMixin):
    """Log method, path, status, and elapsed time. Django parses the request body."""

    def process_request(self, request):
        request._interntrack_started = time.perf_counter()

    def process_response(self, request, response):
        started = getattr(request, "_interntrack_started", None)
        if started is None:
            return response
        elapsed_ms = (time.perf_counter() - started) * 1000
        response["X-Request-Duration-Ms"] = f"{elapsed_ms:.2f}"
        path = request.path
        if path.startswith("/static/") or path.startswith("/media/"):
            return response
        user = getattr(request, "user", None)
        username = user.username if getattr(user, "is_authenticated", False) else "anonymous"
        logger.info(
            "%s %s %s %.2fms user=%s",
            request.method,
            path,
            getattr(response, "status_code", "-"),
            elapsed_ms,
            username,
        )
        return response

    def process_exception(self, request, exception):
        if isinstance(exception, (Http404, PermissionDenied)):
            return None
        logger.exception("Unhandled error %s %s", request.method, request.path)
        return None
