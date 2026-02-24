"""PHI leakage audit tests.

Verifies that PHI is properly tokenized before LLM calls and only
re-hydrated in the final response.
"""

from __future__ import annotations

import re
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

from src.agent.nodes.deidentify import deidentify
from src.agent.nodes.rehydrate import rehydrate
from src.phi.tokenizer import rehydrate_phi, tokenize_phi

# PHI patterns that should NOT appear in LLM prompts
PHI_PATTERNS = [
    re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),  # SSN
    re.compile(r"\b(?:MRN|mrn)[:\s#]*\d{6,10}\b"),  # MRN
    re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"),  # Email
]


class TestDeidentifyNode:
    """Test that deidentify properly strips PHI from queries."""

    def test_ssn_removed(self) -> None:
        """SSN is replaced with PHI token."""
        state: dict[str, Any] = {"query": "My SSN is 123-45-6789 and I have pain"}
        result = deidentify(state)
        assert "123-45-6789" not in result["deidentified_query"]
        assert "[PHI:" in result["deidentified_query"]

    def test_date_removed(self) -> None:
        """Date patterns are replaced with PHI tokens."""
        state: dict[str, Any] = {"query": "Born on 1985-03-15, having chest pain"}
        result = deidentify(state)
        assert "1985-03-15" not in result["deidentified_query"]

    def test_phi_map_populated(self) -> None:
        """PHI map contains the original values."""
        state: dict[str, Any] = {"query": "Patient SSN 123-45-6789"}
        result = deidentify(state)
        phi_map = result["phi_map"]
        assert len(phi_map) > 0
        # At least one value should be the SSN
        assert any("123-45-6789" in v for v in phi_map.values())

    def test_no_phi_passthrough(self) -> None:
        """Query with no PHI passes through unchanged."""
        state: dict[str, Any] = {"query": "I have a headache and nausea"}
        result = deidentify(state)
        assert result["deidentified_query"] == "I have a headache and nausea"
        assert result["phi_map"] == {}


class TestRehydrateNode:
    """Test that rehydrate correctly restores PHI only in final output."""

    def test_tokens_replaced_with_originals(self) -> None:
        """PHI tokens in tool results are replaced with original values."""
        phi_map = {"[PHI:abcd1234]": "John Smith", "[PHI:efgh5678]": "1985-03-15"}
        state: dict[str, Any] = {
            "phi_map": phi_map,
            "tool_results": [
                {
                    "tool_name": "patient_summary",
                    "success": True,
                    "data": {"name": "[PHI:abcd1234]", "dob": "[PHI:efgh5678]"},
                    "source_references": [],
                }
            ],
        }
        result = rehydrate(state)
        tool_results = result["tool_results"]
        # Verify the original values are restored
        assert "John Smith" in str(tool_results)
        assert "1985-03-15" in str(tool_results)

    def test_empty_phi_map_noop(self) -> None:
        """With empty phi_map, tool results pass through unchanged."""
        state: dict[str, Any] = {
            "phi_map": {},
            "tool_results": [
                {
                    "tool_name": "test",
                    "success": True,
                    "data": {"info": "no phi here"},
                    "source_references": [],
                }
            ],
        }
        result = rehydrate(state)
        assert result["tool_results"][0]["data"]["info"] == "no phi here"


class TestPhiTokenizationRoundTrip:
    """Test PHI tokenization and rehydration round-trip integrity."""

    def test_round_trip(self) -> None:
        """Tokenize then rehydrate returns original text."""
        original = "Patient John Smith, DOB 1985-03-15, SSN 123-45-6789"
        deidentified, phi_map = tokenize_phi(original)

        # No raw PHI in deidentified text
        assert "John Smith" not in deidentified
        assert "123-45-6789" not in deidentified
        assert "1985-03-15" not in deidentified

        # Rehydrate restores original
        restored = rehydrate_phi(deidentified, phi_map)
        assert "John Smith" in restored
        assert "123-45-6789" in restored

    def test_no_phi_in_deidentified(self) -> None:
        """Deidentified text contains no PHI patterns."""
        text = "Patient email: john@test.com, SSN 111-22-3333, MRN#12345678"
        deidentified, _ = tokenize_phi(text)

        for pattern in PHI_PATTERNS:
            assert not pattern.search(deidentified), (
                f"PHI pattern {pattern.pattern} found in deidentified text"
            )


class TestLlmCallPhiAudit:
    """Verify that LLM calls don't receive raw PHI."""

    async def test_verify_llm_receives_deidentified_query(self) -> None:
        """verify_llm node receives deidentified_query, not raw query."""
        from src.agent.nodes.verify_llm import verify_llm

        captured_messages: list[Any] = []

        mock_response = AsyncMock()
        mock_response.content = '{"confidence": 0.85, "flags": []}'
        mock_response.response_metadata = {}

        async def capture_invoke(messages: Any, **kwargs: Any) -> AsyncMock:
            captured_messages.extend(messages)
            return mock_response

        mock_instance = MagicMock()
        mock_instance.ainvoke = AsyncMock(side_effect=capture_invoke)
        mock_cls = MagicMock(return_value=mock_instance)

        state: dict[str, Any] = {
            "deidentified_query": "Patient [PHI:abc123] has chest pain",
            "tool_results": [],
            "verification_findings": [],
        }

        with patch("src.agent.nodes.verify_llm.ChatAnthropic", mock_cls):
            await verify_llm(state)

        # Check that the LLM received deidentified query, not raw PHI
        all_content = " ".join(str(m.content) for m in captured_messages)
        assert "[PHI:abc123]" in all_content
        # Raw PHI should never appear (we only passed deidentified)
        assert "John Smith" not in all_content

    async def test_synthesize_receives_deidentified_query(self) -> None:
        """synthesize node receives deidentified_query, not raw query."""
        from src.agent.nodes.synthesize import synthesize

        captured_messages: list[Any] = []

        mock_response = AsyncMock()
        mock_response.content = "## Triage Assessment\nDecision support only."
        mock_response.response_metadata = {}

        async def capture_invoke(messages: Any, **kwargs: Any) -> AsyncMock:
            captured_messages.extend(messages)
            return mock_response

        mock_instance = MagicMock()
        mock_instance.ainvoke = AsyncMock(side_effect=capture_invoke)
        mock_cls = MagicMock(return_value=mock_instance)

        state: dict[str, Any] = {
            "blocked": False,
            "classification": "SYMPTOM",
            "tool_results": [],
            "confidence": 0.85,
            "deidentified_query": "Patient [PHI:def456] reports pain",
            "verification_findings": [],
        }

        with patch("src.agent.nodes.synthesize.ChatAnthropic", mock_cls):
            await synthesize(state)

        all_content = " ".join(str(m.content) for m in captured_messages)
        assert "[PHI:def456]" in all_content
