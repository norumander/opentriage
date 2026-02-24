"""Medications tool — retrieves active medication requests.

FHIR query:
  GET /fhir/MedicationRequest?patient={uuid}&status=active
"""

from __future__ import annotations

from pydantic import Field

from tools.base import BaseTool, ToolInput, ToolOutput
from tools.fhir.client import FhirClient


class MedicationsInput(ToolInput):
    """Input for medication retrieval."""

    status: str = Field(default="active", description="Filter: active | completed | all")


class MedicationsTool(BaseTool):
    """Retrieve medication requests for a patient."""

    name = "medications"

    def __init__(self, fhir_client: FhirClient | None = None) -> None:
        self.fhir_client = fhir_client or FhirClient()

    async def _execute(self, tool_input: ToolInput) -> ToolOutput:
        med_input = MedicationsInput(**tool_input.model_dump())
        patient_id = med_input.patient_id
        references: list[str] = []

        params: dict[str, str] = {"patient": patient_id}
        if med_input.status != "all":
            params["status"] = med_input.status

        bundle = await self.fhir_client.get("MedicationRequest", params=params)

        medications = []
        for entry in bundle.get("entry", []):
            resource = entry.get("resource", {})
            med_code = resource.get("medicationCodeableConcept", {}).get("coding", [{}])[0]

            dosage_instructions = resource.get("dosageInstruction", [{}])
            dosage = ""
            frequency = ""
            route = ""
            if dosage_instructions:
                first_dosage = dosage_instructions[0]
                dosage = first_dosage.get("text", "")
                timing = first_dosage.get("timing", {}).get("code", {})
                frequency = timing.get("text", "")
                route = first_dosage.get("route", {}).get("coding", [{}])[0].get("display", "")

            medications.append(
                {
                    "name": med_code.get("display", ""),
                    "rxnorm_code": med_code.get("code"),
                    "dosage": dosage,
                    "frequency": frequency,
                    "route": route,
                    "status": resource.get("status", ""),
                    "prescriber": resource.get("requester", {}).get("display"),
                    "date_written": resource.get("authoredOn"),
                    "fhir_id": resource.get("id", ""),
                }
            )
            references.append(f"MedicationRequest/{resource.get('id', '')}")

        return ToolOutput(
            tool_name=self.name,
            success=True,
            data={"medications": medications},
            source_references=references,
        )
