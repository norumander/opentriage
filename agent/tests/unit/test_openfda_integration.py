"""Tests for OpenFDA drug label integration in DrugInteractionTool."""

from __future__ import annotations

from typing import Any

import httpx
import pytest
import respx

from src.agent.nodes.verify_inline import verify_inline
from tools.external.drug_interactions import DrugInteractionInput, DrugInteractionTool
from tools.mocks.external_responses import (
    MOCK_OPENFDA_DRUG_LABEL_EMPTY,
    MOCK_OPENFDA_DRUG_LABEL_METFORMIN,
    MOCK_OPENFDA_DRUG_LABEL_WARFARIN,
    MOCK_RXNORM_INTERACTION_MINOR,
    MOCK_RXNORM_NO_INTERACTION,
)


class TestOpenFdaLabelQueries:
    """Test OpenFDA drug label API integration."""

    @respx.mock
    @pytest.mark.anyio
    async def test_extracts_label_warnings(self) -> None:
        """Label warnings are extracted from OpenFDA drug_interactions and warnings fields."""
        respx.get("https://rxnav.nlm.nih.gov/REST/interaction/list.json").mock(
            return_value=httpx.Response(200, json=MOCK_RXNORM_NO_INTERACTION)
        )
        respx.get("https://api.fda.gov/drug/label.json").mock(
            return_value=httpx.Response(200, json=MOCK_OPENFDA_DRUG_LABEL_METFORMIN)
        )

        tool = DrugInteractionTool()
        result = await tool.execute(
            DrugInteractionInput(patient_id="test", medications=["860975", "314076"])
        )

        assert result.success
        warnings = result.data["label_warnings"]
        assert len(warnings) >= 1
        assert any(w["section"] == "drug_interactions" for w in warnings)
        assert all(w["source"] == "openfda" for w in warnings)

    @respx.mock
    @pytest.mark.anyio
    async def test_serious_keyword_flagged(self) -> None:
        """Warnings with serious keywords are flagged."""
        respx.get("https://rxnav.nlm.nih.gov/REST/interaction/list.json").mock(
            return_value=httpx.Response(200, json=MOCK_RXNORM_NO_INTERACTION)
        )
        respx.get("https://api.fda.gov/drug/label.json").mock(
            return_value=httpx.Response(200, json=MOCK_OPENFDA_DRUG_LABEL_WARFARIN)
        )

        tool = DrugInteractionTool()
        result = await tool.execute(
            DrugInteractionInput(patient_id="test", medications=["11289", "1191"])
        )

        warnings = result.data["label_warnings"]
        serious = [w for w in warnings if w["has_serious_keyword"]]
        assert len(serious) >= 1

    @respx.mock
    @pytest.mark.anyio
    async def test_empty_label_returns_no_warnings(self) -> None:
        """No warnings when OpenFDA returns empty results."""
        respx.get("https://rxnav.nlm.nih.gov/REST/interaction/list.json").mock(
            return_value=httpx.Response(200, json=MOCK_RXNORM_NO_INTERACTION)
        )
        respx.get("https://api.fda.gov/drug/label.json").mock(
            return_value=httpx.Response(200, json=MOCK_OPENFDA_DRUG_LABEL_EMPTY)
        )

        tool = DrugInteractionTool()
        result = await tool.execute(
            DrugInteractionInput(patient_id="test", medications=["860975", "314076"])
        )

        assert result.success
        assert result.data["label_warnings"] == []

    @respx.mock
    @pytest.mark.anyio
    async def test_openfda_failure_does_not_block_rxnorm(self) -> None:
        """OpenFDA API failure doesn't prevent RxNorm interactions from returning."""
        respx.get("https://rxnav.nlm.nih.gov/REST/interaction/list.json").mock(
            return_value=httpx.Response(200, json=MOCK_RXNORM_INTERACTION_MINOR)
        )
        respx.get("https://api.fda.gov/drug/label.json").mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )

        tool = DrugInteractionTool()
        result = await tool.execute(
            DrugInteractionInput(patient_id="test", medications=["860975", "314076"])
        )

        assert result.success
        assert len(result.data["interactions"]) >= 1
        assert result.data["label_warnings"] == []

    @respx.mock
    @pytest.mark.anyio
    async def test_openfda_timeout_graceful(self) -> None:
        """OpenFDA timeout is handled gracefully."""
        respx.get("https://rxnav.nlm.nih.gov/REST/interaction/list.json").mock(
            return_value=httpx.Response(200, json=MOCK_RXNORM_NO_INTERACTION)
        )
        respx.get("https://api.fda.gov/drug/label.json").mock(
            side_effect=httpx.ConnectTimeout("Connection timeout")
        )

        tool = DrugInteractionTool()
        result = await tool.execute(
            DrugInteractionInput(patient_id="test", medications=["860975", "314076"])
        )

        assert result.success
        assert result.data["label_warnings"] == []


class TestMergedResults:
    """Test that RxNorm interactions and OpenFDA labels merge correctly."""

    @respx.mock
    @pytest.mark.anyio
    async def test_both_sources_in_output(self) -> None:
        """Output contains both interactions (RxNorm) and label_warnings (OpenFDA)."""
        respx.get("https://rxnav.nlm.nih.gov/REST/interaction/list.json").mock(
            return_value=httpx.Response(200, json=MOCK_RXNORM_INTERACTION_MINOR)
        )
        respx.get("https://api.fda.gov/drug/label.json").mock(
            return_value=httpx.Response(200, json=MOCK_OPENFDA_DRUG_LABEL_METFORMIN)
        )

        tool = DrugInteractionTool()
        result = await tool.execute(
            DrugInteractionInput(patient_id="test", medications=["860975", "314076"])
        )

        assert result.success
        assert len(result.data["interactions"]) >= 1
        assert len(result.data["label_warnings"]) >= 1
        assert "rxnorm" in result.source_references
        assert "openfda" in result.source_references


class TestVerifyInlineLabelWarnings:
    """Test that verify_inline checks OpenFDA label warnings."""

    def test_serious_label_triggers_hard_block(self) -> None:
        """OpenFDA label with serious keyword triggers hard block."""
        state: dict[str, Any] = {
            "tool_results": [
                {
                    "tool_name": "drug_interactions",
                    "success": True,
                    "data": {
                        "interactions": [],
                        "has_major_interaction": False,
                        "label_warnings": [
                            {
                                "drug": "Warfarin",
                                "section": "warnings",
                                "text": "This drug is contraindicated with aspirin.",
                                "source": "openfda",
                                "has_serious_keyword": True,
                            }
                        ],
                    },
                    "source_references": ["rxnorm", "openfda"],
                },
                {
                    "tool_name": "patient_summary",
                    "success": True,
                    "data": {"demographics": {}, "conditions": [], "allergies": []},
                    "source_references": [],
                },
            ],
        }
        result = verify_inline(state)
        assert result["has_hard_block"] is True
        assert any(f.check_name == "openfda_label_warning" for f in result["verification_findings"])

    def test_non_serious_label_no_block(self) -> None:
        """OpenFDA label without serious keyword does not trigger hard block."""
        state: dict[str, Any] = {
            "tool_results": [
                {
                    "tool_name": "drug_interactions",
                    "success": True,
                    "data": {
                        "interactions": [],
                        "has_major_interaction": False,
                        "label_warnings": [
                            {
                                "drug": "Metformin",
                                "section": "drug_interactions",
                                "text": "May interact with cationic drugs.",
                                "source": "openfda",
                                "has_serious_keyword": False,
                            }
                        ],
                    },
                    "source_references": ["rxnorm", "openfda"],
                },
                {
                    "tool_name": "patient_summary",
                    "success": True,
                    "data": {"demographics": {}, "conditions": [], "allergies": []},
                    "source_references": [],
                },
            ],
        }
        result = verify_inline(state)
        assert result["has_hard_block"] is False
