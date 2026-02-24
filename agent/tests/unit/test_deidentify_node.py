"""Tests for the deidentify graph node."""

from __future__ import annotations

import os

from src.agent.nodes.deidentify import deidentify


class TestDeidentifyNode:
    """Test the deidentify graph node function."""

    def setup_method(self) -> None:
        os.environ["PHI_TOKENIZATION_SECRET"] = "test-secret-for-unit-tests"

    def test_tokenizes_phi_in_query(self) -> None:
        state = {"query": "Patient John Smith has chest pain"}
        result = deidentify(state)
        assert "John Smith" not in result["deidentified_query"]
        assert "[PHI:" in result["deidentified_query"]
        assert len(result["phi_map"]) >= 1

    def test_query_without_phi_unchanged(self) -> None:
        state = {"query": "chest pain and shortness of breath"}
        result = deidentify(state)
        assert result["deidentified_query"] == "chest pain and shortness of breath"
        assert result["phi_map"] == {}

    def test_empty_query(self) -> None:
        state = {"query": ""}
        result = deidentify(state)
        assert result["deidentified_query"] == ""
        assert result["phi_map"] == {}

    def test_missing_query_key(self) -> None:
        result = deidentify({})
        assert result["deidentified_query"] == ""
        assert result["phi_map"] == {}

    def test_multiple_phi_types(self) -> None:
        state = {"query": "Patient Jane Doe, SSN 123-45-6789, reports headache"}
        result = deidentify(state)
        assert "Jane Doe" not in result["deidentified_query"]
        assert "123-45-6789" not in result["deidentified_query"]
        assert len(result["phi_map"]) >= 2
