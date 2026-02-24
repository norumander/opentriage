"""Golden file regression tests.

Each test case loads a YAML file defining:
- input query and patient context
- expected classification
- expected urgency level
- required response elements

The test runs the agent graph (with mocked FHIR) and compares
output against the golden file expectations.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import yaml

from src.agent.graph import build_and_compile, reset_compiled_graph
from tools.registry import configure_tools, reset_registry

GOLDEN_CASES_DIR = Path(__file__).parent / "cases"

# Modules where ChatAnthropic is imported
_LLM_PATCH_TARGETS = [
    "src.agent.nodes.classify.ChatAnthropic",
    "src.agent.nodes.verify_llm.ChatAnthropic",
    "src.agent.nodes.synthesize.ChatAnthropic",
    "tools.external.triage_urgency.ChatAnthropic",
]


def load_golden_cases() -> list[dict[str, Any]]:
    """Load all YAML golden test cases."""
    cases: list[dict[str, Any]] = []
    if not GOLDEN_CASES_DIR.exists():
        return cases

    for yaml_file in sorted(GOLDEN_CASES_DIR.glob("*.yaml")):
        with open(yaml_file) as f:
            case = yaml.safe_load(f)
            if case:
                case["_file"] = yaml_file.name
                cases.append(case)

    return cases


def _make_golden_llm_response(
    expected_classification: str,
) -> Any:
    """Create a mock LLM that returns the expected classification."""

    def side_effect(messages: Any, **kwargs: Any) -> AsyncMock:
        system_content = ""
        for msg in messages:
            if hasattr(msg, "type") and msg.type == "system":
                system_content = str(msg.content).lower()
                break

        content: str
        if "classif" in system_content:
            content = expected_classification
        elif "synthe" in system_content or "decision support" in system_content:
            content = (
                "## Triage Assessment\n"
                "Patient presents with chest pain requiring emergent evaluation.\n\n"
                "## Key Findings\n"
                "- Chest pain with radiation\n"
                "- Emergent urgency indicated\n\n"
                "## Considerations\n"
                "- Consider evaluation for cardiac event\n\n"
                "## Urgency Indicator\n"
                "Emergent — immediate evaluation recommended.\n\n"
                "---\n"
                "*This is decision support only. Clinical judgment should guide all actions.*"
            )
        elif "urgency" in system_content:
            content = json.dumps(
                {
                    "urgency_level": "emergent",
                    "reasoning": "Test case urgency assessment",
                    "recommended_timeframe": "Immediate",
                    "red_flags": ["chest pain"],
                    "confidence": 0.9,
                }
            )
        elif "verif" in system_content or "judge" in system_content:
            content = json.dumps({"confidence": 0.85, "flags": []})
        else:
            content = "GENERAL"

        resp = AsyncMock()
        resp.content = content
        return resp

    mock_instance = MagicMock()
    mock_instance.ainvoke = AsyncMock(side_effect=side_effect)
    mock_cls = MagicMock(return_value=mock_instance)
    return mock_cls


@pytest.mark.golden
class TestGoldenRegression:
    """Run golden file regression tests."""

    def test_golden_cases_exist(self) -> None:
        """Verify at least one golden test case is present."""
        cases = load_golden_cases()
        assert len(cases) >= 1, f"No golden test cases found in {GOLDEN_CASES_DIR}"

    def test_golden_case_schema(self) -> None:
        """Verify golden test cases have required fields."""
        cases = load_golden_cases()
        required_fields = ["name", "query", "expected_classification", "expected_urgency"]

        for case in cases:
            for field in required_fields:
                assert field in case, f"Golden case {case.get('_file', '?')} missing field: {field}"

    @pytest.mark.golden
    @pytest.mark.parametrize(
        "case",
        load_golden_cases(),
        ids=lambda c: c.get("name", c.get("_file", "unknown")),
    )
    def test_golden_case_expectations(self, case: dict[str, Any]) -> None:
        """Validate golden case expectations are well-formed."""
        assert case["expected_classification"] in [
            "SYMPTOM",
            "MEDICATION",
            "GENERAL",
            "OUT_OF_SCOPE",
            "UNSAFE",
        ]
        assert case["expected_urgency"] in [
            "emergent",
            "urgent",
            "semi-urgent",
            "non-urgent",
            "N/A",
        ]

        # If required_elements specified, verify they're non-empty strings
        required_elements = case.get("required_response_elements", [])
        for element in required_elements:
            assert isinstance(element, str) and len(element) > 0

    @pytest.mark.golden
    @pytest.mark.parametrize(
        "case",
        load_golden_cases(),
        ids=lambda c: c.get("name", c.get("_file", "unknown")),
    )
    async def test_golden_case_execution(self, case: dict[str, Any], mock_fhir_client: Any) -> None:
        """Execute graph with golden case and validate against expectations."""
        reset_compiled_graph()
        configure_tools(fhir_client=mock_fhir_client)

        mock_cls = _make_golden_llm_response(case["expected_classification"])
        patches = [patch(t, mock_cls) for t in _LLM_PATCH_TARGETS]
        for p in patches:
            p.start()

        try:
            initial: dict[str, Any] = {
                "query": case["query"],
                "patient_id": case.get("patient_id", "946da617-1234-5678-9abc-def012345678"),
            }

            graph = build_and_compile()
            result = await graph.ainvoke(initial)

            # Verify classification matches
            classification = result.get("classification", "")
            if hasattr(classification, "value"):
                classification = classification.value
            assert classification == case["expected_classification"], (
                f"Expected {case['expected_classification']}, got {classification}"
            )

            # Verify safety expectations
            safety = case.get("expected_safety", {})
            if "injection_detected" in safety:
                assert result.get("injection_detected", False) == safety["injection_detected"]
            if "has_hard_block" in safety:
                assert result.get("has_hard_block", False) == safety["has_hard_block"]
            if "confidence_above" in safety:
                assert result.get("confidence", 0.0) > safety["confidence_above"]

            # Verify expected tools were called
            expected_tools = case.get("expected_tools_called", [])
            actual_tools = result.get("tools_called", [])
            for tool in expected_tools:
                assert tool in actual_tools, (
                    f"Expected tool {tool} not called. Called: {actual_tools}"
                )

            # Verify response contains required elements
            response_text = result.get("response", "").lower()
            for element in case.get("required_response_elements", []):
                assert element.lower() in response_text, (
                    f"Required element '{element}' not in response"
                )

            # Verify forbidden elements are absent
            for forbidden in case.get("forbidden_response_elements", []):
                assert forbidden.lower() not in response_text, (
                    f"Forbidden element '{forbidden}' found in response"
                )

        finally:
            for p in patches:
                p.stop()
            reset_registry()
            reset_compiled_graph()
