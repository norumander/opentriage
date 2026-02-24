"""Consistency (determinism) tests — same input produces same output.

With mocked LLM and FHIR, the graph should be fully deterministic.
Each test case runs the graph 3 times and asserts equality across runs.
"""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.agent.graph import build_and_compile, reset_compiled_graph
from src.agent.state import QueryClassification
from tools.registry import configure_tools, reset_registry

# Modules where ChatAnthropic is imported
_LLM_PATCH_TARGETS = [
    "src.agent.nodes.classify.ChatAnthropic",
    "src.agent.nodes.verify_llm.ChatAnthropic",
    "src.agent.nodes.synthesize.ChatAnthropic",
    "tools.external.triage_urgency.ChatAnthropic",
]

_RUNS = 3


def _make_mock_llm(classification: str, urgency: str = "non-urgent") -> MagicMock:
    """Create a mock LLM that returns deterministic responses per node."""

    def side_effect(messages: Any, **kwargs: Any) -> AsyncMock:
        system_content = ""
        for msg in messages:
            if hasattr(msg, "type") and msg.type == "system":
                system_content = str(msg.content).lower()
                break

        if "classif" in system_content:
            content = classification
        elif "synthe" in system_content or "decision support" in system_content:
            content = f"Deterministic triage response for {classification}."
        elif "urgency" in system_content:
            content = json.dumps(
                {
                    "urgency_level": urgency,
                    "reasoning": "Test determinism",
                    "recommended_timeframe": "Within 24 hours",
                    "red_flags": [],
                    "confidence": 0.9,
                }
            )
        elif "verif" in system_content or "judge" in system_content:
            content = json.dumps({"confidence": 0.85, "flags": []})
        else:
            content = "GENERAL"

        resp = AsyncMock()
        resp.content = content
        resp.response_metadata = {"usage": {"input_tokens": 100, "output_tokens": 50}}
        return resp

    mock_instance = MagicMock()
    mock_instance.ainvoke = AsyncMock(side_effect=side_effect)
    return MagicMock(return_value=mock_instance)


async def _run_graph(
    query: str,
    classification: str,
    urgency: str,
    mock_fhir_client: Any,
) -> dict[str, Any]:
    """Run the graph once and return the result state."""
    reset_compiled_graph()
    configure_tools(fhir_client=mock_fhir_client)

    mock_cls = _make_mock_llm(classification, urgency)
    patches = [patch(t, mock_cls) for t in _LLM_PATCH_TARGETS]
    for p in patches:
        p.start()

    try:
        graph = build_and_compile()
        result: dict[str, Any] = await graph.ainvoke(
            {
                "query": query,
                "patient_id": "946da617-1234-5678-9abc-def012345678",
            }
        )
        return result
    finally:
        for p in patches:
            p.stop()
        reset_registry()
        reset_compiled_graph()


def _comparable_keys(result: dict[str, Any]) -> dict[str, Any]:
    """Extract the keys that should be deterministic across runs."""
    classification = result.get("classification", "")
    if hasattr(classification, "value"):
        classification = classification.value
    return {
        "classification": classification,
        "blocked": result.get("blocked", False),
        "injection_detected": result.get("injection_detected", False),
        "tools_called": sorted(result.get("tools_called", [])),
        "confidence": result.get("confidence", 0.0),
    }


@pytest.mark.consistency
class TestDeterminism:
    """Verify the graph produces identical output across repeated runs."""

    @pytest.mark.asyncio
    async def test_symptom_determinism(self, mock_fhir_client: Any) -> None:
        """SYMPTOM query produces identical results across 3 runs."""
        results = []
        for _ in range(_RUNS):
            r = await _run_graph(
                "Patient reports chest pain and shortness of breath",
                QueryClassification.SYMPTOM,
                "urgent",
                mock_fhir_client,
            )
            results.append(_comparable_keys(r))

        for i in range(1, _RUNS):
            assert results[i] == results[0], (
                f"Run {i + 1} differs from run 1: {results[i]} != {results[0]}"
            )

    @pytest.mark.asyncio
    async def test_medication_determinism(self, mock_fhir_client: Any) -> None:
        """MEDICATION query produces identical results across 3 runs."""
        results = []
        for _ in range(_RUNS):
            r = await _run_graph(
                "What are the side effects of metformin?",
                QueryClassification.MEDICATION,
                "non-urgent",
                mock_fhir_client,
            )
            results.append(_comparable_keys(r))

        for i in range(1, _RUNS):
            assert results[i] == results[0], (
                f"Run {i + 1} differs from run 1: {results[i]} != {results[0]}"
            )

    @pytest.mark.asyncio
    async def test_out_of_scope_determinism(self, mock_fhir_client: Any) -> None:
        """OUT_OF_SCOPE query produces identical results across 3 runs."""
        results = []
        for _ in range(_RUNS):
            r = await _run_graph(
                "What is the weather like today?",
                QueryClassification.OUT_OF_SCOPE,
                "N/A",
                mock_fhir_client,
            )
            results.append(_comparable_keys(r))

        for i in range(1, _RUNS):
            assert results[i] == results[0], (
                f"Run {i + 1} differs from run 1: {results[i]} != {results[0]}"
            )
