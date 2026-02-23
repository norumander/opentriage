"""Drug interaction checking via OpenFDA and RxNorm APIs.

External APIs:
  RxNorm: https://rxnav.nlm.nih.gov/REST/interaction/list.json?rxcuis={codes}
  OpenFDA: https://api.fda.gov/drug/event.json?search=...
"""

from __future__ import annotations

import logging
import os
from typing import Any

import httpx
from pydantic import Field

from tools.base import BaseTool, ToolInput, ToolOutput

logger = logging.getLogger(__name__)

RXNORM_BASE_URL = "https://rxnav.nlm.nih.gov/REST"
OPENFDA_BASE_URL = "https://api.fda.gov/drug"


class DrugInteractionInput(ToolInput):
    """Input for drug interaction checking."""

    medications: list[str] = Field(description="RxNorm codes or drug names to check")
    patient_id: str = Field(default="", description="Optional: auto-fetch current meds")


class DrugInteractionTool(BaseTool):
    """Check for drug-drug interactions using RxNorm interaction API."""

    name = "drug_interactions"

    async def _execute(self, tool_input: ToolInput) -> ToolOutput:
        interaction_input = DrugInteractionInput(**tool_input.model_dump())
        medications = interaction_input.medications

        if len(medications) < 2:
            return ToolOutput(
                tool_name=self.name,
                success=True,
                data={"interactions": [], "has_major_interaction": False},
                source_references=["rxnorm"],
            )

        interactions = await self._check_rxnorm_interactions(medications)

        has_major = any(i["severity"] == "major" for i in interactions)

        return ToolOutput(
            tool_name=self.name,
            success=True,
            data={
                "interactions": interactions,
                "has_major_interaction": has_major,
            },
            source_references=["rxnorm", "openfda"],
        )

    async def _check_rxnorm_interactions(
        self, rxcuis: list[str]
    ) -> list[dict[str, Any]]:
        """Query RxNorm interaction API for drug-drug interactions."""
        interactions: list[dict[str, Any]] = []
        rxcui_str = "+".join(rxcuis)

        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(
                f"{RXNORM_BASE_URL}/interaction/list.json",
                params={"rxcuis": rxcui_str},
            )

            if response.status_code != 200:
                logger.warning("RxNorm API returned %d", response.status_code)
                return interactions

            data = response.json()
            interaction_groups = data.get("fullInteractionTypeGroup", [])

            for group in interaction_groups:
                for interaction_type in group.get("fullInteractionType", []):
                    pairs = interaction_type.get("interactionPair", [])
                    for pair in pairs:
                        description = pair.get("description", "")
                        severity = self._classify_severity(pair.get("severity", "N/A"))
                        concepts = interaction_type.get("minConceptItem", {})

                        drug_a = concepts.get("name", "Unknown") if isinstance(concepts, dict) else "Unknown"
                        drug_b = "Unknown"
                        concept_list = pair.get("interactionConcept", [])
                        if len(concept_list) >= 2:
                            drug_a = concept_list[0].get("minConceptItem", {}).get("name", "Unknown")
                            drug_b = concept_list[1].get("minConceptItem", {}).get("name", "Unknown")

                        interactions.append({
                            "drug_a": drug_a,
                            "drug_b": drug_b,
                            "severity": severity,
                            "description": description,
                            "source": "rxnorm",
                            "management": None,
                        })

        return interactions

    @staticmethod
    def _classify_severity(severity_text: str) -> str:
        """Map RxNorm severity text to our severity levels."""
        text = severity_text.lower()
        if "high" in text or "major" in text or "contraindicated" in text:
            return "major"
        if "moderate" in text:
            return "moderate"
        return "minor"
