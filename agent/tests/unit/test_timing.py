"""Tests for per-node timing instrumentation."""

from __future__ import annotations

import asyncio

from src.agent.timing import get_node_timings, node_timer, reset_node_timings


class TestNodeTiming:
    """Test the async timing context manager and contextvars isolation."""

    async def test_records_timing(self) -> None:
        """Timer records duration in milliseconds."""
        reset_node_timings()
        async with node_timer("test_node"):
            await asyncio.sleep(0.01)  # 10ms

        timings = get_node_timings()
        assert "test_node" in timings
        assert timings["test_node"] >= 5  # At least 5ms (allowing for timer imprecision)

    async def test_multiple_nodes(self) -> None:
        """Multiple timers record independently."""
        reset_node_timings()
        async with node_timer("node_a"):
            await asyncio.sleep(0.01)
        async with node_timer("node_b"):
            await asyncio.sleep(0.01)

        timings = get_node_timings()
        assert "node_a" in timings
        assert "node_b" in timings
        assert len(timings) == 2

    async def test_reset_clears_timings(self) -> None:
        """reset_node_timings clears all recorded timings."""
        reset_node_timings()
        async with node_timer("old_node"):
            pass

        reset_node_timings()
        timings = get_node_timings()
        assert timings == {}

    async def test_concurrent_requests_isolated(self) -> None:
        """Concurrent requests get isolated timing dicts via contextvars."""

        async def request_a() -> dict[str, float]:
            reset_node_timings()
            async with node_timer("classify"):
                await asyncio.sleep(0.02)
            return get_node_timings()

        async def request_b() -> dict[str, float]:
            reset_node_timings()
            async with node_timer("sanitize"):
                await asyncio.sleep(0.01)
            return get_node_timings()

        # Run concurrently — each should see only their own timings
        timings_a, timings_b = await asyncio.gather(request_a(), request_b())
        assert "classify" in timings_a
        assert "sanitize" not in timings_a
        assert "sanitize" in timings_b
        assert "classify" not in timings_b
