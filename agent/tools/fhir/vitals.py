"""Vitals tool — retrieves vital signs history from Observations.

FHIR query:
  GET /fhir/Observation?patient={uuid}&category=vital-signs&_sort=-date&_count={count}
"""

from __future__ import annotations

from pydantic import Field

from tools.base import BaseTool, ToolInput, ToolOutput
from tools.fhir.client import FhirClient

# LOINC code to readable name mapping
VITAL_LOINC_MAP: dict[str, str] = {
    "8480-6": "blood_pressure_systolic",
    "8462-4": "blood_pressure_diastolic",
    "8867-4": "heart_rate",
    "9279-1": "respiratory_rate",
    "8310-5": "temperature",
    "2708-6": "oxygen_saturation",
    "29463-7": "weight",
    "8302-2": "height",
    "39156-5": "bmi",
}


class VitalsInput(ToolInput):
    """Input for vitals retrieval."""

    count: int = Field(default=5, description="Number of recent readings")


class VitalsTool(BaseTool):
    """Retrieve vital signs history for a patient."""

    name = "vitals"

    def __init__(self, fhir_client: FhirClient | None = None) -> None:
        self.fhir_client = fhir_client or FhirClient()

    async def _execute(self, tool_input: ToolInput) -> ToolOutput:
        vitals_input = VitalsInput(**tool_input.model_dump())
        patient_id = vitals_input.patient_id
        references: list[str] = []

        bundle = await self.fhir_client.get(
            "Observation",
            params={
                "patient": patient_id,
                "category": "vital-signs",
                "_sort": "-date",
                "_count": str(vitals_input.count),
            },
        )

        vitals: list[dict[str, object]] = []
        for entry in bundle.get("entry", []):
            resource = entry.get("resource", {})
            code = resource.get("code", {}).get("coding", [{}])[0].get("code", "")
            vital_name = VITAL_LOINC_MAP.get(code, code)
            value = resource.get("valueQuantity", {}).get("value")

            vitals.append(
                {
                    "date": resource.get("effectiveDateTime", ""),
                    "name": vital_name,
                    "value": value,
                    "unit": resource.get("valueQuantity", {}).get("unit", ""),
                    "loinc_code": code,
                    "fhir_id": resource.get("id", ""),
                }
            )
            references.append(f"Observation/{resource.get('id', '')}")

        return ToolOutput(
            tool_name=self.name,
            success=True,
            data={"vitals": vitals},
            source_references=references,
        )
