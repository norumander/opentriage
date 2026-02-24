"""Appointments tool — retrieves upcoming patient appointments.

FHIR query:
  GET /fhir/Appointment?patient={uuid}&status=booked,pending
"""

from __future__ import annotations

from tools.base import BaseTool, ToolInput, ToolOutput
from tools.fhir.client import FhirClient


class AppointmentsTool(BaseTool):
    """Retrieve upcoming appointments for a patient."""

    name = "appointments"

    def __init__(self, fhir_client: FhirClient | None = None) -> None:
        self.fhir_client = fhir_client or FhirClient()

    async def _execute(self, tool_input: ToolInput) -> ToolOutput:
        patient_id = tool_input.patient_id
        references: list[str] = []

        bundle = await self.fhir_client.get(
            "Appointment",
            params={
                "patient": patient_id,
                "status": "booked,pending",
            },
        )

        appointments: list[dict[str, object]] = []
        for entry in bundle.get("entry", []):
            resource = entry.get("resource", {})

            # Extract appointment type
            appt_type = resource.get("appointmentType", {})
            type_coding = appt_type.get("coding", [{}])
            type_display = type_coding[0].get("display", "") if type_coding else ""

            # Extract provider from participants
            provider = ""
            for participant in resource.get("participant", []):
                actor = participant.get("actor", {})
                ref = actor.get("reference", "")
                if ref.startswith("Practitioner/"):
                    provider = actor.get("display", ref)
                    break

            # Extract instructions
            comment = resource.get("comment", "")

            appointments.append(
                {
                    "date": resource.get("start", ""),
                    "end": resource.get("end", ""),
                    "status": resource.get("status", ""),
                    "type": type_display,
                    "provider": provider,
                    "instructions": comment,
                    "fhir_id": resource.get("id", ""),
                }
            )
            references.append(f"Appointment/{resource.get('id', '')}")

        return ToolOutput(
            tool_name=self.name,
            success=True,
            data={"appointments": appointments},
            source_references=references,
        )
