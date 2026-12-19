import logging

from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger("interntrack.api")


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        logger.exception("Unhandled API exception")
        return Response({"detail": "Server error."}, status=500)
    return response
