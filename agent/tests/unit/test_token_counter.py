"""Tests for token counting and cost calculation."""

from __future__ import annotations

import asyncio

import pytest

from src.agent.token_counter import TokenCounter, get_token_counter


class TestTokenCounter:
    """Test token accumulation and cost calculation."""

    def test_single_record(self) -> None:
        """Single node usage is recorded correctly."""
        counter = TokenCounter()
        counter.record("classify", input_tokens=800, output_tokens=100)
        totals = counter.get_totals()
        assert totals["input_tokens"] == 800
        assert totals["output_tokens"] == 100

    def test_multiple_records_accumulate(self) -> None:
        """Multiple records across different nodes accumulate."""
        counter = TokenCounter()
        counter.record("classify", input_tokens=800, output_tokens=100)
        counter.record("verify_llm", input_tokens=2000, output_tokens=300)
        counter.record("synthesize", input_tokens=3000, output_tokens=500)
        totals = counter.get_totals()
        assert totals["input_tokens"] == 5800
        assert totals["output_tokens"] == 900

    def test_same_node_accumulates(self) -> None:
        """Multiple records for the same node accumulate."""
        counter = TokenCounter()
        counter.record("classify", input_tokens=400, output_tokens=50)
        counter.record("classify", input_tokens=400, output_tokens=50)
        totals = counter.get_totals()
        assert totals["input_tokens"] == 800
        assert totals["output_tokens"] == 100

    def test_cost_calculation_haiku(self) -> None:
        """Haiku pricing: $0.25/M input, $1.25/M output."""
        counter = TokenCounter()
        counter.record("classify", input_tokens=1_000_000, output_tokens=1_000_000)
        totals = counter.get_totals()
        assert totals["cost_usd"] == pytest.approx(1.5, rel=1e-3)  # 0.25 + 1.25

    def test_cost_calculation_sonnet(self) -> None:
        """Sonnet pricing: $3/M input, $15/M output."""
        counter = TokenCounter()
        counter.record("synthesize", input_tokens=1_000_000, output_tokens=1_000_000)
        totals = counter.get_totals()
        assert totals["cost_usd"] == pytest.approx(18.0, rel=1e-3)  # 3 + 15

    def test_cost_calculation_mixed(self) -> None:
        """Typical query: Haiku classify + Sonnet verify + synthesize."""
        counter = TokenCounter()
        counter.record("classify", input_tokens=800, output_tokens=100)
        counter.record("verify_llm", input_tokens=2000, output_tokens=300)
        counter.record("synthesize", input_tokens=3000, output_tokens=500)
        totals = counter.get_totals()
        # Haiku: (800 * 0.25 + 100 * 1.25) / 1M = 0.000325
        # Sonnet verify: (2000 * 3 + 300 * 15) / 1M = 0.0105
        # Sonnet synth: (3000 * 3 + 500 * 15) / 1M = 0.0165
        expected = 0.000325 + 0.0105 + 0.0165
        assert totals["cost_usd"] == pytest.approx(expected, rel=1e-2)

    def test_reset_clears(self) -> None:
        """Reset clears all recorded usage."""
        counter = TokenCounter()
        counter.record("classify", input_tokens=800, output_tokens=100)
        counter.reset()
        totals = counter.get_totals()
        assert totals["input_tokens"] == 0
        assert totals["output_tokens"] == 0
        assert totals["cost_usd"] == 0.0

    async def test_contextvars_isolation(self) -> None:
        """Concurrent requests get isolated counters."""

        async def request_a() -> dict[str, float | int]:
            counter = get_token_counter()
            counter.reset()
            counter.record("classify", input_tokens=1000, output_tokens=200)
            return counter.get_totals()

        async def request_b() -> dict[str, float | int]:
            counter = get_token_counter()
            counter.reset()
            counter.record("synthesize", input_tokens=5000, output_tokens=800)
            return counter.get_totals()

        totals_a, totals_b = await asyncio.gather(request_a(), request_b())
        # Each request should see only its own tokens
        assert totals_a["input_tokens"] == 1000
        assert totals_b["input_tokens"] == 5000
