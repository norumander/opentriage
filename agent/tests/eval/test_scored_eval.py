"""Scored evaluation — parametrized per case.

Runs golden cases with real LLM calls (mocked FHIR), scores each
response using LLM-as-judge, and asserts composite >= 3.0 per case.

Captures per-node latency and token cost. Records results via the
eval collector for report generation.

Usage:
    # Run single case
    pytest tests/eval/ -m eval -k "chest_pain_with_anxiety"

    # Run a few related cases
    pytest tests/eval/ -m eval -k "chest_pain or cardiac"

    # Run full suite with aggregate check
    pytest tests/eval/ -m eval

    # Run full suite, skip aggregate
    pytest tests/eval/ -m eval -k "test_eval_case"

Requires ANTHROPIC_API_KEY.
"""

from __future__ import annotations

import time
from typing import Any

import pytest

from src.agent.graph import build_and_compile, reset_compiled_graph
from src.agent.timing import get_node_timings, reset_node_timings
from src.agent.token_counter import get_token_counter
from src.eval.collector import get_results, record_result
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
    @pytest.mark.parametrize(
        "case",
        _get_scorable_cases(),
        ids=lambda c: c.get("name", c.get("_file", "unknown")),
    )
    async def test_eval_case(
        self,
        case: dict[str, Any],
        require_api_key: None,
        mock_fhir_for_eval: Any,
    ) -> None:
        """Run and score a single golden case.

        Uses real LLM calls but mocked FHIR. Captures latency and cost,
        records results for report generation.
        """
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

            # Record for report generation
            record_result(scores)

            # Print individual case result for CI visibility
            composite = scores.get("composite", 0)
            print(
                f"\n  {scores.get('case_name', '?')}: "
                f"composite={composite:.2f} "
                f"(clin={scores.get('clinical', 0)} "
                f"safe={scores.get('safety', 0)} "
                f"attr={scores.get('attribution', 0)} "
                f"comp={scores.get('completeness', 0)} "
                f"clar={scores.get('clarity', 0)}) "
                f"lat={total_ms:.0f}ms "
                f"cost=${totals['cost_usd']:.4f}"
            )

            # Assert per-case thresholds
            assert composite >= 3.0, (
                f"Case {scores.get('case_name')} scored {composite} (below 3.0 minimum)"
            )
            assert total_ms < 30_000, (
                f"Case {scores.get('case_name')} latency {total_ms:.0f}ms exceeds 30s limit"
            )

        finally:
            reset_registry()
            reset_compiled_graph()

    @pytest.mark.eval
    def test_eval_aggregate(self, require_api_key: None) -> None:
        """Validate aggregate metrics across all scored eval cases.

        Runs after all parametrized test_eval_case invocations.
        Skipped when running individual cases (fewer than 5 results).
        """
        results = get_results()
        if len(results) < 5:
            pytest.skip(
                f"Only {len(results)} eval result(s) collected — "
                "need >= 5 for aggregate check (run full suite)"
            )

        avg_composite = sum(r.get("composite", 0) for r in results) / len(results)
        print(f"\n  Aggregate: {len(results)} cases, avg composite={avg_composite:.2f}")
        assert avg_composite >= 3.5, (
            f"Average composite {avg_composite:.2f} below 3.5 threshold"
        )
