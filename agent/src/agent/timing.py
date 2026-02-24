"""Per-node timing instrumentation for the agent graph.

Uses contextvars for per-request isolation so concurrent requests
get independent timing dicts.

Usage:
    async with node_timer("classify"):
        result = await classify(state)

    timings = get_node_timings()  # {"classify": 42.5, ...}
"""

from __future__ import annotations

import time
from contextlib import asynccontextmanager
from contextvars import ContextVar
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

# Per-request timing storage — default None, initialized via reset_node_timings()
_node_timings: ContextVar[dict[str, float] | None] = ContextVar("_node_timings", default=None)


def reset_node_timings() -> None:
    """Initialize a fresh timing dict for the current request."""
    _node_timings.set({})


def get_node_timings() -> dict[str, float]:
    """Return {node_name: duration_ms} for the current request."""
    timings = _node_timings.get()
    return dict(timings) if timings is not None else {}


@asynccontextmanager
async def node_timer(node_name: str) -> AsyncIterator[None]:
    """Async context manager that records node execution time in ms."""
    start = time.perf_counter()
    try:
        yield
    finally:
        duration_ms = (time.perf_counter() - start) * 1000
        timings = _node_timings.get() or {}
        updated = {**timings, node_name: duration_ms}
        _node_timings.set(updated)
