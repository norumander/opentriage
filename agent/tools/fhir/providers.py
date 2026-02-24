"""Providers tool — searches for active practitioners.

FHIR query:
  GET /fhir/Practitioner?active=true
"""

from __future__ import annotations

from tools.base import BaseTool, ToolInput, ToolOutput
from tools.fhir.client import FhirClient


class ProvidersTool(BaseTool):
    """Search for active practitioners in the organization."""

    name = "providers"

    def __init__(self, fhir_client: FhirClient | None = None) -> None:
        self.fhir_client = fhir_client or FhirClient()

    async def _execute(self, tool_input: ToolInput) -> ToolOutput:
        references: list[str] = []

        bundle = await self.fhir_client.get(
            "Practitioner",
            params={"active": "true"},
        )

        providers: list[dict[str, object]] = []
        for entry in bundle.get("entry", []):
            resource = entry.get("resource", {})

            # Extract name
            names = resource.get("name", [{}])
            name = ""
            if isinstance(names, list) and names:
                family = names[0].get("family", "")
                given = names[0].get("given", [])
                prefix = names[0].get("prefix", [])
                prefix_str = prefix[0] if prefix else ""
                given_str = " ".join(given) if given else ""
                name = f"{prefix_str} {given_str} {family}".strip()

            # Extract specialty from qualification
            qualifications = resource.get("qualification", [])
            specialty = ""
            if qualifications:
                code = qualifications[0].get("code", {})
                coding = code.get("coding", [{}])
                if coding:
                    specialty = coding[0].get("display", "")

            # Extract NPI from identifier
            npi = ""
            for identifier in resource.get("identifier", []):
                system = identifier.get("system", "")
                if "npi" in system.lower() or "us-npi" in system.lower():
                    npi = identifier.get("value", "")
                    break

            providers.append(
                {
                    "name": name,
                    "specialty": specialty,
                    "npi": npi,
                    "active": resource.get("active", True),
                    "fhir_id": resource.get("id", ""),
                }
            )
            references.append(f"Practitioner/{resource.get('id', '')}")

        return ToolOutput(
            tool_name=self.name,
            success=True,
            data={"providers": providers},
            source_references=references,
        )
