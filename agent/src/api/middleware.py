"""Custom middleware — request logging, timing, rate limiting stubs."""

from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING

from starlette.middleware.base import BaseHTTPMiddleware

if TYPE_CHECKING:
    from collections.abc import Callable

    from fastapi import FastAPI, Request, Response

logger = logging.getLogger(__name__)


class TimingMiddleware(BaseHTTPMiddleware):
    """Log request duration for performance monitoring."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:  # type: ignore[type-arg]
        start_time = time.perf_counter()
        response: Response = await call_next(request)
        duration_ms = (time.perf_counter() - start_time) * 1000

        logger.info(
            "%s %s completed in %.1fms (status %d)",
            request.method,
            request.url.path,
            duration_ms,
            response.status_code,
        )
        response.headers["X-Response-Time-Ms"] = f"{duration_ms:.1f}"
        return response


def add_middleware(app: FastAPI) -> None:
    """Register all custom middleware on the app."""
    app.add_middleware(TimingMiddleware)
    # TODO(perf): Add rate limiting middleware
    # TODO(perf): Add request ID middleware for trace correlation
