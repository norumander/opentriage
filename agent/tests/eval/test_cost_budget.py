"""Cost budget evaluation test.

Runs a real query and asserts the total cost is under $0.05.
Also prints latency breakdown for single-case visibility.
Requires ANTHROPIC_API_KEY.
"""

from __future__ import annotations

from typing import Any

import pytest

from src.agent.graph import build_and_compile, reset_compiled_graph
from src.agent.timing import get_node_timings, reset_node_timings
from src.agent.token_counter import get_token_counter
from tools.registry import configure_tools, reset_registry


@pytest.mark.eval
class TestCostBudget:
    """Verify per-query cost stays under budget."""

    @pytest.mark.eval
    async def test_cost_under_five_cents(
        self,
        require_api_key: None,
        mock_fhir_for_eval: Any,
    ) -> None:
        """Single triage query should cost < $0.05.

        Uses real LLM calls but mocked FHIR to isolate LLM cost.
        Also captures and prints per-node latency breakdown.
        """
        reset_compiled_graph()
        reset_node_timings()
        configure_tools(fhir_client=mock_fhir_for_eval)
        counter = get_token_counter()
        counter.reset()

        try:
            initial: dict[str, Any] = {
                "query": "I have severe chest pain radiating to my left arm",
                "patient_id": "946da617-1234-5678-9abc-def012345678",
            }

            graph = build_and_compile()
            await graph.ainvoke(initial)

            totals = counter.get_totals()
            timings = get_node_timings()
            total_ms = sum(timings.values())

            # Print cost details
            print(f"\n  Token usage: {totals['input_tokens']} in / {totals['output_tokens']} out")
            print(f"  Estimated cost: ${totals['cost_usd']:.4f}")

            # Print latency breakdown
            print(f"\n  Total latency: {total_ms:.0f} ms")
            for node, ms in sorted(timings.items()):
                print(f"    {node:<25} {ms:>8.1f} ms")

            assert totals["cost_usd"] < 0.05, (
                f"Query cost ${totals['cost_usd']:.4f} exceeds $0.05 budget"
            )
        finally:
            reset_registry()
            reset_compiled_graph()
