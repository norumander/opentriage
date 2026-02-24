"""Custom middleware — request logging, timing, rate limiting."""

from __future__ import annotations

import logging
import os
import time
from collections import defaultdict
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response

logger = logging.getLogger(__name__)


class TimingMiddleware(BaseHTTPMiddleware):
    """Log request duration for performance monitoring."""

    async def dispatch(self, request: Any, call_next: Any) -> Response:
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


class RateLimitMiddleware(BaseHTTPMiddleware):
    """In-memory sliding window rate limiter (per-IP).

    Configurable via environment variables:
    - RATE_LIMIT_RPM: requests per minute (default: 60)
    - RATE_LIMIT_BURST: max burst requests per second (default: 10)
    """

    def __init__(self, app: Any, **kwargs: Any) -> None:
        super().__init__(app, **kwargs)
        self.rpm_limit = int(os.getenv("RATE_LIMIT_RPM", "60"))
        self.burst_limit = int(os.getenv("RATE_LIMIT_BURST", "10"))
        # Per-IP request timestamps
        self._requests: dict[str, list[float]] = defaultdict(list)

    def _get_client_ip(self, request: Any) -> str:
        """Extract client IP from request."""
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return str(forwarded).split(",")[0].strip()
        client = request.client
        return client.host if client else "unknown"

    def _clean_old_entries(self, ip: str, now: float) -> None:
        """Remove entries older than 60 seconds."""
        cutoff = now - 60.0
        self._requests[ip] = [t for t in self._requests[ip] if t > cutoff]

    async def dispatch(self, request: Any, call_next: Any) -> Response:
        # Skip rate limiting for health checks
        if request.url.path == "/health":
            response: Response = await call_next(request)
            return response

        ip = self._get_client_ip(request)
        now = time.time()
        self._clean_old_entries(ip, now)

        timestamps = self._requests[ip]

        # Check per-minute limit
        if len(timestamps) >= self.rpm_limit:
            oldest = timestamps[0]
            retry_after = int(60 - (now - oldest)) + 1
            return JSONResponse(
                status_code=429,
                content={"error": "Rate limit exceeded", "detail": "Too many requests per minute"},
                headers={"Retry-After": str(max(retry_after, 1))},
            )

        # Check burst limit (requests in last 1 second)
        one_sec_ago = now - 1.0
        recent = sum(1 for t in timestamps if t > one_sec_ago)
        if recent >= self.burst_limit:
            return JSONResponse(
                status_code=429,
                content={"error": "Rate limit exceeded", "detail": "Burst limit exceeded"},
                headers={"Retry-After": "1"},
            )

        timestamps.append(now)
        response = await call_next(request)
        return response


def add_middleware(app: Any) -> None:
    """Register all custom middleware on the app."""
    app.add_middleware(TimingMiddleware)
    app.add_middleware(RateLimitMiddleware)
