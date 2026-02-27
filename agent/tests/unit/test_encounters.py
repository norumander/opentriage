"""Tests for the encounters FHIR tool."""

from __future__ import annotations

import pytest

from tools.base import ToolInput
from tools.fhir.encounters import EncountersTool


class TestEncountersTool:
    """Test encounters tool with mock FHIR client."""

    @pytest.mark.asyncio
    async def test_returns_encounters(self, mock_fhir_client) -> None:  # type: ignore[no-untyped-def]
        tool = EncountersTool(fhir_client=mock_fhir_client)
        result = await tool.execute(ToolInput(patient_id="946da617-1234-5678-9abc-def012345678"))

        assert result.success is True
        assert result.tool_name == "encounters"
        assert len(result.data["encounters"]) == 2

    @pytest.mark.asyncio
    async def test_encounter_fields(self, mock_fhir_client) -> None:  # type: ignore[no-untyped-def]
        tool = EncountersTool(fhir_client=mock_fhir_client)
        result = await tool.execute(ToolInput(patient_id="946da617-1234-5678-9abc-def012345678"))

        enc = result.data["encounters"][0]
        assert enc["type"] == "Office visit"
        assert enc["status"] == "finished"
        assert enc["provider"] == "Dr. Robert Smith"
        assert enc["fhir_id"] == "f4c7d8e9-0a1b-4c2d-e3f4-5a6b7c8d9e0f"

    @pytest.mark.asyncio
    async def test_source_references(self, mock_fhir_client) -> None:  # type: ignore[no-untyped-def]
        tool = EncountersTool(fhir_client=mock_fhir_client)
        result = await tool.execute(ToolInput(patient_id="946da617-1234-5678-9abc-def012345678"))

        assert "Encounter/f4c7d8e9-0a1b-4c2d-e3f4-5a6b7c8d9e0f" in result.source_references
        assert "Encounter/a5d8e9f0-1b2c-4d3e-f4a5-6b7c8d9e0f1a" in result.source_references
