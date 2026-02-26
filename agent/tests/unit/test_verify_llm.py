"""Tests for the verify_llm graph node — LLM judge + source attribution."""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.agent.state import VerificationSeverity


def _make_state(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "deidentified_query": "chest pain and shortness of breath",
        "tool_results": [
            {"tool_name": "patient_summary", "success": True, "data": {}},
        ],
        "verification_findings": [],
        "citations": [],
    }
    base.update(overrides)
    return base


def _mock_llm(confidence: float = 0.85, flags: list[dict[str, str]] | None = None) -> MagicMock:
    """Create a mock ChatAnthropic that returns a verification JSON response."""
    content = json.dumps({"confidence": confidence, "flags": flags or []})
    mock_response = AsyncMock()
    mock_response.content = content
    mock_response.response_metadata = {"usage": {"input_tokens": 100, "output_tokens": 50}}

    mock_instance = MagicMock()
    mock_instance.ainvoke = AsyncMock(return_value=mock_response)
    return MagicMock(return_value=mock_instance)


class TestVerifyLlmNode:
    """Tests for verify_llm node including source attribution."""

    @pytest.mark.asyncio
    async def test_returns_confidence_and_findings(self) -> None:
        with patch("src.agent.nodes.verify_llm.ChatAnthropic", _mock_llm(0.9)):
            from src.agent.nodes.verify_llm import verify_llm

            result = await verify_llm(_make_state())

        assert result["confidence"] == 0.9
        assert isinstance(result["verification_findings"], list)

    @pytest.mark.asyncio
    async def test_attribution_check_runs_on_citations(self) -> None:
        """When citations are empty and query is long, attribution flag is raised."""
        state = _make_state(
            citations=[],
            deidentified_query="a" * 150,  # > 100 chars triggers flag
        )
        with patch("src.agent.nodes.verify_llm.ChatAnthropic", _mock_llm(0.85)):
            from src.agent.nodes.verify_llm import verify_llm

            result = await verify_llm(state)

        attribution_findings = [
            f for f in result["verification_findings"] if f.check_name == "source_attribution"
        ]
        assert len(attribution_findings) == 1
        assert attribution_findings[0].severity == VerificationSeverity.SOFT_FLAG

    @pytest.mark.asyncio
    async def test_no_attribution_flag_with_citations(self) -> None:
        """When citations are present, no attribution flag for short queries."""
        state = _make_state(
            citations=["Patient/abc-123", "Condition/cond-001"],
            deidentified_query="headache",
        )
        with patch("src.agent.nodes.verify_llm.ChatAnthropic", _mock_llm(0.85)):
            from src.agent.nodes.verify_llm import verify_llm

            result = await verify_llm(state)

        attribution_findings = [
            f for f in result["verification_findings"] if f.check_name == "source_attribution"
        ]
        assert len(attribution_findings) == 0

    @pytest.mark.asyncio
    async def test_llm_flags_propagated(self) -> None:
        """LLM judge flags are converted to VerificationFindings."""
        flags = [{"check": "hallucination_risk", "message": "Unsupported claim"}]
        with patch("src.agent.nodes.verify_llm.ChatAnthropic", _mock_llm(0.7, flags)):
            from src.agent.nodes.verify_llm import verify_llm

            result = await verify_llm(_make_state())

        assert result["confidence"] == 0.7
        llm_findings = [
            f for f in result["verification_findings"] if f.check_name == "hallucination_risk"
        ]
        assert len(llm_findings) == 1

    @pytest.mark.asyncio
    async def test_parse_failure_sets_confidence_zero(self) -> None:
        """When LLM returns unparseable response, confidence must be 0.0 with SystemError."""
        mock_response = AsyncMock()
        mock_response.content = "NOT VALID JSON AT ALL"
        mock_response.response_metadata = {"usage": {"input_tokens": 100, "output_tokens": 50}}
        mock_instance = MagicMock()
        mock_instance.ainvoke = AsyncMock(return_value=mock_response)
        mock_cls = MagicMock(return_value=mock_instance)

        with patch("src.agent.nodes.verify_llm.ChatAnthropic", mock_cls):
            from src.agent.nodes.verify_llm import verify_llm

            result = await verify_llm(_make_state())

        assert result["confidence"] == 0.0
        assert result["confidence_assessed"] is False
        # Parse failure now produces a SystemError, not a VerificationFinding
        parse_errors = [
            e for e in result["system_errors"] if e.error_type == "parse_error"
        ]
        assert len(parse_errors) == 1
        assert "parse" in parse_errors[0].message.lower()
