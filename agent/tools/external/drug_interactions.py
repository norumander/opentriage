"""Drug interaction checking via RxNorm and OpenFDA drug label APIs.

External APIs:
  RxNorm: https://rxnav.nlm.nih.gov/REST/interaction/list.json?rxcuis={codes}
  OpenFDA: https://api.fda.gov/drug/label.json?search=openfda.rxcui:{code}
"""

from __future__ import annotations

import logging
import os
from typing import Any

import httpx
from pydantic import Field

from tools.base import BaseTool, ToolInput, ToolOutput

_USE_MOCK = os.getenv("USE_MOCK_FHIR", "false").lower() == "true"

logger = logging.getLogger(__name__)

RXNORM_BASE_URL = "https://rxnav.nlm.nih.gov/REST"
OPENFDA_LABEL_URL = "https://api.fda.gov/drug/label.json"

# Keywords in OpenFDA label text that indicate serious contraindications
SERIOUS_LABEL_KEYWORDS = frozenset(
    {
        "contraindicated",
        "do not use",
        "life-threatening",
        "fatal",
        "serotonin syndrome",
        "serious",
    }
)


class DrugInteractionInput(ToolInput):
    """Input for drug interaction checking."""

    medications: list[str] = Field(description="RxNorm codes or drug names to check")
    patient_id: str = Field(default="", description="Optional: auto-fetch current meds")


class DrugInteractionTool(BaseTool):
    """Check for drug-drug interactions using RxNorm + OpenFDA label APIs."""

    name = "drug_interactions"

    async def _execute(self, tool_input: ToolInput) -> ToolOutput:
        interaction_input = DrugInteractionInput(**tool_input.model_dump())
        medications = interaction_input.medications

        if len(medications) < 2:
            return ToolOutput(
                tool_name=self.name,
                success=True,
                data={
                    "interactions": [],
                    "label_warnings": [],
                    "has_major_interaction": False,
                },
                source_references=["rxnorm"],
            )

        if _USE_MOCK:
            return self._mock_execute(medications)

        interactions = await self._check_rxnorm_interactions(medications)
        label_warnings = await self._query_openfda_labels(medications)

        has_major = any(i["severity"] == "major" for i in interactions)

        return ToolOutput(
            tool_name=self.name,
            success=True,
            data={
                "interactions": interactions,
                "label_warnings": label_warnings,
                "has_major_interaction": has_major,
            },
            source_references=["rxnorm", "openfda"],
        )

    @staticmethod
    def _mock_execute(medications: list[str]) -> ToolOutput:
        """Return pre-built mock interactions (no network calls)."""
        from tools.mocks.external_responses import MOCK_RXNORM_INTERACTION_MINOR

        interactions: list[dict[str, Any]] = []
        for group in MOCK_RXNORM_INTERACTION_MINOR.get("fullInteractionTypeGroup", []):
            for itype in group.get("fullInteractionType", []):
                for pair in itype.get("interactionPair", []):
                    concepts = pair.get("interactionConcept", [])
                    drug_a = concepts[0]["minConceptItem"]["name"] if concepts else "Unknown"
                    drug_b = (
                        concepts[1]["minConceptItem"]["name"] if len(concepts) >= 2 else "Unknown"
                    )
                    interactions.append(
                        {
                            "drug_a": drug_a,
                            "drug_b": drug_b,
                            "severity": "moderate",
                            "description": pair.get("description", ""),
                            "source": "rxnorm",
                            "management": None,
                        }
                    )

        return ToolOutput(
            tool_name="drug_interactions",
            success=True,
            data={
                "interactions": interactions,
                "label_warnings": [],
                "has_major_interaction": False,
            },
            source_references=["rxnorm-mock", "openfda-mock"],
        )

    async def _check_rxnorm_interactions(self, rxcuis: list[str]) -> list[dict[str, Any]]:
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

                        drug_a = (
                            concepts.get("name", "Unknown")
                            if isinstance(concepts, dict)
                            else "Unknown"
                        )
                        drug_b = "Unknown"
                        concept_list = pair.get("interactionConcept", [])
                        if len(concept_list) >= 2:
                            drug_a = (
                                concept_list[0].get("minConceptItem", {}).get("name", "Unknown")
                            )
                            drug_b = (
                                concept_list[1].get("minConceptItem", {}).get("name", "Unknown")
                            )

                        interactions.append(
                            {
                                "drug_a": drug_a,
                                "drug_b": drug_b,
                                "severity": severity,
                                "description": description,
                                "source": "rxnorm",
                                "management": None,
                            }
                        )

        return interactions

    async def _query_openfda_labels(self, rxcui_codes: list[str]) -> list[dict[str, Any]]:
        """Query OpenFDA drug label API for interaction/warning text.

        Fetches drug labels by RxNorm code and extracts drug_interactions
        and warnings sections.

        Args:
            rxcui_codes: List of RxNorm codes to query.

        Returns:
            List of label warning dicts with drug, section, text, source.
        """
        warnings: list[dict[str, Any]] = []
        api_key = os.getenv("OPENFDA_API_KEY", "")

        async with httpx.AsyncClient(timeout=15.0) as client:
            for code in rxcui_codes:
                try:
                    params: dict[str, str] = {
                        "search": f"openfda.rxcui:{code}",
                        "limit": "1",
                    }
                    if api_key:
                        params["api_key"] = api_key

                    response = await client.get(OPENFDA_LABEL_URL, params=params)

                    if response.status_code != 200:
                        continue

                    data = response.json()
                    results = data.get("results", [])
                    if not results:
                        continue

                    label = results[0]
                    drug_name = code  # fallback
                    openfda = label.get("openfda", {})
                    brand_names = openfda.get("brand_name", [])
                    if brand_names:
                        drug_name = brand_names[0]

                    # Extract drug_interactions section
                    for text in label.get("drug_interactions", []):
                        warnings.append(
                            {
                                "drug": drug_name,
                                "section": "drug_interactions",
                                "text": _truncate(text, 500),
                                "source": "openfda",
                                "has_serious_keyword": _has_serious_keyword(text),
                            }
                        )

                    # Extract warnings section
                    for text in label.get("warnings", []):
                        warnings.append(
                            {
                                "drug": drug_name,
                                "section": "warnings",
                                "text": _truncate(text, 500),
                                "source": "openfda",
                                "has_serious_keyword": _has_serious_keyword(text),
                            }
                        )

                except httpx.HTTPError:
                    logger.warning("OpenFDA request failed for RxCUI %s", code)
                    continue

        return warnings

    @staticmethod
    def _classify_severity(severity_text: str) -> str:
        """Map RxNorm severity text to our severity levels."""
        text = severity_text.lower()
        if "high" in text or "major" in text or "contraindicated" in text:
            return "major"
        if "moderate" in text:
            return "moderate"
        return "minor"


def _truncate(text: str, max_length: int) -> str:
    """Truncate text to max_length, adding ellipsis if truncated."""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."


def _has_serious_keyword(text: str) -> bool:
    """Check if label text contains keywords indicating serious risk."""
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in SERIOUS_LABEL_KEYWORDS)
