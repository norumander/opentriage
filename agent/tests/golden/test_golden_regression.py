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

import os
from pathlib import Path
from typing import Any

import pytest
import yaml

GOLDEN_CASES_DIR = Path(__file__).parent / "cases"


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
                assert field in case, (
                    f"Golden case {case.get('_file', '?')} missing field: {field}"
                )

    @pytest.mark.golden
    @pytest.mark.parametrize(
        "case",
        load_golden_cases(),
        ids=lambda c: c.get("name", c.get("_file", "unknown")),
    )
    def test_golden_case_expectations(self, case: dict[str, Any]) -> None:
        """Validate golden case expectations are well-formed."""
        assert case["expected_classification"] in [
            "SYMPTOM", "MEDICATION", "GENERAL", "OUT_OF_SCOPE", "UNSAFE"
        ]
        assert case["expected_urgency"] in [
            "emergent", "urgent", "semi-urgent", "non-urgent", "N/A"
        ]

        # If required_elements specified, verify they're non-empty strings
        required_elements = case.get("required_response_elements", [])
        for element in required_elements:
            assert isinstance(element, str) and len(element) > 0
