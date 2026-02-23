"""Tests for AgentState creation and validation."""

from __future__ import annotations

from src.agent.state import (
    AgentState,
    QueryClassification,
    VerificationFinding,
    VerificationSeverity,
)


class TestAgentState:
    """Test AgentState dataclass behavior."""

    def test_default_state_has_empty_fields(self) -> None:
        state = AgentState()
        assert state.query == ""
        assert state.patient_id == ""
        assert state.sanitized is False
        assert state.injection_detected is False
        assert state.classification == QueryClassification.GENERAL
        assert state.tool_results == []
        assert state.verification_findings == []
        assert state.confidence == 0.0
        assert state.blocked is False

    def test_state_with_query_and_patient(self) -> None:
        state = AgentState(query="chest pain", patient_id="abc-123")
        assert state.query == "chest pain"
        assert state.patient_id == "abc-123"

    def test_mutable_lists_are_independent(self) -> None:
        """Each state instance should have its own list instances."""
        state_a = AgentState()
        state_b = AgentState()
        state_a.tool_results.append({"tool": "test"})
        assert len(state_b.tool_results) == 0

    def test_classification_enum_values(self) -> None:
        assert QueryClassification.SYMPTOM == "SYMPTOM"
        assert QueryClassification.MEDICATION == "MEDICATION"
        assert QueryClassification.GENERAL == "GENERAL"
        assert QueryClassification.OUT_OF_SCOPE == "OUT_OF_SCOPE"
        assert QueryClassification.UNSAFE == "UNSAFE"

    def test_verification_severity_ordering(self) -> None:
        assert VerificationSeverity.HARD_BLOCK == "HARD_BLOCK"
        assert VerificationSeverity.SOFT_FLAG == "SOFT_FLAG"
        assert VerificationSeverity.INFO == "INFO"


class TestVerificationFinding:
    """Test VerificationFinding Pydantic model."""

    def test_create_hard_block_finding(self) -> None:
        finding = VerificationFinding(
            severity=VerificationSeverity.HARD_BLOCK,
            check_name="drug_interaction",
            message="Warfarin + Aspirin interaction detected",
            source="inline",
        )
        assert finding.severity == VerificationSeverity.HARD_BLOCK
        assert finding.check_name == "drug_interaction"
        assert "Warfarin" in finding.message
        assert finding.details == {}

    def test_finding_with_details(self) -> None:
        finding = VerificationFinding(
            severity=VerificationSeverity.SOFT_FLAG,
            check_name="hallucination",
            message="Unverified claim detected",
            details={"claim": "Patient has diabetes", "source": None},
            source="llm_judge",
        )
        assert finding.details["claim"] == "Patient has diabetes"
        assert finding.source == "llm_judge"

    def test_finding_serialization(self) -> None:
        finding = VerificationFinding(
            severity=VerificationSeverity.INFO,
            check_name="completeness",
            message="Missing vitals data",
            source="llm_judge",
        )
        data = finding.model_dump()
        assert data["severity"] == "INFO"
        assert data["check_name"] == "completeness"
