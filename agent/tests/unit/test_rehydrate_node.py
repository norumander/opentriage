"""Tests for the rehydrate graph node, including the error path."""

from __future__ import annotations

import os
from typing import Any
from unittest.mock import patch

from src.agent.nodes.rehydrate import rehydrate


class TestRehydrateNode:
    """Test the rehydrate graph node function."""

    def setup_method(self) -> None:
        os.environ["PHI_TOKENIZATION_SECRET"] = "test-secret-for-unit-tests"

    def test_no_phi_map_returns_results_unchanged(self) -> None:
        tool_results = [{"tool_name": "patient_summary", "success": True, "data": {}}]
        result = rehydrate({"phi_map": {}, "tool_results": tool_results})
        assert result["tool_results"] == tool_results

    def test_missing_phi_map_returns_results_unchanged(self) -> None:
        tool_results = [{"tool_name": "patient_summary", "success": True, "data": {}}]
        result = rehydrate({"tool_results": tool_results})
        assert result["tool_results"] == tool_results

    def test_rehydrates_tokens_in_tool_results(self) -> None:
        phi_map = {"[PHI:abc12345]": "John Smith"}
        tool_results = [
            {
                "tool_name": "patient_summary",
                "success": True,
                "data": {"name": "[PHI:abc12345]"},
            }
        ]
        result = rehydrate({"phi_map": phi_map, "tool_results": tool_results})
        assert result["tool_results"][0]["data"]["name"] == "John Smith"

    def test_json_decode_error_blocks_response(self) -> None:
        """When rehydration produces invalid JSON, the node blocks the response."""
        phi_map = {"[PHI:abc12345]": 'value with "bad quotes'}
        tool_results = [
            {
                "tool_name": "patient_summary",
                "success": True,
                "data": {"name": "[PHI:abc12345]"},
            }
        ]
        # Force a JSONDecodeError by patching rehydrate_phi to return broken JSON
        with patch(
            "src.agent.nodes.rehydrate.rehydrate_phi",
            return_value='[{"data": {"name": "broken json',
        ):
            result = rehydrate({"phi_map": phi_map, "tool_results": tool_results})

        assert result["blocked"] is True
        assert "re-hydration failed" in result["block_reason"]
        assert result["tool_results"] == []

    def test_empty_tool_results(self) -> None:
        result = rehydrate({"phi_map": {"[PHI:x]": "y"}, "tool_results": []})
        assert result["tool_results"] == []
