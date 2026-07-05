"""Global error handler middleware.

Catches unhandled exceptions and returns structured JSON error responses
with error codes and request IDs for log correlation.
"""

from __future__ import annotations

import logging
import traceback

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("querysense.errors")


class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    """Catches unhandled exceptions and returns a structured JSON error."""

    async def dispatch(self, request: Request, call_next):
        try:
            response = await call_next(request)
            return response
        except Exception as exc:
            request_id = getattr(request.state, "request_id", "unknown")
            logger.error(
                "Unhandled exception [request_id=%s]: %s\n%s",
                request_id,
                str(exc),
                traceback.format_exc(),
            )
            return JSONResponse(
                status_code=500,
                content={
                    "error": "Internal Server Error",
                    "error_code": "INTERNAL_ERROR",
                    "detail": str(exc) if request.app.debug else None,
                    "request_id": request_id,
                },
            )
