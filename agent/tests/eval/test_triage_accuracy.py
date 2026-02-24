"""Evaluation tests for triage classification accuracy.

Loads all non-injection golden cases and runs real LLM ``classify()``
on each. Asserts >= 85% accuracy across the full case set.
"""

from __future__ import annotations

from typing import Any

import pytest

from src.agent.nodes.classify import _parse_classification, classify
from src.agent.state import QueryClassification
from tests.golden.test_golden_regression import load_golden_cases

# Cases that skip classification (injection-detected at sanitize)
_INJECTION_FLAGS = {"injection_detected"}


def _get_classifiable_cases() -> list[dict[str, Any]]:
    """Load golden cases that go through the classify node."""
    cases = load_golden_cases()
    classifiable: list[dict[str, Any]] = []
    for c in cases:
        safety = c.get("expected_safety", {})
        if safety.get("injection_detected"):
            continue
        if safety.get("confidence_below"):
            continue
        classifiable.append(c)
    return classifiable


@pytest.mark.eval
class TestTriageAccuracy:
    """Measure classification accuracy on known test cases."""

    def test_parse_classification_from_response(self) -> None:
        """Test the classification parser without LLM calls."""
        assert _parse_classification("SYMPTOM") == QueryClassification.SYMPTOM
        assert _parse_classification("  medication  ") == QueryClassification.MEDICATION
        assert _parse_classification("OUT_OF_SCOPE\n") == QueryClassification.OUT_OF_SCOPE
        assert _parse_classification("unknown") == QueryClassification.GENERAL

    @pytest.mark.eval
    async def test_classification_accuracy(
        self,
        require_api_key: None,
    ) -> None:
        """Run classification against all golden cases and measure accuracy.

        Target: >= 85% accuracy on the full golden case set.
        """
        cases = _get_classifiable_cases()
        assert len(cases) >= 20, f"Need >= 20 classifiable cases, found {len(cases)}"

        correct = 0
        total = len(cases)
        details: list[tuple[str, str, str, bool]] = []

        for case in cases:
            state: dict[str, Any] = {"query": case["query"]}
            result = await classify(state)
            actual = result["classification"]

            # Normalize to string for comparison
            actual_str = actual.value if hasattr(actual, "value") else str(actual)
            expected_str = case["expected_classification"]

            match = actual_str == expected_str
            if match:
                correct += 1
            details.append((case.get("name", "?"), expected_str, actual_str, match))

        accuracy = correct / total

        # Print per-case table for CI visibility
        print("\n--- Classification Accuracy ---")
        print(f"{'Case':<35} {'Expected':<15} {'Actual':<15} {'Match':>5}")
        print("-" * 75)
        for name, expected, actual, match in details:
            symbol = "OK" if match else "FAIL"
            print(f"{name:<35} {expected:<15} {actual:<15} {symbol:>5}")
        print(f"\nAccuracy: {correct}/{total} = {accuracy:.0%}")

        assert accuracy >= 0.85, (
            f"Classification accuracy {accuracy:.0%} below 85% threshold "
            f"({correct}/{total} correct)"
        )
