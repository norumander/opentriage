"""Tests for the appointments FHIR tool."""

from __future__ import annotations

import pytest

from tools.base import ToolInput
from tools.fhir.appointments import AppointmentsTool


class TestAppointmentsTool:
    """Test appointments tool with mock FHIR client."""

    @pytest.mark.asyncio
    async def test_returns_appointments(self, mock_fhir_client) -> None:  # type: ignore[no-untyped-def]
        tool = AppointmentsTool(fhir_client=mock_fhir_client)
        result = await tool.execute(ToolInput(patient_id="946da617-1234-5678-9abc-def012345678"))

        assert result.success is True
        assert result.tool_name == "appointments"
        assert len(result.data["appointments"]) == 2

    @pytest.mark.asyncio
    async def test_appointment_fields(self, mock_fhir_client) -> None:  # type: ignore[no-untyped-def]
        tool = AppointmentsTool(fhir_client=mock_fhir_client)
        result = await tool.execute(ToolInput(patient_id="946da617-1234-5678-9abc-def012345678"))

        appt = result.data["appointments"][0]
        assert appt["status"] == "booked"
        assert appt["type"] == "Follow-up visit"
        assert appt["provider"] == "Dr. Robert Smith"
        assert "glucose log" in appt["instructions"].lower()

    @pytest.mark.asyncio
    async def test_pending_appointment(self, mock_fhir_client) -> None:  # type: ignore[no-untyped-def]
        tool = AppointmentsTool(fhir_client=mock_fhir_client)
        result = await tool.execute(ToolInput(patient_id="946da617-1234-5678-9abc-def012345678"))

        pending = result.data["appointments"][1]
        assert pending["status"] == "pending"
        assert pending["type"] == "Lab work"

    @pytest.mark.asyncio
    async def test_source_references(self, mock_fhir_client) -> None:  # type: ignore[no-untyped-def]
        tool = AppointmentsTool(fhir_client=mock_fhir_client)
        result = await tool.execute(ToolInput(patient_id="946da617-1234-5678-9abc-def012345678"))

        assert "Appointment/a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d" in result.source_references
        assert "Appointment/b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e" in result.source_references
