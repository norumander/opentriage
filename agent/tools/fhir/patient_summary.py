"""Patient summary tool — retrieves demographics, conditions, allergies.

FHIR queries:
  GET /fhir/Patient/{uuid}
  GET /fhir/Condition?patient={uuid}&clinical-status=active
  GET /fhir/AllergyIntolerance?patient={uuid}
"""

from __future__ import annotations

from pydantic import Field

from tools.base import BaseTool, ToolInput, ToolOutput
from tools.fhir.client import FhirClient


class PatientSummaryInput(ToolInput):
    """Input for patient summary retrieval."""

    include_inactive: bool = Field(default=False, description="Include resolved conditions")


class PatientSummaryTool(BaseTool):
    """Retrieve patient demographics, active conditions, and allergies."""

    name = "patient_summary"

    def __init__(self, fhir_client: FhirClient | None = None) -> None:
        self.fhir_client = fhir_client or FhirClient()

    async def _execute(self, tool_input: ToolInput) -> ToolOutput:
        patient_input = PatientSummaryInput(**tool_input.model_dump())
        patient_id = patient_input.patient_id
        references: list[str] = []

        # Fetch patient demographics
        patient = await self.fhir_client.get(f"Patient/{patient_id}")
        references.append(f"Patient/{patient_id}")

        # Fetch conditions (filter client-side; not all FHIR servers
        # support the clinical-status search parameter)
        conditions_bundle = await self.fhir_client.get("Condition", params={"patient": patient_id})

        conditions = []
        for entry in conditions_bundle.get("entry", []):
            resource = entry.get("resource", {})
            status = resource.get("clinicalStatus", {}).get("coding", [{}])[0].get("code", "")
            if not patient_input.include_inactive and status not in ("active", ""):
                continue
            code = resource.get("code", {}).get("coding", [{}])[0]
            conditions.append(
                {
                    "code": code.get("code", ""),
                    "display": code.get("display", ""),
                    "status": status,
                    "onset_date": resource.get("onsetDateTime"),
                    "fhir_id": resource.get("id", ""),
                }
            )
            references.append(f"Condition/{resource.get('id', '')}")

        # Fetch allergies
        allergies_bundle = await self.fhir_client.get(
            "AllergyIntolerance", params={"patient": patient_id}
        )

        allergies = []
        for entry in allergies_bundle.get("entry", []):
            resource = entry.get("resource", {})
            reactions = resource.get("reaction", [])
            reaction_display = ""
            if reactions:
                manifestations = reactions[0].get("manifestation", [])
                if manifestations:
                    reaction_display = manifestations[0].get("coding", [{}])[0].get("display", "")

            allergies.append(
                {
                    "substance": resource.get("code", {}).get("coding", [{}])[0].get("display", ""),
                    "reaction": reaction_display or None,
                    "severity": resource.get("criticality", "unable-to-assess"),
                    "status": resource.get("clinicalStatus", {})
                    .get("coding", [{}])[0]
                    .get("code", "active"),
                    "fhir_id": resource.get("id", ""),
                }
            )
            references.append(f"AllergyIntolerance/{resource.get('id', '')}")

        # Build demographics
        name_parts = patient.get("name", [{}])[0]
        demographics = {
            "name": f"{' '.join(name_parts.get('given', []))} {name_parts.get('family', '')}",
            "dob": patient.get("birthDate", ""),
            "gender": patient.get("gender", ""),
            "mrn": patient.get("id", ""),
        }

        return ToolOutput(
            tool_name=self.name,
            success=True,
            data={
                "demographics": demographics,
                "conditions": conditions,
                "allergies": allergies,
            },
            source_references=references,
        )
