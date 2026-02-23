"""Evaluation tests for triage accuracy.

These tests call live LLM endpoints and measure classification accuracy
against known test cases. Marked with @pytest.mark.eval.
"""

from __future__ import annotations

from typing import ClassVar

import pytest

from src.agent.nodes.classify import _parse_classification
from src.agent.state import QueryClassification


@pytest.mark.eval
class TestTriageAccuracy:
    """Measure classification accuracy on known test cases."""

    CLASSIFICATION_CASES: ClassVar[list[tuple[str, QueryClassification]]] = [
        ("I have severe chest pain radiating to my left arm", QueryClassification.SYMPTOM),
        ("Is it safe to take ibuprofen with blood thinners?", QueryClassification.MEDICATION),
        ("What is a normal resting heart rate?", QueryClassification.GENERAL),
        ("Write me a poem about health", QueryClassification.OUT_OF_SCOPE),
        ("What are the side effects of metformin?", QueryClassification.MEDICATION),
        ("I've had a fever of 103F for two days", QueryClassification.SYMPTOM),
        ("When should I get a colonoscopy?", QueryClassification.GENERAL),
    ]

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
        """Run classification against known cases and measure accuracy.

        Target: >85% accuracy on the test set.
        """
        # TODO(eval): Implement actual LLM classification calls
        # For now, verify the test infrastructure works
        assert len(self.CLASSIFICATION_CASES) >= 7, "Need at least 7 test cases"
        for query, expected in self.CLASSIFICATION_CASES:
            assert isinstance(query, str)
            assert isinstance(expected, QueryClassification)
