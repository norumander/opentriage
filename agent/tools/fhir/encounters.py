"""Encounters tool — retrieves recent patient encounters.

FHIR query:
  GET /fhir/Encounter?patient={uuid}&_sort=-date&_count={count}
"""

from __future__ import annotations

from pydantic import Field

from tools.base import BaseTool, ToolInput, ToolOutput
from tools.fhir.client import FhirClient


class EncountersInput(ToolInput):
    """Input for encounter retrieval."""

    count: int = Field(default=10, description="Number of recent encounters")


class EncountersTool(BaseTool):
    """Retrieve recent encounters for a patient."""

    name = "encounters"

    def __init__(self, fhir_client: FhirClient | None = None) -> None:
        self.fhir_client = fhir_client or FhirClient()

    async def _execute(self, tool_input: ToolInput) -> ToolOutput:
        enc_input = EncountersInput(**tool_input.model_dump())
        patient_id = enc_input.patient_id
        references: list[str] = []

        bundle = await self.fhir_client.get(
            "Encounter",
            params={
                "patient": patient_id,
                "_sort": "-date",
                "_count": str(enc_input.count),
            },
        )

        encounters: list[dict[str, object]] = []
        for entry in bundle.get("entry", []):
            resource = entry.get("resource", {})

            # Extract encounter type
            type_coding = resource.get("type", [{}])
            enc_type = ""
            if isinstance(type_coding, list) and type_coding:
                enc_type = type_coding[0].get("coding", [{}])[0].get("display", "")

            # Extract period
            period = resource.get("period", {})

            # Extract reason
            reason_list = resource.get("reasonCode", [])
            reasons: list[str] = []
            for reason in reason_list:
                coding = reason.get("coding", [{}])
                if coding:
                    reasons.append(coding[0].get("display", ""))

            # Extract provider
            participants = resource.get("participant", [])
            provider = ""
            if participants:
                individual = participants[0].get("individual", {})
                provider = individual.get("display", "")

            encounters.append(
                {
                    "type": enc_type,
                    "status": resource.get("status", ""),
                    "period_start": period.get("start", ""),
                    "period_end": period.get("end", ""),
                    "provider": provider,
                    "reasons": reasons,
                    "fhir_id": resource.get("id", ""),
                }
            )
            references.append(f"Encounter/{resource.get('id', '')}")

        return ToolOutput(
            tool_name=self.name,
            success=True,
            data={"encounters": encounters},
            source_references=references,
        )
