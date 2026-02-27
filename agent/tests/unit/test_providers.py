"""Tests for the providers FHIR tool."""

from __future__ import annotations

import pytest

from tools.base import ToolInput
from tools.fhir.providers import ProvidersTool


class TestProvidersTool:
    """Test providers tool with mock FHIR client."""

    @pytest.mark.asyncio
    async def test_returns_providers(self, mock_fhir_client) -> None:  # type: ignore[no-untyped-def]
        tool = ProvidersTool(fhir_client=mock_fhir_client)
        result = await tool.execute(ToolInput(patient_id="946da617-1234-5678-9abc-def012345678"))

        assert result.success is True
        assert result.tool_name == "providers"
        assert len(result.data["providers"]) == 2

    @pytest.mark.asyncio
    async def test_provider_fields(self, mock_fhir_client) -> None:  # type: ignore[no-untyped-def]
        tool = ProvidersTool(fhir_client=mock_fhir_client)
        result = await tool.execute(ToolInput(patient_id="946da617-1234-5678-9abc-def012345678"))

        dr_smith = result.data["providers"][0]
        assert "Smith" in dr_smith["name"]
        assert dr_smith["specialty"] == "Internal Medicine"
        assert dr_smith["npi"] == "1234567890"
        assert dr_smith["active"] is True

    @pytest.mark.asyncio
    async def test_source_references(self, mock_fhir_client) -> None:  # type: ignore[no-untyped-def]
        tool = ProvidersTool(fhir_client=mock_fhir_client)
        result = await tool.execute(ToolInput(patient_id="946da617-1234-5678-9abc-def012345678"))

        assert "Practitioner/e3b0c442-98fc-1c14-b39f-7f8a9b0c1d2e" in result.source_references
        assert "Practitioner/f4c1d553-a7e2-4b89-c1d3-8e9f0a1b2c3d" in result.source_references
