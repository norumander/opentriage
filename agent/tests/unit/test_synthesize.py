"""Tests for the synthesize graph node — response generation + attribution."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.agent.state import QueryClassification, VerificationSeverity


def _make_state(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "blocked": False,
        "classification": QueryClassification.SYMPTOM,
        "tool_results": [
            {
                "tool_name": "patient_summary",
                "success": True,
                "data": {},
                "source_references": ["Patient/abc-123"],
            },
        ],
        "confidence": 0.85,
        "deidentified_query": "chest pain and shortness of breath",
        "verification_findings": [],
    }
    base.update(overrides)
    return base


def _mock_llm(response_text: str = "Triage assessment complete.") -> MagicMock:
    """Create a mock ChatAnthropic that returns a synthesis response."""
    mock_response = AsyncMock()
    mock_response.content = response_text
    mock_response.response_metadata = {"usage": {"input_tokens": 200, "output_tokens": 100}}

    mock_instance = MagicMock()
    mock_instance.ainvoke = AsyncMock(return_value=mock_response)
    return MagicMock(return_value=mock_instance)


class TestSynthesizeNode:
    """Tests for synthesize node including post-synthesis attribution."""

    @pytest.mark.asyncio
    async def test_blocked_returns_safe_response(self) -> None:
        from src.agent.nodes.synthesize import synthesize

        result = await synthesize(_make_state(blocked=True, block_reason="Injection detected"))

        assert "flagged" in result["response"].lower()
        assert result["citations"] == []

    @pytest.mark.asyncio
    async def test_normal_synthesis_returns_response(self) -> None:
        with patch("src.agent.nodes.synthesize.ChatAnthropic", _mock_llm("Assessment done.")):
            from src.agent.nodes.synthesize import synthesize

            result = await synthesize(_make_state())

        assert result["response"] == "Assessment done."
        assert "Patient/abc-123" in result["citations"]

    @pytest.mark.asyncio
    async def test_post_synthesis_attribution_flags_long_uncited_response(self) -> None:
        """Long response with no FHIR references in text triggers soft flag."""
        long_response = "A" * 250  # > 200 chars, no FHIR refs mentioned
        state = _make_state(
            tool_results=[
                {
                    "tool_name": "patient_summary",
                    "success": True,
                    "data": {},
                    "source_references": ["Patient/abc-123"],
                },
            ],
        )
        with patch("src.agent.nodes.synthesize.ChatAnthropic", _mock_llm(long_response)):
            from src.agent.nodes.synthesize import synthesize

            result = await synthesize(state)

        attribution_findings = [
            f
            for f in result["verification_findings"]
            if f.check_name == "post_synthesis_attribution"
        ]
        assert len(attribution_findings) == 1
        assert attribution_findings[0].severity == VerificationSeverity.SOFT_FLAG

    @pytest.mark.asyncio
    async def test_no_attribution_flag_for_short_response(self) -> None:
        """Short responses don't trigger attribution flags."""
        with patch("src.agent.nodes.synthesize.ChatAnthropic", _mock_llm("OK.")):
            from src.agent.nodes.synthesize import synthesize

            result = await synthesize(_make_state())

        attribution_findings = [
            f
            for f in result["verification_findings"]
            if f.check_name == "post_synthesis_attribution"
        ]
        assert len(attribution_findings) == 0

    @pytest.mark.asyncio
    async def test_existing_findings_preserved(self) -> None:
        """Existing verification findings are not lost during synthesis."""
        from src.agent.state import VerificationFinding

        existing = VerificationFinding(
            severity=VerificationSeverity.INFO,
            check_name="prior_check",
            message="Earlier finding",
            source="inline",
        )
        state = _make_state(verification_findings=[existing])

        with patch("src.agent.nodes.synthesize.ChatAnthropic", _mock_llm("Short.")):
            from src.agent.nodes.synthesize import synthesize

            result = await synthesize(state)

        assert any(f.check_name == "prior_check" for f in result["verification_findings"])

    @pytest.mark.asyncio
    async def test_conversation_history_flows_into_prompt(self) -> None:
        """Verify that conversation_history is included in the system prompt."""
        captured_messages: list[Any] = []

        async def capture_invoke(messages: Any, **kwargs: Any) -> MagicMock:
            captured_messages.extend(messages)
            resp = MagicMock()
            resp.content = "Follow-up assessment."
            resp.response_metadata = {"usage": {"input_tokens": 200, "output_tokens": 50}}
            return resp

        mock_instance = MagicMock()
        mock_instance.ainvoke = AsyncMock(side_effect=capture_invoke)
        mock_cls = MagicMock(return_value=mock_instance)

        state = _make_state(
            conversation_history=[
                {
                    "deidentified_query": "I have chest pain",
                    "classification": "SYMPTOM",
                    "response_summary": "Evaluated for acute coronary concerns",
                },
            ],
        )

        with patch("src.agent.nodes.synthesize.ChatAnthropic", mock_cls):
            from src.agent.nodes.synthesize import synthesize

            result = await synthesize(state)

        assert result["response"] == "Follow-up assessment."
        # The system message should contain conversation context
        system_content = str(captured_messages[0].content)
        assert "chest pain" in system_content
        assert "acute coronary" in system_content
