"""Tests for deterministic (inline) verification checks."""

from __future__ import annotations

from typing import Any

import pytest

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
