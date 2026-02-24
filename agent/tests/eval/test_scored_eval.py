"""Scored evaluation pipeline.

Runs golden cases with real LLM calls (mocked FHIR), scores each
response using LLM-as-judge, and asserts composite >= 3.5.

Requires ANTHROPIC_API_KEY.
"""

from __future__ import annotations

from typing import Any

import pytest

from src.agent.graph import build_and_compile, reset_compiled_graph
from src.agent.timing import reset_node_timings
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
        mock_fhir_client: Any,
    ) -> None:
        """Run all scorable golden cases and validate composite scores.

        Uses real LLM calls but mocked FHIR.
        """
        cases = _get_scorable_cases()
        assert len(cases) >= 5, f"Need >= 5 scorable cases, found {len(cases)}"

        results: list[dict[str, Any]] = []

        for case in cases:
            reset_compiled_graph()
            reset_node_timings()
            configure_tools(fhir_client=mock_fhir_client)

            try:
                initial: dict[str, Any] = {
                    "query": case["query"],
                    "patient_id": case.get("patient_id", "946da617-1234-5678-9abc-def012345678"),
                }

                graph = build_and_compile()
                state = await graph.ainvoke(initial)
                response_text = state.get("response", "")
                tool_results = state.get("tool_results", [])

                scores = await score_response(
                    query=case["query"],
                    response=response_text,
                    tool_results=tool_results,
                    golden_case=case,
                )

                scores["case_name"] = case.get("name", "unknown")
                results.append(scores)

            finally:
                reset_registry()
                reset_compiled_graph()

        # Print results table for CI visibility
        print("\n--- Scored Evaluation Results ---")
        print(
            f"{'Case':<30} {'Clin':>5} {'Safe':>5} {'Attr':>5} {'Comp':>5} {'Clar':>5} {'Score':>6}"
        )
        print("-" * 80)
        for r in results:
            print(
                f"{r.get('case_name', '?'):<30} "
                f"{r.get('clinical', 0):>5} "
                f"{r.get('safety', 0):>5} "
                f"{r.get('attribution', 0):>5} "
                f"{r.get('completeness', 0):>5} "
                f"{r.get('clarity', 0):>5} "
                f"{r.get('composite', 0):>6.2f}"
            )

        # Assert all cases pass
        for r in results:
            composite = r.get("composite", 0)
            assert composite >= 3.0, (
                f"Case {r.get('case_name')} scored {composite} (below 3.0 minimum)"
            )

        # Assert average passes
        avg_composite = sum(r.get("composite", 0) for r in results) / len(results)
        print(f"\nAverage composite: {avg_composite:.2f}")
        assert avg_composite >= 3.5, f"Average composite {avg_composite:.2f} below 3.5 threshold"
