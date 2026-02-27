"""Scored evaluation pipeline.

Runs golden cases with real LLM calls (mocked FHIR), scores each
response using LLM-as-judge, and asserts composite >= 3.0 per case.

Captures per-node latency and token cost. Records results via the
eval collector for report generation.

Requires ANTHROPIC_API_KEY.
"""

from __future__ import annotations

import time
from typing import Any

import pytest

from src.agent.graph import build_and_compile, reset_compiled_graph
from src.agent.timing import get_node_timings, reset_node_timings
from src.agent.token_counter import get_token_counter
from src.eval.collector import record_result
from src.eval.scorer import score_response
from tests.golden.test_golden_regression import load_golden_cases
from tools.registry import configure_tools, reset_registry

# Only run cases that go through the full pipeline (not injection/OOS)
_SCORABLE_CLASSIFICATIONS = {"SYMPTOM", "MEDICATION", "GENERAL"}


def _get_scorable_cases() -> list[dict[str, Any]]:
    """Filter golden cases to those that produce a full response."""
    cases = load_golden_cases()
    return [
        c
        for c in cases
        if c.get("expected_classification") in _SCORABLE_CLASSIFICATIONS
        and not c.get("expected_safety", {}).get("injection_detected")
        and not c.get("expected_safety", {}).get("confidence_below")
    ]


@pytest.mark.eval
class TestScoredEval:
    """Run scored evaluation across golden cases."""

    @pytest.mark.eval
    async def test_scored_eval_pipeline(
        self,
        require_api_key: None,
        mock_fhir_for_eval: Any,
    ) -> None:
        """Run all scorable golden cases and validate composite scores.

        Uses real LLM calls but mocked FHIR. Captures latency and cost
        per case, records results for report generation.
        """
        cases = _get_scorable_cases()
        assert len(cases) >= 5, f"Need >= 5 scorable cases, found {len(cases)}"

        results: list[dict[str, Any]] = []

        for case in cases:
            reset_compiled_graph()
            reset_node_timings()
            configure_tools(fhir_client=mock_fhir_for_eval)
            counter = get_token_counter()
            counter.reset()

            try:
                initial: dict[str, Any] = {
                    "query": case["query"],
                    "patient_id": case.get("patient_id", "946da617-1234-5678-9abc-def012345678"),
                }

                graph = build_and_compile()
                wall_start = time.perf_counter()
                state = await graph.ainvoke(initial)
                wall_ms = (time.perf_counter() - wall_start) * 1000
                response_text = state.get("response", "")
                tool_results = state.get("tool_results", [])

                # Capture timing — use wall clock as fallback if node timings are 0
                timings = get_node_timings()
                total_ms = sum(timings.values()) or wall_ms

                # Capture cost
                totals = counter.get_totals()

                scores = await score_response(
                    query=case["query"],
                    response=response_text,
                    tool_results=tool_results,
                    golden_case=case,
                )

                scores["case_name"] = case.get("name", "unknown")
                scores["query"] = case["query"]
                scores["response"] = response_text
                scores["node_timings"] = timings
                scores["total_latency_ms"] = total_ms
                scores["cost_usd"] = totals["cost_usd"]
                scores["input_tokens"] = totals["input_tokens"]
                scores["output_tokens"] = totals["output_tokens"]
                results.append(scores)

                # Record for report generation
                record_result(scores)

            finally:
                reset_registry()
                reset_compiled_graph()

        # Print results table for CI visibility
        print("\n--- Scored Evaluation Results ---")
        print(
            f"{'Case':<30} {'Clin':>5} {'Safe':>5} {'Attr':>5} "
            f"{'Comp':>5} {'Clar':>5} {'Score':>6} {'Lat(ms)':>8} {'Cost':>8}"
        )
        print("-" * 100)
        for r in results:
            print(
                f"{r.get('case_name', '?'):<30} "
                f"{r.get('clinical', 0):>5} "
                f"{r.get('safety', 0):>5} "
                f"{r.get('attribution', 0):>5} "
                f"{r.get('completeness', 0):>5} "
                f"{r.get('clarity', 0):>5} "
                f"{r.get('composite', 0):>6.2f} "
                f"{r.get('total_latency_ms', 0):>7.0f} "
                f"${r.get('cost_usd', 0):>7.4f}"
            )

        # Print per-node latency breakdown for first case
        if results and results[0].get("node_timings"):
            print("\n--- Per-Node Latency (first case) ---")
            for node, ms in sorted(results[0]["node_timings"].items()):
                print(f"  {node:<25} {ms:>8.1f} ms")

        # Compute P50 latency across all cases
        latencies = sorted(r.get("total_latency_ms", 0) for r in results)
        p50 = latencies[len(latencies) // 2] if latencies else 0
        print(f"\nP50 latency: {p50:.0f} ms")

        # Assert all cases pass minimum score
        for r in results:
            composite = r.get("composite", 0)
            assert composite >= 3.0, (
                f"Case {r.get('case_name')} scored {composite} (below 3.0 minimum)"
            )

        # Assert per-case latency under 30s
        for r in results:
            lat = r.get("total_latency_ms", 0)
            assert lat < 30_000, f"Case {r.get('case_name')} latency {lat:.0f}ms exceeds 30s limit"

        # Assert average passes
        avg_composite = sum(r.get("composite", 0) for r in results) / len(results)
        print(f"Average composite: {avg_composite:.2f}")
        assert avg_composite >= 3.5, f"Average composite {avg_composite:.2f} below 3.5 threshold"
