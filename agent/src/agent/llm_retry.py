"""LLM invocation with exponential backoff retry.

Wraps LangChain model.ainvoke() calls with retry logic for transient
API errors (rate limits, server errors, timeouts). Non-retryable errors
(auth, bad request) are re-raised immediately.
"""

from __future__ import annotations

import asyncio
import logging
import os
from typing import Any

logger = logging.getLogger(__name__)

# Retry configuration
MAX_RETRIES = 3
BASE_DELAY_S = 1.0  # 1s, 2s, 4s backoff
LLM_CALL_TIMEOUT_S = float(os.getenv("LLM_CALL_TIMEOUT_S", "60"))

# Exception class names that are retryable (checked by name to avoid
# hard dependency on anthropic SDK internals)
_RETRYABLE_ERRORS = frozenset(
    {
        "RateLimitError",
        "InternalServerError",
        "APIConnectionError",
        "APITimeoutError",
        "APIStatusError",  # 5xx variants
    }
)

_NON_RETRYABLE_ERRORS = frozenset(
    {
        "AuthenticationError",
        "BadRequestError",
        "PermissionDeniedError",
        "NotFoundError",
    }
)


def _is_retryable(exc: Exception) -> bool:
    """Check if an exception is retryable based on class name."""
    exc_name = type(exc).__name__
    if exc_name in _NON_RETRYABLE_ERRORS:
        return False
    if exc_name in _RETRYABLE_ERRORS:
        return True
    # Retry on status code for generic HTTP errors
    status = getattr(exc, "status_code", None)
    return isinstance(status, int) and (status == 429 or status >= 500)


async def invoke_with_retry(
    model: Any,
    messages: list[Any],
    *,
    node: str = "unknown",
    max_retries: int = MAX_RETRIES,
    base_delay: float = BASE_DELAY_S,
    timeout_s: float | None = None,
) -> Any:
    """Invoke an LLM model with retry on transient errors.

    Args:
        model: A LangChain chat model with .ainvoke() method.
        messages: Message list to send.
        node: Name of the calling node (for logging).
        max_retries: Maximum retry attempts.
        base_delay: Base delay in seconds (doubles each retry).
        timeout_s: Per-call timeout. Defaults to LLM_CALL_TIMEOUT_S.

    Returns:
        The LLM response object.

    Raises:
        The last exception if all retries are exhausted, or immediately
        for non-retryable errors.
    """
    if timeout_s is None:
        timeout_s = LLM_CALL_TIMEOUT_S

    last_exc: Exception | None = None

    for attempt in range(max_retries + 1):
        try:
            return await asyncio.wait_for(
                model.ainvoke(messages),
                timeout=timeout_s,
            )
        except TimeoutError:
            last_exc = TimeoutError(f"LLM call in {node} timed out after {timeout_s}s")
            logger.warning(
                "LLM timeout in %s (attempt %d/%d)",
                node,
                attempt + 1,
                max_retries + 1,
            )
        except Exception as exc:
            last_exc = exc
            if not _is_retryable(exc):
                logger.error("Non-retryable LLM error in %s: %s", node, exc)
                raise

            logger.warning(
                "Retryable LLM error in %s (attempt %d/%d): %s",
                node,
                attempt + 1,
                max_retries + 1,
                exc,
            )

        if attempt < max_retries:
            delay = base_delay * (2**attempt)
            await asyncio.sleep(delay)

    raise last_exc  # type: ignore[misc]
