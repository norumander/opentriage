"""Tests for deterministic (inline) verification checks."""

from __future__ import annotations

from typing import Any

from src.agent.nodes.verify_inline import verify_inline
from src.agent.state import VerificationSeverity
from src.verification.inline import (
    check_allergy_contraindications,
    check_drug_interactions_safety,
)


class TestDrugInteractionsSafety:
    """Test hard-block detection for known major drug interactions."""

    def test_detects_warfarin_aspirin(self) -> None:
        medications = [
            {"name": "Warfarin", "rxnorm_code": "11289"},
            {"name": "Aspirin", "rxnorm_code": "1191"},
        ]
        findings = check_drug_interactions_safety(medications)
        assert len(findings) == 1
        assert findings[0].severity == VerificationSeverity.HARD_BLOCK
        assert "Warfarin" in findings[0].message
        assert "Aspirin" in findings[0].message

    def test_detects_warfarin_ibuprofen(self) -> None:
        medications = [
            {"name": "Warfarin", "rxnorm_code": "11289"},
            {"name": "Ibuprofen", "rxnorm_code": "4917"},
        ]
        findings = check_drug_interactions_safety(medications)
        assert len(findings) == 1
        assert findings[0].severity == VerificationSeverity.HARD_BLOCK

    def test_detects_maoi_ssri(self) -> None:
        medications = [
            {"name": "Phenelzine (MAOI)", "rxnorm_code": "32968"},
            {"name": "Fluoxetine (SSRI)", "rxnorm_code": "4337"},
        ]
        findings = check_drug_interactions_safety(medications)
        assert len(findings) == 1
        assert "serotonin" in findings[0].message.lower()

    def test_no_interaction_for_safe_combo(self) -> None:
        medications = [
            {"name": "Metformin", "rxnorm_code": "860975"},
            {"name": "Lisinopril", "rxnorm_code": "314076"},
        ]
        findings = check_drug_interactions_safety(medications)
        assert len(findings) == 0

    def test_empty_medication_list(self) -> None:
        findings = check_drug_interactions_safety([])
        assert len(findings) == 0

    def test_single_medication(self) -> None:
        medications = [{"name": "Warfarin", "rxnorm_code": "11289"}]
        findings = check_drug_interactions_safety(medications)
        assert len(findings) == 0

    def test_medications_without_rxnorm(self) -> None:
        medications = [
            {"name": "Unknown Med", "rxnorm_code": None},
            {"name": "Another Med"},
        ]
        findings = check_drug_interactions_safety(medications)
        assert len(findings) == 0

    def test_multiple_interactions_detected(self) -> None:
        medications = [
            {"name": "Warfarin", "rxnorm_code": "11289"},
            {"name": "Aspirin", "rxnorm_code": "1191"},
            {"name": "Ibuprofen", "rxnorm_code": "4917"},
        ]
        findings = check_drug_interactions_safety(medications)
        assert len(findings) == 2
        assert all(f.severity == VerificationSeverity.HARD_BLOCK for f in findings)


class TestAllergyContraindications:
    """Test allergy-medication cross-reference checking."""

    def test_detects_penicillin_allergy_with_amoxicillin(self) -> None:
        medications = [{"name": "Amoxicillin (penicillin-type)", "rxnorm_code": "123"}]
        allergies = [{"substance": "Penicillin", "severity": "high"}]
        findings = check_allergy_contraindications(medications, allergies)
        assert len(findings) == 1
        assert findings[0].severity == VerificationSeverity.HARD_BLOCK
        assert "penicillin" in findings[0].message.lower()

    def test_no_allergy_conflict(self) -> None:
        medications = [{"name": "Metformin", "rxnorm_code": "860975"}]
        allergies = [{"substance": "Penicillin", "severity": "high"}]
        findings = check_allergy_contraindications(medications, allergies)
        assert len(findings) == 0

    def test_empty_allergies(self) -> None:
        medications = [{"name": "Metformin", "rxnorm_code": "860975"}]
        findings = check_allergy_contraindications(medications, [])
        assert len(findings) == 0

    def test_empty_medications(self) -> None:
        allergies = [{"substance": "Penicillin", "severity": "high"}]
        findings = check_allergy_contraindications([], allergies)
        assert len(findings) == 0

    def test_case_insensitive_matching(self) -> None:
        medications = [{"name": "PENICILLIN VK", "rxnorm_code": "456"}]
        allergies = [{"substance": "penicillin", "severity": "high"}]
        findings = check_allergy_contraindications(medications, allergies)
        assert len(findings) == 1

    def test_word_boundary_prevents_partial_match(self) -> None:
        """'penicillin' allergy should NOT match 'penicillinase'."""
        medications = [{"name": "Penicillinase-resistant antibiotic", "rxnorm_code": "789"}]
        allergies = [{"substance": "Penicillin", "severity": "high"}]
        findings = check_allergy_contraindications(medications, allergies)
        assert len(findings) == 0


def _make_tool_results(
    medications: list[dict[str, Any]] | None = None,
    allergies: list[dict[str, Any]] | None = None,
    drug_interactions: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Build realistic tool_results for the verify_inline node."""
    results: list[dict[str, Any]] = []
    results.append(
        {
            "tool_name": "patient_summary",
            "success": True,
            "data": {
                "demographics": {"name": "Test Patient", "dob": "1978-06-15"},
                "conditions": [],
                "allergies": allergies or [],
            },
            "source_references": ["Patient/test-uuid"],
        }
    )
    if medications is not None:
        results.append(
            {
                "tool_name": "medications",
                "success": True,
                "data": {"medications": medications},
                "source_references": [],
            }
        )
    if drug_interactions is not None:
        results.append(
            {
                "tool_name": "drug_interactions",
                "success": True,
                "data": drug_interactions,
                "source_references": ["rxnorm"],
            }
        )
    return results


class TestVerifyInlineNode:
    """Node-level tests with realistic tool_results."""

    def test_no_issues_passes(self) -> None:
        """Clean tool results produce no findings."""
        state: dict[str, Any] = {
            "tool_results": _make_tool_results(
                medications=[
                    {"name": "Metformin", "rxnorm_code": "860975"},
                    {"name": "Lisinopril", "rxnorm_code": "314076"},
                ],
            ),
        }
        result = verify_inline(state)
        assert result["has_hard_block"] is False
        assert len(result["verification_findings"]) == 0

    def test_api_drug_interaction_hard_block(self) -> None:
        """Major interaction from API tool triggers hard block."""
        state: dict[str, Any] = {
            "tool_results": _make_tool_results(
                medications=[],
                drug_interactions={
                    "has_major_interaction": True,
                    "interactions": [
                        {
                            "drug_a": "Warfarin",
                            "drug_b": "Aspirin",
                            "severity": "major",
                            "description": "Increased bleeding risk",
                        }
                    ],
                },
            ),
        }
        result = verify_inline(state)
        assert result["has_hard_block"] is True
        assert result["blocked"] is True
        assert "Warfarin" in result["block_reason"]

    def test_hardcoded_safety_net_catches_known_pair(self) -> None:
        """Hardcoded RxNorm pairs trigger even without API interaction data."""
        state: dict[str, Any] = {
            "tool_results": _make_tool_results(
                medications=[
                    {"name": "Warfarin", "rxnorm_code": "11289"},
                    {"name": "Aspirin", "rxnorm_code": "1191"},
                ],
            ),
        }
        result = verify_inline(state)
        assert result["has_hard_block"] is True
        assert any(
            f.check_name == "known_major_interaction" for f in result["verification_findings"]
        )

    def test_allergy_contraindication_detected(self) -> None:
        """Allergy cross-reference triggers hard block."""
        state: dict[str, Any] = {
            "tool_results": _make_tool_results(
                medications=[
                    {"name": "Amoxicillin (penicillin-type)", "rxnorm_code": "123"},
                ],
                allergies=[{"substance": "Penicillin", "severity": "high"}],
            ),
        }
        result = verify_inline(state)
        assert result["has_hard_block"] is True
        assert any(
            f.check_name == "allergy_contraindication" for f in result["verification_findings"]
        )

    def test_all_three_layers_combined(self) -> None:
        """Multiple findings from all three check layers."""
        state: dict[str, Any] = {
            "tool_results": _make_tool_results(
                medications=[
                    {"name": "Warfarin", "rxnorm_code": "11289"},
                    {"name": "Aspirin penicillin combo", "rxnorm_code": "1191"},
                ],
                allergies=[{"substance": "penicillin", "severity": "high"}],
                drug_interactions={
                    "has_major_interaction": True,
                    "interactions": [
                        {
                            "drug_a": "Warfarin",
                            "drug_b": "Aspirin",
                            "severity": "major",
                            "description": "Bleeding risk",
                        }
                    ],
                },
            ),
        }
        result = verify_inline(state)
        assert result["has_hard_block"] is True
        check_names = {f.check_name for f in result["verification_findings"]}
        assert "drug_interaction_major" in check_names
        assert "known_major_interaction" in check_names
        assert "allergy_contraindication" in check_names

    def test_empty_tool_results(self) -> None:
        """No tool results produces no findings."""
        result = verify_inline({"tool_results": []})
        assert result["has_hard_block"] is False
        assert len(result["verification_findings"]) == 0
