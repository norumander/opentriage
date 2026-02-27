"""HTTP GET with retry for FHIR and external API calls.

Retries on 429, 5xx, and connection errors with exponential backoff.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
BASE_DELAY_S = 0.5  # 0.5s, 1s, 2s backoff


def _is_retryable_status(status_code: int) -> bool:
    """Check if an HTTP status code warrants a retry."""
    return status_code == 429 or status_code >= 500


async def http_get_with_retry(
    client: httpx.AsyncClient,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    max_retries: int = MAX_RETRIES,
    base_delay: float = BASE_DELAY_S,
) -> httpx.Response:
    """Make an HTTP GET with retry on transient errors.

    Args:
        client: An httpx.AsyncClient instance.
        url: The URL to request.
        params: Query parameters.
        headers: Request headers.
        max_retries: Maximum retry attempts.
        base_delay: Base delay in seconds (doubles each retry).

    Returns:
        The httpx.Response.

    Raises:
        httpx.HTTPStatusError: On non-retryable HTTP errors.
        httpx.ConnectError: If all retries are exhausted.
    """
    last_exc: Exception | None = None

    for attempt in range(max_retries + 1):
        try:
            response = await client.get(url, params=params, headers=headers)
            if _is_retryable_status(response.status_code) and attempt < max_retries:
                logger.warning(
                    "HTTP %d from %s (attempt %d/%d)",
                    response.status_code,
                    url,
                    attempt + 1,
                    max_retries + 1,
                )
                await asyncio.sleep(base_delay * (2**attempt))
                continue
            return response
        except (httpx.ConnectError, httpx.ConnectTimeout, httpx.ReadTimeout) as exc:
            last_exc = exc
            logger.warning(
                "HTTP connection error for %s (attempt %d/%d): %s",
                url,
                attempt + 1,
                max_retries + 1,
                exc,
            )
            if attempt < max_retries:
                await asyncio.sleep(base_delay * (2**attempt))

    raise last_exc  # type: ignore[misc]
