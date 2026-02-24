"""Live integration tests against OpenEMR Docker instance.

These tests verify that FHIR tools work with real data from a running
OpenEMR instance. They require:
  - Docker OpenEMR running
  - Client registered and enabled
  - Test data seeded

Run with: pytest -m live
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tools.base import ToolInput
from tools.external.drug_interactions import DrugInteractionInput, DrugInteractionTool
from tools.fhir.medications import MedicationsTool
from tools.fhir.patient_summary import PatientSummaryTool
from tools.fhir.vitals import VitalsTool

if TYPE_CHECKING:
    from tools.fhir.client import FhirClient

pytestmark = pytest.mark.live


class TestOAuth2TokenAcquisition:
    """Test JWT bearer assertion auth against live OpenEMR."""

    @pytest.mark.anyio
    async def test_token_acquisition(self, live_fhir_client: FhirClient) -> None:
        """Verify JWT auth works and returns a valid access token."""
        result = await live_fhir_client.get("metadata")
        assert result["resourceType"] == "CapabilityStatement"
        assert live_fhir_client._access_token != ""

    @pytest.mark.anyio
    async def test_token_refresh_on_expiry(self, live_fhir_client: FhirClient) -> None:
        """Force token expiry and verify auto-refresh."""
        # First request to get initial token
        await live_fhir_client.get("metadata")

        # Force expiry
        live_fhir_client._token_expires_at = 0.0

        # Second request should auto-refresh
        await live_fhir_client.get("metadata")
        second_token = live_fhir_client._access_token

        assert second_token != ""
        # Token may or may not change depending on server behavior,
        # but the request should succeed without error


class TestPatientSummaryRealData:
    """Test PatientSummaryTool with real FHIR data."""

    @pytest.mark.anyio
    async def test_patient_summary(
        self,
        live_fhir_client: FhirClient,
        live_patient_id: str,
    ) -> None:
        """Invoke PatientSummaryTool and verify demographics/conditions/allergies."""
        tool = PatientSummaryTool(fhir_client=live_fhir_client)
        result = await tool.execute(ToolInput(patient_id=live_patient_id))

        assert result.success, f"PatientSummaryTool failed: {result.error}"
        data = result.data

        # Demographics should be populated
        demographics = data.get("demographics", {})
        assert demographics.get("name"), "Patient name missing"

        # Conditions should include our seeded data
        conditions = data.get("conditions", [])
        assert len(conditions) >= 1, "No conditions found"

        # Allergies should include penicillin
        allergies = data.get("allergies", [])
        assert len(allergies) >= 1, "No allergies found"


class TestMedicationsRealData:
    """Test MedicationsTool with real FHIR data."""

    @pytest.mark.anyio
    async def test_medications(
        self,
        live_fhir_client: FhirClient,
        live_patient_id: str,
    ) -> None:
        """Invoke MedicationsTool and verify RxNorm codes extracted."""
        tool = MedicationsTool(fhir_client=live_fhir_client)
        result = await tool.execute(ToolInput(patient_id=live_patient_id))

        assert result.success, f"MedicationsTool failed: {result.error}"
        medications = result.data.get("medications", [])
        assert len(medications) >= 1, "No medications found"

        # At least one medication should have an RxNorm code
        has_rxnorm = any(m.get("rxnorm_code") for m in medications)
        assert has_rxnorm, "No RxNorm codes found in medications"


class TestVitalsRealData:
    """Test VitalsTool with real FHIR data."""

    @pytest.mark.anyio
    async def test_vitals(
        self,
        live_fhir_client: FhirClient,
        live_patient_id: str,
    ) -> None:
        """Invoke VitalsTool and verify it completes without error.

        Note: OpenEMR may not expose SQL-seeded form_vitals as FHIR
        Observations. The tool should still succeed (returning empty vitals).
        """
        tool = VitalsTool(fhir_client=live_fhir_client)
        result = await tool.execute(ToolInput(patient_id=live_patient_id))

        assert result.success, f"VitalsTool failed: {result.error}"
        # Vitals may be empty if OpenEMR doesn't expose form_vitals via FHIR
        assert "vitals" in result.data


class TestDrugInteractionsRealRxNorm:
    """Test DrugInteractionTool with real RxNorm codes."""

    @pytest.mark.anyio
    async def test_drug_interactions_from_meds(
        self,
        live_fhir_client: FhirClient,
        live_patient_id: str,
    ) -> None:
        """Invoke DrugInteractionTool with RxNorm codes from medications output."""
        # First get medications
        med_tool = MedicationsTool(fhir_client=live_fhir_client)
        med_result = await med_tool.execute(ToolInput(patient_id=live_patient_id))
        assert med_result.success

        # Extract RxNorm codes
        medications = med_result.data.get("medications", [])
        rxcodes = [m["rxnorm_code"] for m in medications if m.get("rxnorm_code")]
        assert len(rxcodes) >= 2, "Need at least 2 RxNorm codes for interaction check"

        # Check interactions
        drug_tool = DrugInteractionTool()
        drug_result = await drug_tool.execute(
            DrugInteractionInput(patient_id=live_patient_id, medications=rxcodes)
        )
        assert drug_result.success, f"DrugInteractionTool failed: {drug_result.error}"
        assert "interactions" in drug_result.data
        assert "label_warnings" in drug_result.data


class TestFullTriagePipeline:
    """Test the full graph pipeline with real FHIR data (mock LLM)."""

    @pytest.mark.anyio
    async def test_full_pipeline(
        self,
        configure_live_tools: None,
        live_patient_id: str,
        mock_llm: None,
    ) -> None:
        """Invoke graph end-to-end with real FHIR, mock LLM."""
        from src.agent.graph import build_and_compile

        graph = build_and_compile()

        result = await graph.ainvoke(
            {
                "query": "Patient reports headache and dizziness",
                "patient_id": live_patient_id,
            }
        )

        # Pipeline should complete without error
        assert result is not None
        # Tool results should be populated with real data
        tool_results = result.get("tool_results", [])
        assert len(tool_results) >= 1, "No tool results from pipeline"
