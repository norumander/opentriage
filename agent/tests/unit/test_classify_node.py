"""Tests for the classify graph node."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.agent.nodes.classify import _parse_classification, classify
from src.agent.state import QueryClassification


class TestParseClassification:
    """Test the classification enum parser."""

    def test_parses_symptom(self) -> None:
        assert _parse_classification("SYMPTOM") == QueryClassification.SYMPTOM

    def test_parses_medication(self) -> None:
        assert _parse_classification("MEDICATION") == QueryClassification.MEDICATION

    def test_parses_general(self) -> None:
        assert _parse_classification("GENERAL") == QueryClassification.GENERAL

    def test_parses_out_of_scope(self) -> None:
        assert _parse_classification("OUT_OF_SCOPE") == QueryClassification.OUT_OF_SCOPE

    def test_parses_unsafe(self) -> None:
        assert _parse_classification("UNSAFE") == QueryClassification.UNSAFE

    def test_case_insensitive_lowered_text(self) -> None:
        assert _parse_classification("  symptom  ") == QueryClassification.SYMPTOM

    def test_embedded_in_sentence(self) -> None:
        assert (
            _parse_classification("I classify this as MEDICATION query")
            == QueryClassification.MEDICATION
        )

    def test_unknown_defaults_to_general(self) -> None:
        assert _parse_classification("unknown_category") == QueryClassification.GENERAL

    def test_empty_string_defaults_to_general(self) -> None:
        assert _parse_classification("") == QueryClassification.GENERAL


class TestClassifyNode:
    """Test the classify graph node function."""

    def _mock_llm(self, response_text: str) -> MagicMock:
        mock_response = AsyncMock()
        mock_response.content = response_text
        mock_response.response_metadata = {"usage": {"input_tokens": 50, "output_tokens": 10}}
        mock_instance = MagicMock()
        mock_instance.ainvoke = AsyncMock(return_value=mock_response)
        return MagicMock(return_value=mock_instance)

    @pytest.mark.asyncio
    async def test_returns_classification(self) -> None:
        with patch("src.agent.nodes.classify.ChatAnthropic", self._mock_llm("SYMPTOM")):
            result = await classify({"query": "I have chest pain"})
        assert result["classification"] == QueryClassification.SYMPTOM

    @pytest.mark.asyncio
    async def test_defaults_to_general_on_garbage(self) -> None:
        with patch("src.agent.nodes.classify.ChatAnthropic", self._mock_llm("????")):
            result = await classify({"query": "test"})
        assert result["classification"] == QueryClassification.GENERAL

    @pytest.mark.asyncio
    async def test_empty_query_classified(self) -> None:
        with patch("src.agent.nodes.classify.ChatAnthropic", self._mock_llm("GENERAL")):
            result = await classify({"query": ""})
        assert result["classification"] == QueryClassification.GENERAL

    @pytest.mark.asyncio
    async def test_conversation_history_flows_into_prompt(self) -> None:
        """Verify that conversation_history is included in the system prompt."""
        captured_messages: list[Any] = []

        async def capture_invoke(messages: Any, **kwargs: Any) -> MagicMock:
            captured_messages.extend(messages)
            resp = AsyncMock()
            resp.content = "MEDICATION"
            resp.response_metadata = {"usage": {"input_tokens": 50, "output_tokens": 10}}
            return resp

        mock_instance = MagicMock()
        mock_instance.ainvoke = AsyncMock(side_effect=capture_invoke)
        mock_cls = MagicMock(return_value=mock_instance)

        state = {
            "query": "what about my meds?",
            "conversation_history": [
                {
                    "deidentified_query": "I have chest pain",
                    "classification": "SYMPTOM",
                    "response_summary": "Evaluated for ACS",
                },
            ],
        }

        with patch("src.agent.nodes.classify.ChatAnthropic", mock_cls):
            result = await classify(state)

        assert result["classification"] == QueryClassification.MEDICATION
        # The system message should contain conversation context
        system_content = str(captured_messages[0].content)
        assert "chest pain" in system_content
        assert "SYMPTOM" in system_content
