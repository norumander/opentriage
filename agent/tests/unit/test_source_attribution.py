"""Tests for the updated source attribution check in llm_judge."""

from __future__ import annotations

from src.verification.llm_judge import check_source_attribution


class TestCheckSourceAttribution:
    """check_source_attribution verifies Data Sources section presence."""

    def test_passes_when_data_sources_section_present(self) -> None:
        response = (
            "## Triage Assessment\nPatient presents with chest pain.\n\n"
            "## Data Sources\n- Patient demographics\n- Active conditions"
        )
        issues = check_source_attribution(response, ["Condition/cond-001"])
        assert issues == []

    def test_flags_missing_data_sources_section(self) -> None:
        response = "A" * 201  # Long response with no Data Sources section
        issues = check_source_attribution(response, ["Condition/cond-001"])
        assert len(issues) == 1
        assert "Data Sources section" in issues[0]

    def test_skips_check_for_short_responses(self) -> None:
        response = "Brief response."
        issues = check_source_attribution(response, ["Condition/cond-001"])
        assert issues == []

    def test_flags_no_references_available(self) -> None:
        response = "A" * 101  # Long enough to trigger the no-refs check
        issues = check_source_attribution(response, [])
        assert len(issues) == 1
        assert "no source references" in issues[0]

    def test_passes_empty_refs_short_response(self) -> None:
        issues = check_source_attribution("Short.", [])
        assert issues == []

    def test_no_longer_checks_for_literal_fhir_ids(self) -> None:
        """The old check looked for FHIR IDs as substrings. The new check
        only requires a Data Sources section heading."""
        response = (
            "## Triage Assessment\nSome clinical text without any FHIR IDs.\n\n"
            "## Data Sources\n- Patient demographics"
        )
        issues = check_source_attribution(response, ["Condition/cond-001", "Patient/p-001"])
        assert issues == []
