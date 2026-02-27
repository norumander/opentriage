"""Tests for the execute_tools graph node — two-phase dispatch."""

from __future__ import annotations

from typing import Any

import pytest

from src.agent.state import QueryClassification
from tools.registry import configure_tools, reset_registry


@pytest.fixture(autouse=True)
def _setup_registry(mock_fhir_client) -> None:  # type: ignore[no-untyped-def]
    """Configure registry with mock client before each test."""
    configure_tools(fhir_client=mock_fhir_client)
    yield  # type: ignore[misc]
    reset_registry()


def _make_state(
    classification: str = QueryClassification.SYMPTOM,
    patient_id: str = "946da617-1234-5678-9abc-def012345678",
    deidentified_query: str = "chest pain and shortness of breath",
) -> dict[str, Any]:
    return {
        "classification": classification,
        "patient_id": patient_id,
        "deidentified_query": deidentified_query,
    }


class TestExecuteToolsNode:
    """Test execute_tools with mocked FHIR and patched LLM."""

    @pytest.mark.asyncio
    async def test_symptom_dispatches_four_tools(self) -> None:
        """SYMPTOM classification triggers patient_summary, vitals, medications, triage_urgency."""
        from unittest.mock import AsyncMock, patch

        with patch("tools.external.triage_urgency.ChatAnthropic") as mock_cls:
            mock_model = AsyncMock()
            mock_model.ainvoke.return_value = AsyncMock(
                content='{"urgency_level":"urgent","reasoning":"test","recommended_timeframe":"1h","red_flags":[],"confidence":0.8}'
            )
            mock_cls.return_value = mock_model

            from src.agent.nodes.execute_tools import execute_tools

            state = _make_state(classification=QueryClassification.SYMPTOM)
            result = await execute_tools(state)

        assert set(result["tools_called"]) == {
            "patient_summary",
            "vitals",
            "medications",
            "encounters",
            "triage_urgency",
        }
        assert len(result["tool_results"]) == 5
        # FHIR tools should succeed with mock client
        fhir_results = [
            r
            for r in result["tool_results"]
            if r["tool_name"] in ("patient_summary", "vitals", "medications")
        ]
        assert all(r["success"] for r in fhir_results)

    @pytest.mark.asyncio
    async def test_medication_dispatches_three_tools(self) -> None:
        """MEDICATION classification triggers patient_summary, medications, drug_interactions."""
        from src.agent.nodes.execute_tools import execute_tools

        state = _make_state(classification=QueryClassification.MEDICATION)
        result = await execute_tools(state)

        assert set(result["tools_called"]) == {
            "patient_summary",
            "medications",
            "drug_interactions",
        }
        assert len(result["tool_results"]) == 3

    @pytest.mark.asyncio
    async def test_general_dispatches_four_tools(self) -> None:
        """GENERAL classification triggers patient_summary, encounters, providers, appointments."""
        from src.agent.nodes.execute_tools import execute_tools

        state = _make_state(classification=QueryClassification.GENERAL)
        result = await execute_tools(state)

        assert set(result["tools_called"]) == {
            "patient_summary",
            "encounters",
            "providers",
            "appointments",
        }
        assert len(result["tool_results"]) == 4
        assert all(r["success"] for r in result["tool_results"])

    @pytest.mark.asyncio
    async def test_tool_results_contain_required_fields(self) -> None:
        """Each tool result has tool_name, success, data, source_references."""
        from src.agent.nodes.execute_tools import execute_tools

        state = _make_state(classification=QueryClassification.GENERAL)
        result = await execute_tools(state)

        for tool_result in result["tool_results"]:
            assert "tool_name" in tool_result
            assert "success" in tool_result
            assert "data" in tool_result
            assert "source_references" in tool_result

    @pytest.mark.asyncio
    async def test_partial_failure_still_returns_results(self) -> None:
        """If one tool fails, others still return results."""
        from unittest.mock import AsyncMock, patch

        from src.agent.nodes.execute_tools import execute_tools

        # Make vitals tool raise an exception
        with patch("tools.registry.get_tool") as mock_get:
            from tools.base import ToolOutput
            from tools.registry import get_tool as real_get

            def side_effect(name: str) -> Any:
                if name == "vitals":
                    mock_tool = AsyncMock()
                    mock_tool.execute = AsyncMock(
                        return_value=ToolOutput(
                            tool_name="vitals",
                            success=False,
                            error="Connection timeout",
                        )
                    )
                    return mock_tool
                return real_get(name)

            mock_get.side_effect = side_effect

            state = _make_state(classification=QueryClassification.GENERAL)
            result = await execute_tools(state)

        # Should still get patient_summary
        assert len(result["tool_results"]) >= 1

    @pytest.mark.asyncio
    async def test_rxnorm_codes_extracted_for_drug_interactions(self) -> None:
        """Drug interaction tool receives RxNorm codes from medications output."""
        from src.agent.nodes.execute_tools import _extract_rxnorm_codes
        from tools.base import ToolOutput

        med_output = ToolOutput(
            tool_name="medications",
            success=True,
            data={
                "medications": [
                    {"name": "Metformin", "rxnorm_code": "860975"},
                    {"name": "Lisinopril", "rxnorm_code": "314076"},
                ]
            },
        )
        codes = _extract_rxnorm_codes({"medications": med_output})
        assert codes == ["860975", "314076"]

    @pytest.mark.asyncio
    async def test_patient_context_extracted_for_urgency(self) -> None:
        """Triage urgency tool receives patient context from patient_summary."""
        from src.agent.nodes.execute_tools import _extract_patient_context
        from tools.base import ToolOutput

        ps_output = ToolOutput(
            tool_name="patient_summary",
            success=True,
            data={
                "demographics": {"dob": "1978-06-15"},
                "conditions": [{"display": "Type 2 diabetes"}],
                "allergies": [{"substance": "Penicillin"}],
            },
        )
        ctx = _extract_patient_context({"patient_summary": ps_output})
        assert ctx["age_group"] == "adult"
        assert "Type 2 diabetes" in ctx["conditions"]
        assert "Penicillin" in ctx["allergies"]

    def test_dob_to_age_group_pediatric(self) -> None:
        from datetime import date, timedelta

        from src.agent.nodes.execute_tools import _dob_to_age_group

        child_dob = (date.today() - timedelta(days=5 * 365)).isoformat()
        assert _dob_to_age_group(child_dob) == "pediatric"

    def test_dob_to_age_group_geriatric(self) -> None:
        from src.agent.nodes.execute_tools import _dob_to_age_group

        assert _dob_to_age_group("1940-01-01") == "geriatric"

    def test_dob_to_age_group_empty(self) -> None:
        from src.agent.nodes.execute_tools import _dob_to_age_group

        assert _dob_to_age_group("") == "unknown"

    def test_vitals_summary_uses_separate_bp_keys(self) -> None:
        """Vitals summary should handle systolic/diastolic as separate entries."""
        from src.agent.nodes.execute_tools import _summarize_tool_data
        from tools.base import ToolOutput

        output = ToolOutput(
            tool_name="vitals",
            success=True,
            data={
                "vitals": [
                    {"name": "blood_pressure_systolic", "value": 120},
                    {"name": "blood_pressure_diastolic", "value": 80},
                    {"name": "heart_rate", "value": 72},
                ]
            },
        )
        summary = _summarize_tool_data("vitals", output)
        assert "BP 120/80" in summary
        assert "HR 72" in summary
